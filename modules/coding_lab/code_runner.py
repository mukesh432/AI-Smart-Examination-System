"""Coding Lab AI evaluation & submission persistence handler."""

from __future__ import annotations

from typing import Any

from database.models import save_coding_submission
from services.coding_service import (
    evaluate_code_with_gemini,
    evaluate_predict_output_with_gemini,
)


def run_sample_ai_check(problem: dict[str, Any], code: str) -> dict[str, Any]:
    """Predict sample output and run a quick AI check without executing code on host."""
    return evaluate_code_with_gemini(problem=problem, student_code=code, sample_only=True)


def submit_coding_solution(candidate_name: str, problem: dict[str, Any], code: str) -> dict[str, Any]:
    """Evaluate student code against requirements and hidden cases via Gemini and persist."""
    result = evaluate_code_with_gemini(problem=problem, student_code=code, sample_only=False)

    db_status = (
        "Passed"
        if result["status"] == "Correct"
        else ("Partial" if result["status"] == "Needs Improvement" else "Failed")
    )
    err_summary = "; ".join(result["syntax_errors"] + result["logical_mistakes"])

    details_payload = {
        "mode": "code",
        "score": result["score"],
        "max_score": 100,
        "output_label": result["output_label"],
        "predicted_output": result["predicted_output"],
        "time_complexity": result["time_complexity"],
        "space_complexity": result["space_complexity"],
        "syntax_errors": result["syntax_errors"],
        "logical_mistakes": result["logical_mistakes"],
        "strengths": result["strengths"],
        "weaknesses": result["weaknesses"],
        "improvement_suggestions": result["improvement_suggestions"],
        "concept_explanation": result["concept_explanation"],
        "corrected_code": result["corrected_code"],
        "sql_notes": result["sql_notes"],
        "test_case_analysis": result["test_case_analysis"],
    }

    save_coding_submission(
        candidate_name=candidate_name,
        problem_id=problem.get("id"),
        problem_title=problem["title"],
        language=problem["language"],
        topic=problem["topic"],
        difficulty=problem["difficulty"],
        code=code,
        status=db_status,
        passed_cases=result["passed_cases"],
        total_cases=result["total_cases"],
        execution_time_ms=result["analysis_time_ms"],
        stdout=result["predicted_output"],
        stderr=err_summary,
        test_results=details_payload,
    )
    return result


def submit_predict_output_answer(
    candidate_name: str,
    problem: dict[str, Any],
    student_output: str,
) -> dict[str, Any]:
    """Evaluate a Predict-the-Output submission via Gemini and persist to SQLite."""
    result = evaluate_predict_output_with_gemini(problem=problem, student_output=student_output)

    db_status = (
        "Passed"
        if result["status"] == "Correct"
        else ("Partial" if result["status"] == "Partially Correct" else "Failed")
    )

    details_payload = {
        "mode": "predict_output",
        "eval_label": result["eval_label"],
        "score": result["marks"],
        "max_score": result["max_marks"],
        "student_output": student_output,
        "expected_output": result["expected_output"],
        "explanation": result["explanation"],
        "step_by_step_reasoning": result["step_by_step_reasoning"],
        "common_mistakes": result["common_mistakes"],
    }

    save_coding_submission(
        candidate_name=candidate_name,
        problem_id=problem.get("id"),
        problem_title=problem["title"],
        language=problem["language"],
        topic=problem["topic"],
        difficulty=problem["difficulty"],
        code=student_output,
        status=db_status,
        passed_cases=1 if result["status"] == "Correct" else 0,
        total_cases=1,
        execution_time_ms=result["analysis_time_ms"],
        stdout=result["expected_output"],
        stderr="" if result["status"] == "Correct" else result["explanation"],
        test_results=details_payload,
    )
    return result
