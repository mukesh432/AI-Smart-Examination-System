"""Exam answer evaluation, partial marking, and performance analytics."""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from utils.helpers import normalize_text


def _is_answered(q_type: str, given: Any) -> bool:
    if given is None:
        return False
    if q_type == "Matching":
        return isinstance(given, dict) and any(v is not None and str(v).strip() != "" for v in given.values())
    return str(given).strip() != ""


def evaluate_question(q: dict[str, Any], given: Any) -> tuple[float, float, str]:
    """Evaluate a single question.

    Returns (earned_score, max_score, status_label) where status_label is
    'Correct', 'Partial', or 'Incorrect' (or 'Unanswered').
    """
    q_type = q["type"]
    expected = q["answer"]
    max_score = 1.0

    if not _is_answered(q_type, given):
        return 0.0, max_score, "Unanswered"

    if q_type in ("MCQ", "True / False"):
        ok = str(given).strip() == str(expected).strip()
        return (1.0 if ok else 0.0), max_score, ("Correct" if ok else "Incorrect")

    if q_type == "Fill in the blank":
        ok = normalize_text(str(given)) == normalize_text(str(expected))
        return (1.0 if ok else 0.0), max_score, ("Correct" if ok else "Incorrect")

    if q_type == "Matching":
        if not isinstance(given, dict) or not isinstance(expected, dict) or not expected:
            return 0.0, max_score, "Incorrect"
        matched = sum(1 for k, v in expected.items() if given.get(k) == v)
        total_pairs = len(expected)
        ratio = round(matched / total_pairs, 2)
        if matched == total_pairs:
            return 1.0, max_score, "Correct"
        if matched > 0:
            return ratio, max_score, "Partial"
        return 0.0, max_score, "Incorrect"

    if q_type in ("Short Answer", "Conceptual"):
        norm_given = normalize_text(str(given))
        norm_expected = normalize_text(str(expected))
        if not norm_given:
            return 0.0, max_score, "Unanswered"
        if norm_given == norm_expected:
            return 1.0, max_score, "Correct"

        keywords = [normalize_text(k) for k in q.get("keywords", []) if normalize_text(k)]
        if not keywords:
            keywords = [w for w in norm_expected.split() if len(w) > 3][:6]

        if not keywords:
            return 0.0, max_score, "Incorrect"

        hits = sum(1 for kw in keywords if kw in norm_given)
        coverage = hits / len(keywords)
        if coverage >= 0.75:
            return 1.0, max_score, "Correct"
        if coverage >= 0.25:
            return round(coverage, 2), max_score, "Partial"
        return 0.0, max_score, "Incorrect"

    return 0.0, max_score, "Incorrect"


def evaluate_exam(questions: list[dict[str, Any]], answers: dict[str, Any]) -> dict[str, Any]:
    """Evaluate an entire exam attempt and compute breakdown analytics."""
    rows: list[dict[str, Any]] = []
    total_score = 0.0
    max_score = 0.0
    attempted_count = 0
    correct_count = 0
    partial_count = 0
    incorrect_count = 0
    unanswered_count = 0

    topic_stats: dict[str, dict[str, float]] = defaultdict(lambda: {"earned": 0.0, "max": 0.0, "count": 0})
    subject_stats: dict[str, dict[str, float]] = defaultdict(lambda: {"earned": 0.0, "max": 0.0, "count": 0})

    for idx, q in enumerate(questions):
        given = answers.get(str(idx), answers.get(idx))
        earned, q_max, status = evaluate_question(q, given)
        total_score += earned
        max_score += q_max

        if status == "Unanswered":
            unanswered_count += 1
        else:
            attempted_count += 1
            if status == "Correct":
                correct_count += 1
            elif status == "Partial":
                partial_count += 1
            else:
                incorrect_count += 1

        subj = q.get("subject", "General")
        top = q.get("topic", "General")
        subject_stats[subj]["earned"] += earned
        subject_stats[subj]["max"] += q_max
        subject_stats[subj]["count"] += 1
        topic_stats[top]["earned"] += earned
        topic_stats[top]["max"] += q_max
        topic_stats[top]["count"] += 1

        formatted_given = (
            json.dumps(given, ensure_ascii=False)
            if isinstance(given, dict)
            else (str(given) if _is_answered(q["type"], given) else "Not answered")
        )
        formatted_expected = (
            json.dumps(q["answer"], ensure_ascii=False)
            if isinstance(q["answer"], dict)
            else str(q["answer"])
        )

        rows.append(
            {
                "Question": q["question"],
                "Type": q["type"],
                "Subject": subj,
                "Topic": top,
                "Difficulty": q.get("difficulty", "Medium"),
                "Your answer": formatted_given,
                "Correct answer": formatted_expected,
                "Score": f"{earned:.2g}/{q_max:.2g}",
                "Earned": earned,
                "Result": status,
                "Explanation": q.get("explanation", ""),
            }
        )

    pct = round((total_score / max_score) * 100, 1) if max_score > 0 else 0.0

    weak_topics = [
        t
        for t, s in topic_stats.items()
        if s["max"] > 0 and (s["earned"] / s["max"]) * 100 < 60.0
    ]

    suggestions: list[str] = []
    if pct >= 80:
        suggestions.append("Excellent mastery! Challenge yourself with Hard difficulty or new chapters.")
    elif pct >= 50:
        suggestions.append("Solid foundation. Focus on reviewing partial/incorrect explanations below.")
    else:
        suggestions.append("Core concepts need reinforcement. Revisit fundamentals before retaking.")

    if weak_topics:
        suggestions.append(f"Priority revision topics (<60%): {', '.join(weak_topics)}.")
    if unanswered_count > 0:
        suggestions.append(f"Time management tip: {unanswered_count} question(s) were left unanswered.")

    return {
        "total_questions": len(questions),
        "attempted_count": attempted_count,
        "correct_count": correct_count,
        "partial_count": partial_count,
        "incorrect_count": incorrect_count,
        "unanswered_count": unanswered_count,
        "score": round(total_score, 2),
        "max_score": round(max_score, 2),
        "percentage": pct,
        "rows": rows,
        "topic_breakdown": [
            {
                "Topic": t,
                "Accuracy (%)": round((s["earned"] / s["max"]) * 100, 1) if s["max"] else 0.0,
                "Questions": int(s["count"]),
            }
            for t, s in topic_stats.items()
        ],
        "subject_breakdown": [
            {
                "Subject": sub,
                "Accuracy (%)": round((s["earned"] / s["max"]) * 100, 1) if s["max"] else 0.0,
                "Questions": int(s["count"]),
            }
            for sub, s in subject_stats.items()
        ],
        "weak_areas": weak_topics,
        "suggestions": suggestions,
    }
