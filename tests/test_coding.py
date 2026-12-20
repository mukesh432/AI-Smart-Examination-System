"""Tests for coding problem validation and Gemini AI code analysis normalization."""

from __future__ import annotations

from services.coding_service import AI_PREDICTED_OUTPUT_LABEL, normalize_ai_analysis
from utils.validators import validate_coding_problem


def test_coding_problem_validation():
    problem = {
        "title": "Sum Two Numbers",
        "language": "Python",
        "topic": "Basics",
        "challenge_type": "Write a program",
        "difficulty": "Easy",
        "statement": "Read two integers and print their sum.",
        "input_format": "Two space-separated integers.",
        "output_format": "Single integer sum.",
        "constraints": "-10^9 <= a, b <= 10^9",
        "sample_input": "2 3",
        "sample_output": "5",
        "starter_code": "a, b = map(int, input().split())\nprint(a + b)",
        "hidden_test_cases": [
            {"input": "10 20", "expected_output": "30"},
            {"input": "-5 5", "expected_output": "0"},
        ],
        "reference_solution": "a, b = map(int, input().split())\nprint(a + b)",
        "hints": ["Use input().split()"],
        "explanation": "Parse both integers and print a + b.",
    }
    ok, err = validate_coding_problem(problem)
    assert ok, err


def test_ai_code_analysis_normalization_and_label():
    raw = {
        "status": "Needs Improvement",
        "score": 78,
        "passed_cases": 1,
        "predicted_output": "5",
        "syntax_errors": [],
        "logical_mistakes": ["Does not handle negative numbers"],
        "time_complexity": "O(1)",
        "space_complexity": "O(1)",
        "concept_explanation": "Basic arithmetic addition.",
        "corrected_code": "print(sum(map(int, input().split())))",
        "strengths": ["Clean input parsing"],
        "weaknesses": ["Missing edge-case check"],
        "improvement_suggestions": ["Handle empty input gracefully"],
        "sql_notes": "",
        "test_case_analysis": [{"case": 1, "passed": True, "ai_assessment": "Matches sample output"}],
    }
    normalized = normalize_ai_analysis(raw, total_cases=2)
    assert normalized["output_label"] == AI_PREDICTED_OUTPUT_LABEL
    assert normalized["output_label"] == "AI-Predicted Output — Not Executed"
    assert normalized["score"] == 78
    assert normalized["passed_cases"] == 1
    assert normalized["total_cases"] == 2
    assert normalized["time_complexity"] == "O(1)"
