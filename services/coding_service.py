"""Coding & Debugging Lab problem generation and Gemini AI code analysis service."""

from __future__ import annotations

import time
from typing import Any

from database.models import save_coding_problem
from services.gemini_service import (
    GeminiServiceError,
    analyze_student_code,
    evaluate_predict_output_answer,
    generate_coding_problem,
    is_gemini_configured,
)
from utils.helpers import get_logger
from utils.validators import validate_coding_problem

logger = get_logger(__name__)

AI_PREDICTED_OUTPUT_LABEL = "AI-Predicted Output — Not Executed"
AI_EVALUATION_LABEL = "AI Evaluation — Not Executed"


def create_ai_coding_problem(
    language: str,
    topic: str,
    challenge_type: str,
    difficulty: str,
    exclude_titles: list[str] | None = None,
) -> dict[str, Any]:
    """Generate, validate, and persist a coding problem using Gemini."""
    if not is_gemini_configured():
        raise GeminiServiceError(
            "Gemini API key is missing. Configure GEMINI_API_KEY in `.streamlit/secrets.toml` "
            "or environment variables to generate coding challenges."
        )

    for _attempt in range(2):
        raw = generate_coding_problem(
            language=language,
            topic=topic,
            challenge_type=challenge_type,
            difficulty=difficulty,
            exclude_titles=exclude_titles,
        )
        raw.setdefault("language", language)
        raw.setdefault("topic", topic)
        raw.setdefault("challenge_type", challenge_type)
        raw.setdefault("difficulty", difficulty)
        ok, err = validate_coding_problem(raw)
        if ok:
            problem_id = save_coding_problem(raw, source="gemini")
            raw["id"] = problem_id
            return raw
        logger.warning("Invalid coding problem from Gemini: %s", err)

    raise GeminiServiceError("Gemini returned an invalid coding problem schema. Please try again.")


def normalize_ai_analysis(raw: dict[str, Any], total_cases: int) -> dict[str, Any]:
    """Normalize and validate the structured AI code analysis payload."""
    status = str(raw.get("status", "Needs Improvement"))
    if status not in ("Correct", "Needs Improvement", "Incorrect"):
        status = "Needs Improvement"

    try:
        score = max(0, min(100, int(raw.get("score", 0))))
    except (TypeError, ValueError):
        score = 0

    try:
        passed_cases = max(0, min(total_cases, int(raw.get("passed_cases", 0))))
    except (TypeError, ValueError):
        passed_cases = 0

    def _as_str_list(val: Any) -> list[str]:
        if not isinstance(val, list):
            return []
        return [str(x).strip() for x in val if str(x).strip()]

    tc_list = raw.get("test_case_analysis")
    normalized_tcs: list[dict[str, Any]] = []
    if isinstance(tc_list, list):
        for idx, tc in enumerate(tc_list, start=1):
            if isinstance(tc, dict):
                normalized_tcs.append(
                    {
                        "case": int(tc.get("case", idx)),
                        "passed": bool(tc.get("passed", False)),
                        "ai_assessment": str(tc.get("ai_assessment", "")).strip(),
                    }
                )

    return {
        "status": status,
        "score": score,
        "passed_cases": passed_cases,
        "total_cases": total_cases,
        "output_label": AI_PREDICTED_OUTPUT_LABEL,
        "predicted_output": str(raw.get("predicted_output", "")).strip(),
        "syntax_errors": _as_str_list(raw.get("syntax_errors")),
        "logical_mistakes": _as_str_list(raw.get("logical_mistakes")),
        "time_complexity": str(raw.get("time_complexity", "N/A")).strip() or "N/A",
        "space_complexity": str(raw.get("space_complexity", "N/A")).strip() or "N/A",
        "concept_explanation": str(raw.get("concept_explanation", "")).strip(),
        "corrected_code": str(raw.get("corrected_code", "")).strip(),
        "strengths": _as_str_list(raw.get("strengths")),
        "weaknesses": _as_str_list(raw.get("weaknesses")),
        "improvement_suggestions": _as_str_list(raw.get("improvement_suggestions")),
        "sql_notes": str(raw.get("sql_notes", "")).strip(),
        "test_case_analysis": normalized_tcs,
    }


def evaluate_code_with_gemini(
    problem: dict[str, Any],
    student_code: str,
    sample_only: bool = False,
) -> dict[str, Any]:
    """Evaluate student code with Gemini AI reasoning without host execution."""
    if not student_code or not student_code.strip():
        raise GeminiServiceError("Please write or paste your code before running AI analysis.")

    if not is_gemini_configured():
        raise GeminiServiceError(
            "Gemini API key is not configured. Add `GEMINI_API_KEY` in `.streamlit/secrets.toml` "
            "or environment variables to analyze code."
        )

    total_cases = 1 if sample_only else len(problem.get("hidden_test_cases", []))
    t0 = time.perf_counter()
    raw = analyze_student_code(problem=problem, student_code=student_code, sample_only=sample_only)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    normalized = normalize_ai_analysis(raw, total_cases=max(1, total_cases))
    normalized["analysis_time_ms"] = elapsed_ms
    return normalized


def normalize_predict_output_eval(raw: dict[str, Any], expected_fallback: str = "") -> dict[str, Any]:
    """Normalize Gemini evaluation output for Predict the Output challenges."""
    status = str(raw.get("status", "Incorrect"))
    if status not in ("Correct", "Partially Correct", "Incorrect"):
        status = "Incorrect"

    try:
        max_marks = max(1, int(raw.get("max_marks", 10)))
    except (TypeError, ValueError):
        max_marks = 10

    try:
        marks = max(0, min(max_marks, int(raw.get("marks", 0))))
    except (TypeError, ValueError):
        marks = 0

    def _as_list(val: Any) -> list[str]:
        if not isinstance(val, list):
            return []
        return [str(x).strip() for x in val if str(x).strip()]

    return {
        "eval_label": AI_EVALUATION_LABEL,
        "status": status,
        "marks": marks,
        "max_marks": max_marks,
        "expected_output": str(raw.get("expected_output") or expected_fallback).strip(),
        "explanation": str(raw.get("explanation", "")).strip(),
        "step_by_step_reasoning": _as_list(raw.get("step_by_step_reasoning")),
        "common_mistakes": _as_list(raw.get("common_mistakes")),
    }


def evaluate_predict_output_with_gemini(
    problem: dict[str, Any],
    student_output: str,
) -> dict[str, Any]:
    """Evaluate a student's predicted output using Gemini AI reasoning."""
    if not student_output or not student_output.strip():
        raise GeminiServiceError("Please enter your predicted output before submitting.")

    if not is_gemini_configured():
        raise GeminiServiceError(
            "Gemini API key is not configured. Add `GEMINI_API_KEY` in `.streamlit/secrets.toml` "
            "or environment variables to evaluate your answer."
        )

    t0 = time.perf_counter()
    raw = evaluate_predict_output_answer(problem=problem, student_output=student_output)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    normalized = normalize_predict_output_eval(
        raw, expected_fallback=str(problem.get("sample_output", ""))
    )
    normalized["analysis_time_ms"] = elapsed_ms
    return normalized
