"""Exercise CRUD and bulk upload."""

from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import parse_uuid, strip_answer_keys
from app.db.session import get_db
from app.middleware.auth import get_current_user, is_teacher_or_admin
from app.models.class_ import Class, ClassStudent
from app.models.enums import ModuleType, UserRole
from app.models.exercise import Exercise
from app.models.module import Module
from app.models.user import User
from app.schemas.common import (
    ExerciseCreate,
    ExerciseOut,
    ExerciseUpdate,
    PublishRequest,
)


router = APIRouter(prefix="/api/v1/exercises", tags=["exercises"])


async def _ensure_module_for_type(db: AsyncSession, mtype: ModuleType) -> Module:
    res = await db.execute(select(Module).where(Module.module_type == mtype))
    module = res.scalar_one_or_none()
    if module is not None:
        return module
    module = Module(
        module_type=mtype, title=mtype.value.capitalize(), description="", icon=None
    )
    db.add(module)
    await db.commit()
    await db.refresh(module)
    return module


async def _module_type_map(db: AsyncSession) -> dict[uuid.UUID, ModuleType]:
    rows = (await db.execute(select(Module.id, Module.module_type))).all()
    return {r[0]: r[1] for r in rows}


def _to_out(exercise: Exercise, module_type: Optional[ModuleType]) -> ExerciseOut:
    return ExerciseOut(
        id=exercise.id,
        module_id=exercise.module_id,
        module_type=module_type,
        class_id=exercise.class_id,
        title=exercise.title,
        difficulty=exercise.difficulty,
        instructions=exercise.instructions or "",
        content_text=exercise.content_text or "",
        content=exercise.content or {},
        max_score=exercise.max_score,
        is_published=exercise.is_published,
        created_by=exercise.created_by,
        created_at=exercise.created_at,
    )


@router.get("")
@router.get("/")
async def list_exercises(
    module_type: Optional[ModuleType] = None,
    class_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cid: Optional[uuid.UUID] = None
    if class_id:
        cid = parse_uuid(class_id, message="Class not found")

    mtype_map = await _module_type_map(db)
    stmt = select(Exercise).where(Exercise.deleted_at.is_(None))

    if module_type is not None:
        module_ids = [mid for mid, mt in mtype_map.items() if mt == module_type]
        stmt = stmt.where(Exercise.module_id.in_(module_ids or [uuid.UUID(int=0)]))

    if cid is not None:
        stmt = stmt.where(Exercise.class_id == cid)

    # Visibility
    if user.role == UserRole.student:
        enrolled = [
            r
            for r in (
                await db.execute(
                    select(ClassStudent.class_id).where(ClassStudent.student_id == user.id)
                )
            ).scalars()
        ]
        stmt = stmt.where(
            Exercise.is_published.is_(True),
            or_(Exercise.class_id.is_(None), Exercise.class_id.in_(enrolled or [uuid.UUID(int=0)])),
        )
    elif user.role == UserRole.teacher:
        own_classes = [
            r
            for r in (
                await db.execute(select(Class.id).where(Class.teacher_id == user.id))
            ).scalars()
        ]
        stmt = stmt.where(
            or_(Exercise.class_id.is_(None), Exercise.class_id.in_(own_classes or [uuid.UUID(int=0)]))
        )
    # admin: no restriction

    rows = (await db.execute(stmt.order_by(Exercise.created_at.desc()))).scalars().all()
    items = []
    for ex in rows:
        out = _to_out(ex, mtype_map.get(ex.module_id))
        if user.role == UserRole.student:
            out.content = strip_answer_keys(out.content) or {}
        items.append(out)
    return {"items": items, "total": len(items)}


@router.post("", response_model=ExerciseOut, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ExerciseOut, status_code=status.HTTP_201_CREATED)
async def create_exercise(
    payload: ExerciseCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not is_teacher_or_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    module: Optional[Module] = None
    if payload.module_id:
        module = (
            await db.execute(select(Module).where(Module.id == payload.module_id))
        ).scalar_one_or_none()
    if module is None and payload.module_type is not None:
        module = await _ensure_module_for_type(db, payload.module_type)
    if module is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="module required")

    exercise = Exercise(
        module_id=module.id,
        class_id=payload.class_id,
        title=payload.title[:255],
        difficulty=int(payload.difficulty or 2),
        instructions=payload.instructions or "",
        content_text=payload.content_text or "",
        content=payload.content or {},
        max_score=int(payload.max_score or 100),
        is_published=bool(payload.is_published),
        created_by=user.id,
    )
    db.add(exercise)
    await db.commit()
    await db.refresh(exercise)
    return _to_out(exercise, module.module_type)


@router.get("/template")
async def csv_template(
    module_type: ModuleType = Query(...),
    user: User = Depends(get_current_user),
):
    if not is_teacher_or_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["title", "difficulty", "instructions", "content_text", "content_json"])
    if module_type == ModuleType.writing:
        writer.writerow(["Describe your city", "2", "Write 150 words", "", "{}"])
    elif module_type == ModuleType.speaking:
        writer.writerow(["Introduce yourself", "1", "Record 60s", "", "{}"])
    else:
        writer.writerow(
            [
                "Sample MCQ",
                "2",
                "Answer the questions",
                "Passage text here",
                json.dumps({"questions": [{"id": "1", "prompt": "...", "answer": "A"}]}),
            ]
        )
    data = buf.getvalue().encode("utf-8")
    return Response(
        content=data,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={module_type.value}_template.csv"
        },
    )


