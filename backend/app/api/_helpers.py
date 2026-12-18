"""Shared router utilities."""

from __future__ import annotations

import copy
import uuid
from typing import Any

from fastapi import HTTPException, status


def parse_uuid(value: Any, *, message: str = "Not found") -> uuid.UUID:
    """Coerce a path parameter to a UUID, raising 404 on failure."""

    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=message)


_ANSWER_KEYS = ("answer", "correct", "key", "answer_key", "answers", "correct_answer")


def strip_answer_keys(content: Any) -> Any:
    """Recursively remove answer-key fields from exercise content."""

    if content is None:
        return None
    data = copy.deepcopy(content)

    def _scrub(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {
                k: _scrub(v)
                for k, v in obj.items()
                if k.lower() not in _ANSWER_KEYS
            }
        if isinstance(obj, list):
            return [_scrub(v) for v in obj]
        return obj

    return _scrub(data)
