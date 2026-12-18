"""Deterministic offline grading engine."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from app.services import grammar as _grammar
from app.services.sanitize import clean_text


_FILLER_WORDS = {"um", "uh", "like", "you know", "so", "actually", "basically", "literally"}


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------
def _tokenise(text: str) -> List[str]:
    return [t.lower() for t in re.findall(r"[A-Za-z']+", text)]


def _grammar_score(text: str, issues: Optional[List[dict]]) -> tuple[float, bool]:
    """Return (score 0-100, service_down flag)."""

    if issues is None:
        # Service down — fall back to heuristic
        return _heuristic_grammar(text), True

    words = max(1, len(_tokenise(text)))
    err_per_100 = (len(issues) / words) * 100.0
    score = max(0.0, 100.0 - err_per_100 * 8.0)
    return min(100.0, score), False


def _heuristic_grammar(text: str) -> float:
    if not text.strip():
        return 0.0
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if not sentences:
        return 40.0
    # Very rough heuristics: punctuation / capitalisation / sentence length
    caps_ok = sum(1 for s in sentences if s.strip()[:1].isupper())
    cap_ratio = caps_ok / len(sentences)
    avg_len = sum(len(s.split()) for s in sentences) / len(sentences)
    length_ok = 1.0 if 6 <= avg_len <= 28 else 0.5
    return round(50.0 + 30.0 * cap_ratio + 20.0 * length_ok, 2)


def _vocab_score(tokens: List[str]) -> float:
    if not tokens:
        return 0.0
    ttr = len(set(tokens)) / len(tokens)  # type/token ratio
    long_words = sum(1 for t in tokens if len(t) >= 7) / len(tokens)
    return round(min(100.0, (ttr * 70.0) + (long_words * 150.0)), 2)


def _structure_score(text: str) -> float:
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if not sentences:
        return 0.0
    para_score = min(1.0, len(paragraphs) / 3.0)
    sent_score = min(1.0, len(sentences) / 5.0)
    return round(50.0 * para_score + 50.0 * sent_score, 2)


def _ideas_score(text: str, rubric: Optional[Dict[str, Any]]) -> float:
    tokens = set(_tokenise(text))
    if not tokens:
        return 0.0
    keywords: List[str] = []
    if rubric:
        raw = rubric.get("keywords") or rubric.get("prompt_keywords") or []
        if isinstance(raw, str):
            keywords = _tokenise(raw)
        elif isinstance(raw, list):
            for k in raw:
                keywords.extend(_tokenise(str(k)))
    if not keywords:
        # Reward essays that contain more than 50 unique words
        return round(min(100.0, len(tokens) * 1.5), 2)
    hits = sum(1 for k in keywords if k in tokens)
    return round(min(100.0, (hits / max(1, len(keywords))) * 100.0), 2)


def grade_writing(text: str, rubric: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Score a writing submission.  Fully offline-safe."""

    text = clean_text(text or "")
    rubric = rubric or {}

    issues = _grammar.check_grammar_sync(text) if text else []
    grammar_score, service_down = _grammar_score(text, issues)

    tokens = _tokenise(text)
    vocabulary_score = _vocab_score(tokens)
    structure_score = _structure_score(text)
    ideas_score = _ideas_score(text, rubric)

    total = round(
        grammar_score * 0.30
        + vocabulary_score * 0.25
        + structure_score * 0.25
        + ideas_score * 0.20,
        2,
    )

    grammar_suggestions: List[str] = []
    if issues:
        for item in issues[:5]:
            msg = item.get("message", "")
            reps = item.get("replacements") or []
            if reps:
                grammar_suggestions.append(f"{msg} Try: {', '.join(reps[:3])}")
            else:
                grammar_suggestions.append(msg)

    vocab_suggestions: List[str] = []
    if vocabulary_score < 60:
        vocab_suggestions.append(
            "Try varying your word choice — repeated words lower your vocabulary score."
        )
    if len(tokens) < 60:
        vocab_suggestions.append("Expand your response: aim for at least 80 words.")

    encouragement = (
        "Great effort — keep practising!"
        if total < 60
        else "Nice work — refine the details to push this higher."
    )
    if total >= 85:
        encouragement = "Excellent work!"

    feedback_text = (
        f"Grammar: {grammar_score:.0f}/100, Vocabulary: {vocabulary_score:.0f}/100, "
        f"Structure: {structure_score:.0f}/100, Ideas: {ideas_score:.0f}/100."
    )

    result: Dict[str, Any] = {
        "grammar_score": grammar_score,
        "vocabulary_score": vocabulary_score,
        "structure_score": structure_score,
        "ideas_score": ideas_score,
        "total_score": total,
        "feedback_text": feedback_text,
        "grammar_suggestions": grammar_suggestions,
        "vocabulary_suggestions": vocab_suggestions,
        "encouragement": encouragement,
        "scored_by": "rules",
    }
    if service_down:
        result["service_down"] = True
    return result


