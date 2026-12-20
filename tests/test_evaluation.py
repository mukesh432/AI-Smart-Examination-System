"""Tests for evaluation, partial marking, and PDF/CSV/JSON report exports."""

from __future__ import annotations

import json

from services.evaluation_service import evaluate_exam
from services.report_service import (
    generate_csv_report,
    generate_json_report,
    generate_pdf_report,
)


def test_evaluation_and_partial_credit():
    questions = [
        {
            "type": "MCQ",
            "subject": "Python",
            "topic": "Basics",
            "difficulty": "Easy",
            "question": "Which keyword defines a function?",
            "options": ["def", "func", "fn", "lambda"],
            "answer": "def",
            "explanation": "def defines functions.",
        },
        {
            "type": "Matching",
            "subject": "DBMS",
            "topic": "Keys",
            "difficulty": "Medium",
            "question": "Match keys",
            "pairs": [["PK", "Unique row ID"], ["FK", "References PK"]],
            "answer": {"PK": "Unique row ID", "FK": "References PK"},
            "explanation": "PK identifies rows; FK links tables.",
        },
        {
            "type": "Short Answer",
            "subject": "OS",
            "topic": "Scheduling",
            "difficulty": "Medium",
            "question": "What is Round Robin scheduling?",
            "answer": "Each process gets a fixed time quantum in cyclic order.",
            "keywords": ["process", "fixed", "quantum", "cyclic"],
            "explanation": "Uses a time quantum.",
        },
    ]

    answers = {
        "0": "def",
        "1": {"PK": "Unique row ID", "FK": "Wrong"},
        "2": "Every process receives a fixed quantum.",
    }
    res = evaluate_exam(questions, answers)
    assert res["total_questions"] == 3
    assert res["attempted_count"] == 3
    assert res["correct_count"] == 2  # Q0 exact + Q2 >= 75% keywords (3/4 = 0.75)
    assert res["partial_count"] == 1  # Q1 0.5
    assert res["score"] == 2.5
    assert res["max_score"] == 3.0


def test_report_exports_with_special_characters():
    meta = {
        "student": "A <Student> & Co",
        "subject": "Python",
        "chapter": "Operators",
        "topic": "Comparisons <= & >=",
        "difficulty": "Easy",
        "date": "2026-12-20",
    }
    eval_res = {
        "total_questions": 1,
        "attempted_count": 1,
        "correct_count": 1,
        "partial_count": 0,
        "incorrect_count": 0,
        "unanswered_count": 0,
        "score": 1.0,
        "max_score": 1.0,
        "percentage": 100.0,
        "weak_areas": [],
        "suggestions": ["Great work <keep going> & practice!"],
        "rows": [
            {
                "Question": "What does x <= 5 mean?",
                "Type": "MCQ",
                "Subject": "Python",
                "Topic": "Operators",
                "Difficulty": "Easy",
                "Your answer": "<= 5",
                "Correct answer": "<= 5",
                "Score": "1/1",
                "Earned": 1.0,
                "Result": "Correct",
                "Explanation": "Less than or equal to 5.",
            }
        ],
    }

    pdf_bytes = generate_pdf_report(meta, eval_res, "0m 25s")
    assert pdf_bytes.startswith(b"%PDF")

    csv_bytes = generate_csv_report(eval_res["rows"])
    assert b"What does x <= 5 mean?" in csv_bytes

    json_str = generate_json_report(meta, eval_res, "0m 25s")
    parsed = json.loads(json_str)
    assert parsed["percentage"] == 100.0
