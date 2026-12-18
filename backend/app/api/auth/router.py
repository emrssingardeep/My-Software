"""Auth endpoints: login / refresh / logout / me."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

import redis.asyncio as redis_async
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.redis import get_redis
from app.db.session import get_db
from app.middleware.auth import (
    access_denylist_key,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    refresh_key,
    revoke_user_sessions,
    verify_password,
)
from app.models.user import User
from app.schemas.common import (
    LoginRequest,
    LoginResponse,
    ProfileUpdate,
    TokenRefreshRequest,
    TokenRefreshResponse,
    UserPublic,
    UserResponse,
)


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
settings = get_settings()


def _is_valid_email(email: str) -> bool:
    return "@" in email and "." in email.split("@", 1)[-1]


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
):
    username = (payload.username or "").strip()
    res = await db.execute(
        select(User).where(
            User.username == username,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    user = res.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access = create_access_token(user.id, user.role)
    refresh, jti = create_refresh_token(user.id, user.role)
    ttl = settings.refresh_token_expire_days * 86400

    try:
        await redis.set(refresh_key(user.id, jti), str(user.id), ex=ttl)
    except Exception:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Session store unavailable: Redis down",
        )

    return LoginResponse(
        access_token=access,
        user=UserPublic(
            id=user.id,
            username=user.username,
            role=user.role,
            full_name=user.full_name or "",
        ),
    )


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh(
    payload: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
):
    data = decode_token(payload.refresh_token, expected_type="refresh")
    user_id = data.get("sub") or ""
    jti = data.get("jti") or ""
    key = refresh_key(user_id, jti)

    try:
        exists = await redis.exists(key)
    except Exception:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Session store unavailable: Redis down",
        )
    if not exists:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked")

    # Rotate: delete old, issue new
    await redis.delete(key)

    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Malformed token")

    res = await db.execute(select(User).where(User.id == uid))
    user = res.scalar_one_or_none()
    if user is None or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Inactive user")

    access = create_access_token(user.id, user.role)
    new_refresh, new_jti = create_refresh_token(user.id, user.role)
    ttl = settings.refresh_token_expire_days * 86400
    await redis.set(refresh_key(user.id, new_jti), str(user.id), ex=ttl)

    return TokenRefreshResponse(access_token=access)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: TokenRefreshRequest,
    response: Response,
    user: User = Depends(get_current_user),
    redis: redis_async.Redis = Depends(get_redis),
):
    # Add access jti to denylist with TTL = remaining exp.
    # (The access token lives in the Authorization header on this request.)
    # We don't have the access token value here; revoke_user_sessions handles it
    # via the "revoked_before" marker.
    try:
        data = decode_token(payload.refresh_token, expected_type="refresh")
        await redis.delete(refresh_key(data.get("sub") or "", data.get("jti") or ""))
    except HTTPException:
        pass

    try:
        await revoke_user_sessions(redis, user.id)
    except Exception:
        pass

    response.status_code = status.HTTP_204_NO_CONTENT
    return None


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data: dict[str, Any] = {}
    full_name = payload.full_name
    if isinstance(full_name, str) and full_name.strip():
        data["full_name"] = full_name.strip()[:255]

    email = payload.email
    if isinstance(email, str):
        email = email.strip()
        if email and _is_valid_email(email):
            data["email"] = email[:255]

    password = payload.password
    if isinstance(password, str) and password.strip():
        data["hashed_password"] = hash_password(password.strip())

    for k, v in data.items():
        setattr(user, k, v)

    if data:
        user.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(user)

    return UserResponse.model_validate(user)
