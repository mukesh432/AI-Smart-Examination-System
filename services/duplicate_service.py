"""Duplicate question detection using normalized text and token similarity."""

from __future__ import annotations

from database.models import get_all_normalized_questions
from utils.helpers import normalize_text


def _token_jaccard(a: str, b: str) -> float:
    tokens_a = set(a.split())
    tokens_b = set(b.split())
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def is_duplicate_question(
    question_text: str,
    existing_normalized: set[str] | None = None,
    similarity_threshold: float = 0.85,
) -> bool:
    """Return True if question_text is an exact or near-duplicate of an existing question."""
    norm = normalize_text(question_text)
    if not norm:
        return True

    known = existing_normalized if existing_normalized is not None else get_all_normalized_questions()
    if norm in known:
        return True

    for existing in known:
        if _token_jaccard(norm, existing) >= similarity_threshold:
            return True
    return False