# ---------------------------------------------------------------------------
# Speaking
# ---------------------------------------------------------------------------
def grade_speaking(transcript: str, confidence: float = 0.0) -> Dict[str, Any]:
    text = clean_text(transcript or "")
    tokens = _tokenise(text)
    word_count = len(tokens)

    filler_count = 0
    lowered = text.lower()
    for filler in _FILLER_WORDS:
        filler_count += len(re.findall(rf"\b{re.escape(filler)}\b", lowered))
    filler_ratio = (filler_count / word_count) if word_count else 0.0

    fluency_score = max(0.0, 100.0 - filler_ratio * 400.0)
    if word_count < 15:
        fluency_score *= 0.4

    vocabulary_score = _vocab_score(tokens)

    confidence_pct = max(0.0, min(100.0, confidence * 100.0))
    total = round(
        fluency_score * 0.45 + vocabulary_score * 0.35 + confidence_pct * 0.20, 2
    )

    suggestions: List[str] = []
    if filler_ratio > 0.05:
        suggestions.append("Try to reduce filler words like 'um' and 'uh'.")
    if word_count < 40:
        suggestions.append("Speak for a bit longer to give a fuller answer.")
    if vocabulary_score < 60:
        suggestions.append("Vary your vocabulary — repeat key ideas with different words.")

    feedback_text = (
        f"Fluency: {fluency_score:.0f}/100, Vocabulary: {vocabulary_score:.0f}/100, "
        f"Transcript confidence: {confidence_pct:.0f}%."
    )

    return {
        "transcript": text,
        "transcript_confidence": round(confidence, 3),
        "fluency_score": round(fluency_score, 2),
        "vocabulary_score": vocabulary_score,
        "total_score": total,
        "feedback_text": feedback_text,
        "suggestions": suggestions,
        "scored_by": "rules",
    }


# ---------------------------------------------------------------------------
# Objective (reading / listening) auto-scoring
# ---------------------------------------------------------------------------
def _coerce_content(content: Any) -> Dict[str, Any]:
    if isinstance(content, dict):
        return content
    if isinstance(content, str):
        try:
            data = json.loads(content)
            if isinstance(data, dict):
                return data
        except Exception:
            return {}
    return {}


def _match(student: str, key: str) -> bool:
    return bool(student) and student.lower().strip() in key.lower().strip()


def score_from_answer_key(content: Any, response_text: Any) -> Optional[float]:
    """Compare answers against ``content.questions[].answer`` or ``answer_key``.

    Each question is correct if the student's answer (lowercased, stripped) is
    a substring of the key (lowercased, stripped).
    """

    data = _coerce_content(content)
    if not data:
        return None

    key_map: Dict[str, str] = {}
    questions = data.get("questions")
    if isinstance(questions, list) and questions:
        for idx, q in enumerate(questions):
            if not isinstance(q, dict):
                continue
            qid = str(q.get("id") or q.get("question_id") or idx)
            answer = q.get("answer") or q.get("correct") or q.get("key")
            if answer is None:
                continue
            key_map[qid] = str(answer)

    if not key_map:
        ak = data.get("answer_key")
        if isinstance(ak, dict):
            key_map = {str(k): str(v) for k, v in ak.items()}
        elif isinstance(ak, list):
            key_map = {str(i): str(v) for i, v in enumerate(ak)}

    if not key_map:
        return None

    # Parse student answers
    raw = response_text
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            raw = None

    student_map: Dict[str, str] = {}
    if isinstance(raw, dict):
        if "answers" in raw and isinstance(raw["answers"], list):
            for idx, item in enumerate(raw["answers"]):
                if isinstance(item, dict):
                    qid = str(item.get("question_id") or item.get("id") or idx)
                    student_map[qid] = str(item.get("answer") or "")
                else:
                    student_map[str(idx)] = str(item)
        else:
            student_map = {str(k): str(v) for k, v in raw.items()}
    elif isinstance(raw, list):
        for idx, item in enumerate(raw):
            if isinstance(item, dict):
                qid = str(item.get("question_id") or item.get("id") or idx)
                student_map[qid] = str(item.get("answer") or "")
            else:
                student_map[str(idx)] = str(item)

    total = len(key_map)
    if total == 0:
        return None

    correct = 0
    for qid, key in key_map.items():
        student = student_map.get(qid, "")
        if _match(student, key):
            correct += 1

    return float(round(correct / total * 100))
