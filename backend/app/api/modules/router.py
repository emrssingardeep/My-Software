"""Module (listening / reading / writing / speaking) endpoint."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.middleware.auth import get_current_user
from app.models.enums import ModuleType
from app.models.module import Module
from app.models.user import User
from app.schemas.common import ModuleOut


router = APIRouter(prefix="/api/v1/modules", tags=["modules"])


_DEFAULT_MODULES = {
    ModuleType.listening: ("Listening", "Audio-based comprehension", "ear"),
    ModuleType.reading: ("Reading", "Reading comprehension and vocabulary", "book"),
    ModuleType.writing: ("Writing", "Short-answer and essay practice", "pencil"),
    ModuleType.speaking: ("Speaking", "Recorded speaking prompts", "mic"),
}


async def _ensure_defaults(db: AsyncSession) -> list[Module]:
    existing = (await db.execute(select(Module))).scalars().all()
    have = {m.module_type for m in existing}
    created = False
    for mtype, (title, desc, icon) in _DEFAULT_MODULES.items():
        if mtype not in have:
            db.add(
                Module(
                    module_type=mtype,
                    title=title,
                    description=desc,
                    icon=icon,
                )
            )
            created = True
    if created:
        await db.commit()
        existing = (await db.execute(select(Module))).scalars().all()
    return existing


@router.get("", response_model=List[ModuleOut])
@router.get("/", response_model=List[ModuleOut])
async def list_modules(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = await _ensure_defaults(db)
    return [ModuleOut.model_validate(m) for m in rows]
