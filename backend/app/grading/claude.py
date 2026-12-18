"""Thin Claude API wrapper used in online/hybrid modes."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

from app.config import get_settings
from app.services.sanitize import clean_text

logger = logging.getLogger(__name__)


def grade_writing_online(
    text: str, rubric: Optional[Dict[str, Any]] = None
) -> Optional[Dict[str, Any]]:
    """Call Claude for a writing score.  Returns ``None`` on failure."""

    settings = get_settings()
    if not settings.claude_api_key:
        return None
    try:
        import anthropic  # type: ignore
    except Exception:  # pragma: no cover
        return None

    try:
        client = anthropic.Anthropic(api_key=settings.claude_api_key)
        prompt = (
            "Score this student essay 0-100 on grammar, vocabulary, structure, "
            "and ideas. Respond as JSON with keys grammar_score, vocabulary_score, "
            "structure_score, ideas_score, total_score, feedback_text."
            f"\n\nEssay:\n{clean_text(text)}"
        )
        if rubric:
            prompt += f"\n\nRubric:\n{json.dumps(rubric)[:1000]}"

        resp = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=600,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = "".join(
            block.text for block in resp.content if getattr(block, "type", "") == "text"
        )
        data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
        data["scored_by"] = "claude"
        data["model_used"] = "claude-3-haiku-20240307"
        data["raw_response"] = raw
        data["tokens_used"] = getattr(resp.usage, "output_tokens", None)
        return data
    except Exception as exc:
        logger.warning("Claude grading failed: %s", exc)
        return None