@router.post("/bulk-upload")
async def bulk_upload(
    module_type: ModuleType = Query(...),
    class_id: Optional[str] = Query(default=None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not is_teacher_or_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    cid: Optional[uuid.UUID] = None
    if class_id:
        cid = parse_uuid(class_id, message="Class not found")

    module = await _ensure_module_for_type(db, module_type)

    try:
        raw = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="CSV must be UTF-8")

    reader = csv.DictReader(io.StringIO(raw))
    created = 0
    errors: list[dict[str, Any]] = []
    titles: list[str] = []

    for row_index, row in enumerate(reader, start=2):
        title = (row.get("title") or "").strip()
        if not title:
            errors.append({"row": row_index, "required": ["title"]})
            continue
        try:
            content = json.loads(row.get("content_json") or "{}") or {}
        except json.JSONDecodeError:
            content = {}
        try:
            difficulty = int(row.get("difficulty") or 2)
        except ValueError:
            difficulty = 2

        exercise = Exercise(
            module_id=module.id,
            class_id=cid,
            title=title[:255],
            difficulty=difficulty,
            instructions=row.get("instructions") or "",
            content_text=row.get("content_text") or "",
            content=content,
            max_score=100,
            is_published=False,
            created_by=user.id,
        )
        db.add(exercise)
        created += 1
        titles.append(title)

    await db.commit()
    return {"created": created, "errors": errors, "titles": titles}


async def _get_exercise_or_404(db: AsyncSession, exercise_id: str) -> Exercise:
    eid = parse_uuid(exercise_id, message="Exercise not found")
    row = (
        await db.execute(
            select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Exercise not found")
    return row


async def _assert_exercise_write(
    db: AsyncSession, user: User, exercise: Exercise
) -> None:
    if user.role == UserRole.admin:
        return
    if user.role != UserRole.teacher:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    if exercise.class_id is None:
        return  # global exercise — teacher may edit
    klass = (
        await db.execute(select(Class).where(Class.id == exercise.class_id))
    ).scalar_one_or_none()
    if klass is None or klass.teacher_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your exercise")


@router.patch("/{exercise_id}", response_model=ExerciseOut)
async def update_exercise(
    exercise_id: str,
    payload: ExerciseUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exercise = await _get_exercise_or_404(db, exercise_id)
    await _assert_exercise_write(db, user, exercise)

    if payload.title is not None:
        exercise.title = payload.title[:255]
    if payload.difficulty is not None:
        exercise.difficulty = int(payload.difficulty)
    if payload.instructions is not None:
        exercise.instructions = payload.instructions
    if payload.content_text is not None:
        exercise.content_text = payload.content_text
    if payload.content is not None:
        exercise.content = payload.content
    if payload.max_score is not None:
        exercise.max_score = int(payload.max_score)
    if payload.is_published is not None:
        exercise.is_published = bool(payload.is_published)
    if payload.class_id is not None:
        exercise.class_id = payload.class_id
    if payload.module_id is not None:
        exercise.module_id = payload.module_id
    elif payload.module_type is not None:
        module = await _ensure_module_for_type(db, payload.module_type)
        exercise.module_id = module.id

    await db.commit()
    await db.refresh(exercise)

    mtype_map = await _module_type_map(db)
    return _to_out(exercise, mtype_map.get(exercise.module_id))


@router.patch("/{exercise_id}/publish", response_model=ExerciseOut)
async def publish_exercise(
    exercise_id: str,
    payload: PublishRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exercise = await _get_exercise_or_404(db, exercise_id)
    await _assert_exercise_write(db, user, exercise)
    exercise.is_published = bool(payload.is_published)
    await db.commit()
    await db.refresh(exercise)
    mtype_map = await _module_type_map(db)
    return _to_out(exercise, mtype_map.get(exercise.module_id))


@router.delete("/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exercise(
    exercise_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exercise = await _get_exercise_or_404(db, exercise_id)
    await _assert_exercise_write(db, user, exercise)
    exercise.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return None
