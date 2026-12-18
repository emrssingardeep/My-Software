"""User management endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import redis.asyncio as redis_async
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import parse_uuid
from app.db.redis import get_redis
from app.db.session import get_db
from app.middleware.auth import (
    get_current_user,
    hash_password,
    require_role,
    revoke_user_sessions,
)
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import (
    BulkUserCreate,
    UserCreate,
    UserResponse,
    UserUpdate,
)


router = APIRouter(prefix="/api/v1/users", tags=["users"])


def _normalise_username(raw: str) -> str:
    return (raw or "").strip()


@router.get("/me", response_model=UserResponse)
async def read_me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user)


@router.get("")
@router.get("/")
async def list_users(
    role: Optional[UserRole] = None,
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    if limit is not None:
        page_size = limit

    stmt = select(User).where(User.deleted_at.is_(None))
    count_stmt = select(func.count(User.id)).where(User.deleted_at.is_(None))

    if role is not None:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)

    if search:
        term = f"%{search.strip()}%"
        clause = or_(
            User.username.ilike(term),
            User.full_name.ilike(term),
            User.email.ilike(term),
        )
        stmt = stmt.where(clause)
        count_stmt = count_stmt.where(clause)

    total = int((await db.execute(count_stmt)).scalar() or 0)
    stmt = stmt.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    return {
        "items": [UserResponse.model_validate(u) for u in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    username = _normalise_username(payload.username)
    if not username:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="username required")

    exists = (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()
    if exists is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="username already exists")

    if payload.email:
        email_exists = (
            await db.execute(select(User).where(User.email == payload.email))
        ).scalar_one_or_none()
        if email_exists is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="email already exists")

    user = User(
        username=username,
        email=payload.email or None,
        full_name=(payload.full_name or "")[:255],
        hashed_password=hash_password(payload.password),
        role=payload.role or UserRole.student,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return UserResponse.model_validate(user)


@router.post("/bulk")
async def bulk_create(
    payload: BulkUserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    inserted = 0
    skipped: list[dict[str, Any]] = []
    for item in payload.users:
        username = _normalise_username(item.username)
        if not username:
            skipped.append({"username": item.username, "reason": "empty_username"})
            continue
        dupe = (
            await db.execute(select(User).where(User.username == username))
        ).scalar_one_or_none()
        if dupe is not None:
            skipped.append({"username": username, "reason": "duplicate_username"})
            continue
        if item.email:
            email_dupe = (
                await db.execute(select(User).where(User.email == item.email))
            ).scalar_one_or_none()
            if email_dupe is not None:
                skipped.append({"username": username, "reason": "duplicate_email"})
                continue

        user = User(
            username=username,
            email=item.email or None,
            full_name=(item.full_name or "")[:255],
            hashed_password=hash_password(item.password),
            role=item.role or UserRole.student,
            is_active=True,
        )
        db.add(user)
        inserted += 1

    await db.commit()
    return {"inserted": inserted, "skipped": skipped}


@router.get("/{user_id}", response_model=UserResponse)
async def read_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    uid = parse_uuid(user_id, message="User not found")
    user = (
        await db.execute(select(User).where(User.id == uid, User.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
    actor: User = Depends(get_current_user),
):
    if actor.role not in (UserRole.admin, UserRole.teacher):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    uid = parse_uuid(user_id, message="User not found")
    user = (
        await db.execute(select(User).where(User.id == uid, User.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")

    role_changed = False
    deactivating = False

    if payload.full_name is not None:
        user.full_name = payload.full_name[:255]
    if payload.email is not None:
        user.email = payload.email or None
    if payload.password:
        user.hashed_password = hash_password(payload.password)

    # Teachers may only edit the above
    if actor.role == UserRole.admin:
        if payload.role is not None and payload.role != user.role:
            user.role = payload.role
            role_changed = True
        if payload.is_active is not None and payload.is_active != user.is_active:
            if user.is_active and not payload.is_active:
                deactivating = True
            user.is_active = payload.is_active

    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)

    if role_changed or deactivating:
        try:
            await revoke_user_sessions(redis, user.id)
        except Exception:
            pass

    return UserResponse.model_validate(user)


@router.post("/{user_id}/deactivate", response_model=UserResponse)
async def deactivate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
    actor: User = Depends(require_role(UserRole.admin)),
):
    uid = parse_uuid(user_id, message="User not found")
    if uid == actor.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Cannot self-deactivate")

    user = (
        await db.execute(select(User).where(User.id == uid, User.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")

    user.is_active = False
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)

    try:
        await revoke_user_sessions(redis, user.id)
    except Exception:
        pass
    return UserResponse.model_validate(user)
