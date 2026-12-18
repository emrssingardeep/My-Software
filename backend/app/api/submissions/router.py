"""Submission creation and per-submission feedback."""

from __future__ import annotations

import asyncio
import json
import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import parse_uuid
from app.db.session import get_db
from app.grading.rules import score_from_answer_key
from app.middleware.auth import get_current_user, require_role
from app.models.ai_feedback import AIFeedback
from app.models.class_ import Class, ClassStudent
from app.models.enums import ModuleType, SubmissionStatus, UserRole
from app.models.exercise import Exercise
from app.models.grade import Grade
from app.models.module import Module
from app.models.submission import Submission
from app.models.user import User
from app.schemas.common import (
    ObjectiveSubmitRequest,
    WritingSubmitRequest,
)
from app.services.sanitize import clean_text
from app.services.storage import upload_audio


router = APIRouter(prefix="/api/v1/submissions", tags=["submissions"])


async def _load_exercise(db: AsyncSession, exercise_id: uuid.UUID) -> Exercise:
    row = (
        await db.execute(
            select(Exercise).where(Exercise.id == exercise_id, Exercise.deleted_at.is_(None))
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Exercise not found")
    return row


@router.post("/writing", status_code=status.HTTP_202_ACCEPTED)
async def submit_writing(
    payload: WritingSubmitRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.student, UserRole.teacher, UserRole.admin)),
):
    exercise = await _load_exercise(db, payload.exercise_id)
    sub = Submission(
        exercise_id=exercise.id,
        student_id=user.id,
        response_text=clean_text(payload.text),
        status=SubmissionStatus.pending,
        class_id=exercise.class_id,
    )
    db.add(sub)
    await db.commit()
    await db.refresh(sub)

    # Enqueue Celery task (sync .delay is safe in a thread)
    try:
        from app.tasks.grade_writing import grade_writing as grade_task

        await asyncio.to_thread(grade_task.delay, str(sub.id))
    except Exception:
        # If Celery broker is unreachable we still return 202; worker will pick up later
        pass

    return {"submission_id": str(sub.id), "status": "pending"}


async def _inline_objective(
    db: AsyncSession,
    *,
    exercise_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: ObjectiveSubmitRequest,
) -> dict:
    exercise = await _load_exercise(db, exercise_id)

    response_text = json.dumps(
        {"answers": [a.model_dump() for a in payload.answers]}, ensure_ascii=False
    )
    score = score_from_answer_key(exercise.content or {}, response_text)

    sub = Submission(
        exercise_id=exercise.id,
        student_id=user_id,
        response_text=response_text,
        status=SubmissionStatus.ai_graded,
        class_id=exercise.class_id,
    )
    db.add(sub)
    await db.commit()
    await db.refresh(sub)

    ai_score = Decimal(str(score)) if score is not None else None
    db.add(Grade(submission_id=sub.id, ai_score=ai_score))
    db.add(
        AIFeedback(
            submission_id=sub.id,
            model_used="rules",
            prompt_hash=None,
            feedback_json={
                "score": score,
                "scored_by": "rules",
                "model_used": "rules",
            },
        )
    )
    await db.commit()
    return {
        "submission_id": str(sub.id),
        "status": "ai_graded",
        "score": score,
    }


@router.post("/reading", status_code=status.HTTP_202_ACCEPTED)
async def submit_reading(
    payload: ObjectiveSubmitRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.student, UserRole.teacher, UserRole.admin)),
):
    return await _inline_objective(
        db, exercise_id=payload.exercise_id, user_id=user.id, payload=payload
    )


@router.post("/listening", status_code=status.HTTP_202_ACCEPTED)
async def submit_listening(
    payload: ObjectiveSubmitRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.student, UserRole.teacher, UserRole.admin)),
):
    return await _inline_objective(
        db, exercise_id=payload.exercise_id, user_id=user.id, payload=payload
    )


@router.post("/speaking", status_code=status.HTTP_202_ACCEPTED)
async def submit_speaking(
    exercise_id: str = Form(...),
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.student, UserRole.teacher, UserRole.admin)),
):
    eid = parse_uuid(exercise_id, message="Exercise not found")
    exercise = await _load_exercise(db, eid)

    raw = await audio.read()
    filename = (audio.filename or "recording.webm").replace("/", "_")
    try:
        key = await asyncio.to_thread(upload_audio, raw, str(user.id), filename)
    except Exception as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Storage unavailable: MinIO ({exc})",
        )

    sub = Submission(
        exercise_id=exercise.id,
        student_id=user.id,
        response_text=None,
        audio_url=key,
        status=SubmissionStatus.pending,
        class_id=exercise.class_id,
    )
    db.add(sub)
    await db.commit()
    await db.refresh(sub)

    try:
        from app.tasks.grade_speaking import grade_speaking as grade_task

        await asyncio.to_thread(grade_task.delay, str(sub.id))
    except Exception:
        pass

    return {"submission_id": str(sub.id), "status": "pending"}


@router.get("/{submission_id}/feedback")
async def submission_feedback(
    submission_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    sid = parse_uuid(submission_id, message="Submission not found")

    sub = (
        await db.execute(select(Submission).where(Submission.id == sid))
    ).scalar_one_or_none()
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Submission not found")

    # Authorisation
    if user.role == UserRole.student:
        if sub.student_id != user.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your submission")
    elif user.role == UserRole.teacher:
        shared = (
            await db.execute(
                select(ClassStudent.class_id)
                .join(Class, Class.id == ClassStudent.class_id)
                .where(
                    ClassStudent.student_id == sub.student_id,
                    Class.teacher_id == user.id,
                )
            )
        ).first()
        if shared is None:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your student")

    exercise = (
        await db.execute(select(Exercise).where(Exercise.id == sub.exercise_id))
    ).scalar_one_or_none()
    module = None
    if exercise is not None:
        module = (
            await db.execute(select(Module).where(Module.id == exercise.module_id))
        ).scalar_one_or_none()

    grade = (
        await db.execute(select(Grade).where(Grade.submission_id == sub.id))
    ).scalar_one_or_none()
    feedback = (
        await db.execute(select(AIFeedback).where(AIFeedback.submission_id == sub.id))
    ).scalar_one_or_none()

    grade_block: Optional[dict] = None
    if grade is not None:
        grade_block = {
            "ai_score": float(grade.ai_score) if grade.ai_score is not None else None,
            "teacher_score": float(grade.teacher_score)
            if grade.teacher_score is not None
            else None,
            "teacher_comment": grade.teacher_comment,
            "final_score": float(grade.final_score)
            if grade.final_score is not None
            else None,
        }

    scored_by = "rules"
    model_used = "rules"
    feedback_json: dict = {}
    if feedback is not None:
        feedback_json = feedback.feedback_json or {}
        scored_by = feedback_json.get("scored_by") or (feedback.model_used or "rules")
        model_used = feedback.model_used or scored_by

    return {
        "submission_id": str(sub.id),
        "status": sub.status.value if sub.status else None,
        "exercise_id": str(sub.exercise_id),
        "exercise_title": exercise.title if exercise else None,
        "module_type": module.module_type.value if module else None,
        "has_feedback": feedback is not None,
        "scored_by": scored_by,
        "model_used": model_used,
        "feedback": feedback_json,
        "created_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
        "grade": grade_block,
    }
