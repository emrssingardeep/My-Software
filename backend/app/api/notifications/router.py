"""Class-scoped notifications."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.api._helpers import parse_uuid
from app.db.session import get_db
from app.middleware.auth import get_current_user, is_teacher_or_admin
from app.models.class_ import Class, ClassStudent
from app.models.enums import UserRole
from app.models.notification import Notification, NotificationRead
from app.models.user import User
from app.schemas.common import NotificationCreate


router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("")
@router.get("/")
async def list_notifications(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    class_ids = [
        r
        for r in (
            await db.execute(
                select(ClassStudent.class_id).where(ClassStudent.student_id == user.id)
            )
        ).scalars()
    ]
    if not class_ids:
        return {"items": [], "total": 0}

    notes = (
        await db.execute(
            select(Notification)
            .where(Notification.class_id.in_(class_ids))
            .order_by(Notification.sent_at.desc())
        )
    ).scalars().all()

    read_ids = {
        r
        for r in (
            await db.execute(
                select(NotificationRead.notification_id).where(
                    NotificationRead.student_id == user.id
                )
            )
        ).scalars()
    }

    items = []
    for n in notes:
        items.append(
            {
                "id": str(n.id),
                "class_id": str(n.class_id),
                "sender_id": str(n.sender_id) if n.sender_id else None,
                "title": n.title or "",
                "body": n.body,
                "sent_at": n.sent_at.isoformat() if n.sent_at else None,
                "is_read": n.id in read_ids,
            }
        )
    # Unread first (False < True), then latest first (stable sort)
    items.sort(key=lambda x: x["sent_at"] or "", reverse=True)
    items.sort(key=lambda x: x["is_read"])
    return {"items": items, "total": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_notification(
    payload: NotificationCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not is_teacher_or_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    body = (payload.body or payload.message or "").strip()
    if not body:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="message required")

    stmt = select(Class).where(Class.deleted_at.is_(None))
    if user.role == UserRole.teacher:
        stmt = stmt.where(Class.teacher_id == user.id)
    klass = (await db.execute(stmt.order_by(Class.created_at.asc()))).scalars().first()
    if klass is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="No class context available")

    note = Notification(
        class_id=klass.id,
        sender_id=user.id,
        title=(payload.title or "")[:255],
        body=body,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    return {
        "id": str(note.id),
        "class_id": str(note.class_id),
        "sender_id": str(note.sender_id) if note.sender_id else None,
        "title": note.title or "",
        "body": note.body,
        "sent_at": note.sent_at.isoformat() if note.sent_at else None,
        "is_read": False,
    }


@router.post("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    nid = parse_uuid(notification_id, message="Notification not found")
    exists = (
        await db.execute(select(Notification).where(Notification.id == nid))
    ).scalar_one_or_none()
    if exists is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Notification not found")

    stmt = (
        pg_insert(NotificationRead)
        .values(notification_id=nid, student_id=user.id)
        .on_conflict_do_nothing(index_elements=["notification_id", "student_id"])
    )
    await db.execute(stmt)
    await db.commit()
    return {"is_read": True}
