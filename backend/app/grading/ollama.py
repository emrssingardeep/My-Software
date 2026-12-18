"""Ollama (offline local LLM) grading helper."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

import httpx

from app.config import get_settings
from app.services.sanitize import clean_text

logger = logging.getLogger(__name__)


def grade_writing_offline(
    text: str, rubric: Optional[Dict[str, Any]] = None
) -> Optional[Dict[str, Any]]:
    settings = get_settings()
    prompt = (
        "You are an English teacher. Score this essay 0-100 on grammar, "
        "vocabulary, structure, ideas. Respond ONLY as JSON with keys "
        "grammar_score, vocabulary_score, structure_score, ideas_score, "
        "total_score, feedback_text."
        f"\n\nEssay:\n{clean_text(text)}"
    )
    if rubric:
        prompt += f"\n\nRubric:\n{json.dumps(rubric)[:1000]}"

    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                f"{settings.ollama_url.rstrip('/')}/api/generate",
                json={"model": "llama3", "prompt": prompt, "stream": False},
            )
            resp.raise_for_status()
            body = resp.json()
            raw = body.get("response") or ""
            data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
            data["scored_by"] = "ollama"
            data["model_used"] = body.get("model", "ollama/llama3")
            data["raw_response"] = raw
            data["tokens_used"] = body.get("eval_count")
            return data
    except Exception as exc:
        logger.warning("Ollama grading failed: %s", exc)
        return None
