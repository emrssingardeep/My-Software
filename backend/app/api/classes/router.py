"""Class / enrolment endpoints."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import parse_uuid
from app.db.session import get_db
from app.middleware.auth import get_current_user, is_teacher_or_admin
from app.models.class_ import Class, ClassStudent
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import (
    ClassCreate,
    ClassOut,
    ClassUpdate,
    EnrollRequest,
    StudentOut,
)


router = APIRouter(prefix="/api/v1/classes", tags=["classes"])


def _to_out(klass: Class) -> ClassOut:
    return ClassOut(
        id=klass.id,
        name=klass.name,
        grade=klass.section,
        section=klass.section,
        academic_year=klass.academic_year or "",
        teacher_id=klass.teacher_id,
        created_at=klass.created_at,
    )


@router.get("")
@router.get("/")
async def list_classes(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not is_teacher_or_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    stmt = select(Class).where(Class.deleted_at.is_(None))
    if user.role == UserRole.teacher:
        stmt = stmt.where(Class.teacher_id == user.id)
    stmt = stmt.order_by(Class.created_at.desc())

    rows = (await db.execute(stmt)).scalars().all()
    return {"items": [_to_out(c) for c in rows], "total": len(rows)}


@router.post("", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
async def create_class(
    payload: ClassCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not is_teacher_or_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    teacher_id: uuid.UUID | None
    if user.role == UserRole.teacher:
        teacher_id = user.id
    else:
        teacher_id = payload.teacher_id

    section = payload.grade or payload.section
    klass = Class(
        name=payload.name[:100],
        section=(section or None),
        academic_year=(payload.academic_year or "")[:10],
        teacher_id=teacher_id,
    )
    db.add(klass)
    await db.commit()
    await db.refresh(klass)
    return _to_out(klass)


async def _get_class_or_404(db: AsyncSession, class_id: str) -> Class:
    cid = parse_uuid(class_id, message="Class not found")
    klass = (
        await db.execute(select(Class).where(Class.id == cid, Class.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if klass is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Class not found")
    return klass


def _assert_class_access(user: User, klass: Class) -> None:
    if user.role == UserRole.admin:
        return
    if user.role == UserRole.teacher and klass.teacher_id == user.id:
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not your class")


@router.get("/{class_id}")
async def read_class(
    class_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    klass = await _get_class_or_404(db, class_id)
    _assert_class_access(user, klass)

    rows = (
        await db.execute(
            select(User)
            .join(ClassStudent, ClassStudent.student_id == User.id)
            .where(ClassStudent.class_id == klass.id, User.deleted_at.is_(None))
            .order_by(User.full_name.asc())
        )
    ).scalars().all()

    data: dict[str, Any] = _to_out(klass).model_dump()
    data["students"] = [StudentOut.model_validate(s).model_dump() for s in rows]
    return data


@router.patch("/{class_id}", response_model=ClassOut)
async def update_class(
    class_id: str,
    payload: ClassUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    klass = await _get_class_or_404(db, class_id)
    _assert_class_access(user, klass)

    if payload.name is not None:
        klass.name = payload.name[:100]
    if payload.grade is not None or payload.section is not None:
        klass.section = (payload.grade or payload.section or None)
        if klass.section:
            klass.section = klass.section[:20]
    if payload.academic_year is not None:
        klass.academic_year = payload.academic_year[:10]
    if user.role == UserRole.admin and payload.teacher_id is not None:
        klass.teacher_id = payload.teacher_id

    await db.commit()
    await db.refresh(klass)
    return _to_out(klass)


@router.get("/{class_id}/students")
async def class_students(
    class_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    klass = await _get_class_or_404(db, class_id)
    _assert_class_access(user, klass)
    rows = (
        await db.execute(
            select(User)
            .join(ClassStudent, ClassStudent.student_id == User.id)
            .where(ClassStudent.class_id == klass.id, User.deleted_at.is_(None))
            .order_by(User.full_name.asc())
        )
    ).scalars().all()
    return {"items": [StudentOut.model_validate(s).model_dump() for s in rows]}


async def _enroll(klass: Class, student_ids: list[uuid.UUID], db: AsyncSession) -> dict:
    enrolled = 0
    skipped: list[dict[str, Any]] = []

    for sid in student_ids:
        student = (
            await db.execute(select(User).where(User.id == sid, User.deleted_at.is_(None)))
        ).scalar_one_or_none()
        if student is None:
            skipped.append({"student_id": str(sid), "reason": "not_found"})
            continue
        if student.role != UserRole.student or not student.is_active:
            skipped.append({"student_id": str(sid), "reason": "not_active_student"})
            continue

        existing = (
            await db.execute(
                select(ClassStudent).where(
                    ClassStudent.class_id == klass.id,
                    ClassStudent.student_id == sid,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            skipped.append({"student_id": str(sid), "reason": "already_enrolled"})
            continue

        db.add(ClassStudent(class_id=klass.id, student_id=sid))
        enrolled += 1

    await db.commit()
    return {"enrolled": enrolled, "skipped": skipped}


@router.post("/{class_id}/students")
async def enroll_students(
    class_id: str,
    payload: EnrollRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    klass = await _get_class_or_404(db, class_id)
    _assert_class_access(user, klass)
    return await _enroll(klass, payload.student_ids, db)


@router.post("/{class_id}/enroll")
async def enroll_alias(
    class_id: str,
    payload: EnrollRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    klass = await _get_class_or_404(db, class_id)
    _assert_class_access(user, klass)
    return await _enroll(klass, payload.student_ids, db)


@router.delete("/{class_id}/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_student(
    class_id: str,
    student_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    klass = await _get_class_or_404(db, class_id)
    _assert_class_access(user, klass)
    sid = parse_uuid(student_id, message="Student not found")
    row = (
        await db.execute(
            select(ClassStudent).where(
                ClassStudent.class_id == klass.id, ClassStudent.student_id == sid
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        await db.delete(row)
        await db.commit()
    return None
