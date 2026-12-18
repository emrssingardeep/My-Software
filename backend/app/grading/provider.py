"""Grading-provider selection chain."""

from __future__ import annotations

import hashlib
import logging
from typing import Any, Dict, Optional

from app.grading.claude import grade_writing_online
from app.grading.ollama import grade_writing_offline
from app.grading.rules import grade_writing as grade_writing_rules

logger = logging.getLogger(__name__)


def _prompt_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def run_grader(
    mode: str, text: str, rubric: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Dispatch to the configured chain: rules / online / offline / hybrid."""

    mode = (mode or "rules").lower()
    rubric = rubric or {}

    def _finalise(result: Dict[str, Any]) -> Dict[str, Any]:
        result.setdefault("model_used", result.get("scored_by", "rules"))
        result["prompt_hash"] = _prompt_hash(text)
        return result

    if mode == "online":
        online = grade_writing_online(text, rubric)
        if online:
            return _finalise(online)
        return _finalise(grade_writing_rules(text, rubric))

    if mode == "offline":
        offline = grade_writing_offline(text, rubric)
        if offline:
            return _finalise(offline)
        return _finalise(grade_writing_rules(text, rubric))

    if mode == "hybrid":
        for fn in (grade_writing_online, grade_writing_offline):
            try:
                result = fn(text, rubric)
            except Exception:  # pragma: no cover
                result = None
            if result:
                return _finalise(result)
        return _finalise(grade_writing_rules(text, rubric))

    # Default: rules
    return _finalise(grade_writing_rules(text, rubric))
