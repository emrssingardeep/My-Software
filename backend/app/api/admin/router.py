"""Administrative endpoints: stats, AI mode, health, audit log."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import httpx
import redis.asyncio as redis_async
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.redis import get_redis
from app.db.session import get_db
from app.middleware.auth import require_role
from app.models.ai_feedback import AIFeedback
from app.models.enums import UserRole
from app.models.exercise import Exercise
from app.models.settings import SystemSetting
from app.models.submission import Submission
from app.models.user import User
from app.schemas.common import AIModeRequest
from app.services.ai_mode import VALID_MODES, resolve_ai_mode_async
from app.services.storage import total_storage_mb


router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
settings = get_settings()


@router.get("/stats")
async def stats(
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
    _: User = Depends(require_role(UserRole.admin)),
):
    sessions = 0
    try:
        async for _k in redis.scan_iter(match="refresh:*", count=200):
            sessions += 1
    except Exception:
        pass

    async def _count(stmt):
        return int((await db.execute(stmt)).scalar() or 0)

    total_users = await _count(select(func.count(User.id)).where(User.deleted_at.is_(None)))
    total_teachers = await _count(
        select(func.count(User.id)).where(
            User.deleted_at.is_(None), User.role == UserRole.teacher
        )
    )
    total_students = await _count(
        select(func.count(User.id)).where(
            User.deleted_at.is_(None), User.role == UserRole.student
        )
    )
    total_submissions = await _count(select(func.count(Submission.id)))
    total_exercises = await _count(
        select(func.count(Exercise.id)).where(Exercise.deleted_at.is_(None))
    )

    try:
        storage = await asyncio.to_thread(total_storage_mb)
    except Exception:
        storage = 0.0

    return {
        "active_sessions": sessions,
        "total_users": total_users,
        "total_teachers": total_teachers,
        "total_students": total_students,
        "total_submissions": total_submissions,
        "total_exercises": total_exercises,
        "storage_used_mb": storage,
    }


@router.get("/ai-mode")
async def get_ai_mode(
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
    _: User = Depends(require_role(UserRole.admin)),
):
    info = await resolve_ai_mode_async(redis=redis, db=db)
    mode = info["mode"]
    return {
        "mode": mode,
        "ai_mode": mode,
        "ai_provider": mode,
        "source": info["source"],
        "env_default": info["env_default"],
        "valid_modes": sorted(VALID_MODES),
    }


@router.post("/ai-mode")
async def set_ai_mode(
    payload: AIModeRequest,
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
    _: User = Depends(require_role(UserRole.admin)),
):
    mode = (payload.mode or "").strip().lower()
    if mode not in VALID_MODES:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"invalid mode: {mode}"
        )

    # Write DB first
    row = (
        await db.execute(select(SystemSetting).where(SystemSetting.key == "ai_provider"))
    ).scalar_one_or_none()
    if row is None:
        db.add(SystemSetting(key="ai_provider", value=mode))
    else:
        row.value = mode
    await db.commit()

    try:
        await redis.set("ai_provider", mode)
    except Exception as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Session store unavailable: Redis down ({exc})",
        )

    return {"mode": mode, "source": "redis"}


@router.get("/ai-usage")
async def ai_usage(
    days: int = Query(default=7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    start = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        await db.execute(
            select(
                func.date_trunc("day", Submission.submitted_at).label("day"),
                func.count(AIFeedback.submission_id).label("calls"),
                func.sum(AIFeedback.tokens_used).label("tokens"),
            )
            .join(Submission, Submission.id == AIFeedback.submission_id)
            .where(Submission.submitted_at >= start)
            .group_by("day")
            .order_by("day")
        )
    ).all()

    return [
        {
            "day": r.day.date().isoformat() if r.day else None,
            "calls": int(r.calls or 0),
            "tokens": int(r.tokens or 0),
        }
        for r in rows
    ]


async def _check_http(url: str) -> tuple[str, str]:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.head(url)
        return ("ok", f"HTTP {resp.status_code}")
    except Exception as exc:
        return ("down", str(exc))


@router.get("/health")
async def admin_health(
    db: AsyncSession = Depends(get_db),
    redis: redis_async.Redis = Depends(get_redis),
    _: User = Depends(require_role(UserRole.admin)),
):
    services: list[dict] = []
    overall = "ok"

    # Postgres
    try:
        await db.execute(text("SELECT 1"))
        services.append({"name": "postgres", "status": "ok", "detail": "SELECT 1"})
    except Exception as exc:
        services.append({"name": "postgres", "status": "down", "detail": str(exc)})
        overall = "degraded"

    # Redis
    try:
        await redis.ping()
        services.append({"name": "redis", "status": "ok", "detail": "PONG"})
    except Exception as exc:
        services.append({"name": "redis", "status": "down", "detail": str(exc)})
        overall = "degraded"

    # MinIO
    scheme = "https" if settings.minio_secure else "http"
    minio_url = f"{scheme}://{settings.minio_endpoint}/minio/health/live"
    status_s, detail = await _check_http(minio_url)
    services.append({"name": "minio", "status": status_s, "detail": detail})
    if status_s != "ok":
        overall = "degraded"

    # LanguageTool
    status_s, detail = await _check_http(settings.languagetool_url.rstrip("/"))
    services.append({"name": "languagetool", "status": status_s, "detail": detail})
    if status_s != "ok":
        overall = "degraded"

    # Whisper
    status_s, detail = await _check_http(settings.whisper_service_url.rstrip("/"))
    services.append({"name": "whisper", "status": status_s, "detail": detail})
    if status_s != "ok":
        overall = "degraded"

    return {"status": overall, "services": services}


@router.get("/audit-log")
async def audit_log(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    rows = (
        await db.execute(
            select(Submission).order_by(Submission.submitted_at.desc()).limit(limit)
        )
    ).scalars().all()
    return [
        {
            "submission_id": str(s.id),
            "exercise_id": str(s.exercise_id),
            "student_id": str(s.student_id),
            "status": s.status.value if s.status else None,
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
        }
        for s in rows
    ]
