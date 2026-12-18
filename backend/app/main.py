"""FastAPI entry point."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.classes import router as classes_router
from app.api.exercises import router as exercises_router
from app.api.grades import router as grades_router
from app.api.modules import router as modules_router
from app.api.notifications import router as notifications_router
from app.api.submissions import router as submissions_router
from app.api.users import router as users_router
from app.config import get_settings
from app.db.redis import redis_client
from app.services import storage


logger = logging.getLogger("english_lab")
logging.basicConfig(level=logging.INFO)
settings = get_settings()


limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm Redis
    try:
        await redis_client.ping()
    except Exception as exc:
        logger.warning("Redis not reachable at startup: %s", exc)

    # Make sure MinIO buckets exist
    try:
        await asyncio.to_thread(storage.ensure_buckets)
    except Exception as exc:
        logger.warning("Could not ensure MinIO buckets: %s", exc)

    yield

    try:
        await redis_client.aclose()
    except Exception:
        pass


app = FastAPI(
    title="ICT English Lab API",
    version="0.1.0",
    redirect_slashes=False,
    lifespan=lifespan,
)

app.state.limiter = limiter

allowed_origins = {settings.frontend_url, "http://localhost:3000"}
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(allowed_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "environment": settings.environment}


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(classes_router)
app.include_router(modules_router)
app.include_router(exercises_router)
app.include_router(submissions_router)
app.include_router(grades_router)
app.include_router(notifications_router)
app.include_router(admin_router)
