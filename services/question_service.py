"""Knowledge Assessment question generation, validation, shuffling, and bank retrieval."""

from __future__ import annotations

import random
from typing import Any

from database.models import get_all_normalized_questions, query_questions, save_question
from services.duplicate_service import is_duplicate_question
from services.gemini_service import (
    GeminiServiceError,
    generate_assessment_questions,
    is_gemini_configured,
)
from utils.helpers import normalize_text
from utils.validators import validate_question_dict


def prepare_question_for_exam(q: dict[str, Any]) -> dict[str, Any]:
    """Shuffle MCQ options and Matching right-hand choices while preserving answer mapping."""
    item = dict(q)
    if item["type"] == "MCQ" and isinstance(item.get("options"), list):
        opts = list(item["options"])
        random.shuffle(opts)
        item["options"] = opts
    elif item["type"] == "Matching" and isinstance(item.get("pairs"), list):
        rights = [pair[1] for pair in item["pairs"]]
        random.shuffle(rights)
        item["shuffled_rights"] = rights
    return item


def generate_exam_questions(
    subject: str,
    chapter: str,
    topic: str,
    difficulty: str,
    count: int,
    formats: list[str],
    use_bank_fallback: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Generate validated, deduplicated exam questions.

    Returns (questions, warnings). Raises GeminiServiceError if Gemini is required
    but not configured or fails.
    """
    warnings: list[str] = []

    if not is_gemini_configured():
        if not use_bank_fallback:
            raise GeminiServiceError(
                "Gemini API key is missing. Configure GEMINI_API_KEY in `.streamlit/secrets.toml` "
                "or enable 'Use stored question bank' to take a test from saved questions."
            )
        bank_qs = query_questions(
            subject=subject,
            topic=topic,
            difficulty=difficulty,
            formats=formats,
            limit=count,
        )
        if len(bank_qs) < count:
            # Broaden to same subject without topic/difficulty filter
            extra = query_questions(subject=subject, formats=formats, limit=count)
            seen = {normalize_text(x["question"]) for x in bank_qs}
            for x in extra:
                if normalize_text(x["question"]) not in seen:
                    bank_qs.append(x)
                    seen.add(normalize_text(x["question"]))
                if len(bank_qs) >= count:
                    break
        if not bank_qs:
            raise GeminiServiceError(
                f"No saved questions found in the local bank for {subject} ({', '.join(formats)}). "
                "Configure your Gemini API key to generate new questions dynamically."
            )
        if len(bank_qs) < count:
            warnings.append(
                f"Only {len(bank_qs)} matching questions were available in the local bank (requested {count})."
            )
        return [prepare_question_for_exam(q) for q in bank_qs[:count]], warnings

    known_norm = get_all_normalized_questions()
    collected: list[dict[str, Any]] = []
    avoid_texts: list[str] = []
    max_rounds = 3

    for round_idx in range(max_rounds):
        needed = count - len(collected)
        if needed <= 0:
            break
        raw_list = generate_assessment_questions(
            subject=subject,
            chapter=chapter,
            topic=topic,
            difficulty=difficulty,
            count=needed,
            formats=formats,
            exclude_questions=avoid_texts,
        )
        for q in raw_list:
            q.setdefault("subject", subject)
            q.setdefault("chapter", chapter)
            q.setdefault("topic", topic)
            q.setdefault("difficulty", difficulty)
            valid, _err = validate_question_dict(q)
            if not valid:
                continue
            if is_duplicate_question(q["question"], known_norm):
                avoid_texts.append(q["question"])
                continue
            known_norm.add(normalize_text(q["question"]))
            avoid_texts.append(q["question"])
            save_question(q, source="gemini")
            collected.append(prepare_question_for_exam(q))
            if len(collected) >= count:
                break

    if not collected:
        raise GeminiServiceError(
            "Gemini did not return any valid, non-duplicate questions. Please try again."
        )
    if len(collected) < count:
        warnings.append(
            f"Generated {len(collected)} unique validated questions out of {count} requested."
        )

    return collected, warnings
