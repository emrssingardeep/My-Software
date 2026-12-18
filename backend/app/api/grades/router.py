"""Grades grid, per-student list and teacher review."""

from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import parse_uuid
from app.db.session import get_db
from app.middleware.auth import get_current_user
from app.models.class_ import Class, ClassStudent
from app.models.enums import SubmissionStatus, UserRole
from app.models.exercise import Exercise
from app.models.grade import Grade
from app.models.module import Module
from app.models.notification import Notification
from app.models.submission import Submission
from app.models.user import User
from app.schemas.common import GradeUpdateRequest


router = APIRouter(prefix="/api/v1/grades", tags=["grades"])


async def _assert_teacher_owns_class(db: AsyncSession, user: User, class_id: uuid.UUID) -> Class:
    klass = (
        await db.execute(select(Class).where(Class.id == class_id, Class.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if klass is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Class not found")
    if user.role == UserRole.admin:
        return klass
    if user.role == UserRole.teacher and klass.teacher_id == user.id:
        return klass
    raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your class")


@router.get("/class/{class_id}")
async def grades_grid(
    class_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cid = parse_uuid(class_id, message="Class not found")
    await _assert_teacher_owns_class(db, user, cid)

    students = (
        await db.execute(
            select(User)
            .join(ClassStudent, ClassStudent.student_id == User.id)
            .where(ClassStudent.class_id == cid, User.deleted_at.is_(None))
            .order_by(User.full_name.asc())
        )
    ).scalars().all()

    exercises = (
        await db.execute(
            select(Exercise, Module)
            .join(Module, Module.id == Exercise.module_id)
            .where(Exercise.class_id == cid, Exercise.deleted_at.is_(None))
            .order_by(Exercise.created_at.desc())
        )
    ).all()

    student_ids = [s.id for s in students]
    exercise_ids = [e.Exercise.id for e in exercises]

    grid: dict[str, dict[str, dict]] = {str(s.id): {} for s in students}
    if student_ids and exercise_ids:
        rows = (
            await db.execute(
                select(Submission, Grade)
                .outerjoin(Grade, Grade.submission_id == Submission.id)
                .where(
                    Submission.student_id.in_(student_ids),
                    Submission.exercise_id.in_(exercise_ids),
                )
            )
        ).all()
        for sub, grade in rows:
            score = None
            if grade is not None:
                final = grade.final_score
                score = float(final) if final is not None else None
            grid.setdefault(str(sub.student_id), {})[str(sub.exercise_id)] = {
                "score": score,
                "status": sub.status.value if sub.status else None,
                "submission_id": str(sub.id),
            }

    return {
        "students": [
            {"id": str(s.id), "username": s.username, "full_name": s.full_name or ""}
            for s in students
        ],
        "exercises": [
            {
                "id": str(e.Exercise.id),
                "title": e.Exercise.title,
                "module_type": e.Module.module_type.value,
            }
            for e in exercises
        ],
        "grid": grid,
    }


@router.get("/student/{student_id}")
async def student_grades(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    sid = parse_uuid(student_id, message="Student not found")

    if user.role == UserRole.teacher:
        shared = (
            await db.execute(
                select(ClassStudent.class_id)
                .join(Class, Class.id == ClassStudent.class_id)
                .where(
                    ClassStudent.student_id == sid,
                    Class.teacher_id == user.id,
                )
            )
        ).first()
        if shared is None:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your student")
    elif user.role != UserRole.admin:
        if user.id != sid:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your record")

    rows = (
        await db.execute(
            select(Submission, Grade, Exercise, Module)
            .join(Exercise, Exercise.id == Submission.exercise_id)
            .join(Module, Module.id == Exercise.module_id)
            .outerjoin(Grade, Grade.submission_id == Submission.id)
            .where(Submission.student_id == sid)
            .order_by(Submission.submitted_at.desc())
        )
    ).all()

    out = []
    for sub, grade, ex, module in rows:
        final = grade.final_score if grade is not None else None
        out.append(
            {
                "submission_id": str(sub.id),
                "exercise_id": str(ex.id),
                "exercise_title": ex.title,
                "module_type": module.module_type.value,
                "response_text": sub.response_text,
                "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
                "status": sub.status.value if sub.status else None,
                "ai_score": float(grade.ai_score) if grade and grade.ai_score is not None else None,
                "teacher_score": float(grade.teacher_score)
                if grade and grade.teacher_score is not None
                else None,
                "teacher_comment": grade.teacher_comment if grade else None,
                "final_score": float(final) if final is not None else None,
            }
        )
    return out


@router.patch("/{submission_id}")
async def review_submission(
    submission_id: str,
    payload: GradeUpdateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    sid = parse_uuid(submission_id, message="Submission not found")

    sub = (
        await db.execute(select(Submission).where(Submission.id == sid))
    ).scalar_one_or_none()
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Submission not found")

    if user.role == UserRole.teacher:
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
    elif user.role != UserRole.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    grade = (
        await db.execute(select(Grade).where(Grade.submission_id == sub.id))
    ).scalar_one_or_none()
    if grade is None:
        grade = Grade(submission_id=sub.id)
        db.add(grade)

    grade.teacher_score = Decimal(str(payload.teacher_score))
    if payload.comment is not None:
        grade.teacher_comment = payload.comment
    sub.status = SubmissionStatus.published

    exercise = (
        await db.execute(select(Exercise).where(Exercise.id == sub.exercise_id))
    ).scalar_one_or_none()
    if exercise is not None and exercise.class_id is not None:
        ai_score = float(grade.ai_score) if grade.ai_score is not None else 0.0
        db.add(
            Notification(
                class_id=exercise.class_id,
                sender_id=user.id,
                title="Grade reviewed",
                body=f"Your submission for '{exercise.title}' has been graded {ai_score:.0f}%",
            )
        )

    await db.commit()
    await db.refresh(grade)

    return {
        "submission_id": str(sub.id),
        "ai_score": float(grade.ai_score) if grade.ai_score is not None else None,
        "teacher_score": float(grade.teacher_score) if grade.teacher_score is not None else None,
        "teacher_comment": grade.teacher_comment,
        "final_score": float(grade.final_score) if grade.final_score is not None else None,
    }
