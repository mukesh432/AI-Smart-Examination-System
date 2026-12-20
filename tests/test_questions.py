"""Tests for Gemini configuration, question validation, duplicate detection, and shuffling."""

from __future__ import annotations

import pytest

from config.settings import GEMINI_PLACEHOLDER_KEY, get_gemini_api_key
from services.duplicate_service import is_duplicate_question
from services.gemini_service import GeminiServiceError, is_gemini_configured
from services.question_service import generate_exam_questions, prepare_question_for_exam
from utils.helpers import normalize_text
from utils.validators import validate_question_dict


def test_gemini_missing_key_handling(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", GEMINI_PLACEHOLDER_KEY)
    # Only verify env fallback when secrets.toml doesn't override
    if get_gemini_api_key() is None:
        assert not is_gemini_configured()
        with pytest.raises(GeminiServiceError):
            generate_exam_questions("Python", "Basics", "Variables", "Easy", 3, ["MCQ"], use_bank_fallback=False)


def test_question_validation_and_shuffling():
    valid_mcq = {
        "type": "MCQ",
        "question": "Which data structure follows LIFO order?",
        "options": ["Queue", "Stack", "Heap", "Graph"],
        "answer": "Stack",
        "explanation": "A stack uses Last-In, First-Out ordering.",
        "difficulty": "Easy",
    }
    ok, err = validate_question_dict(valid_mcq)
    assert ok, err

    prepared = prepare_question_for_exam(valid_mcq)
    assert set(prepared["options"]) == {"Queue", "Stack", "Heap", "Graph"}
    assert prepared["answer"] == "Stack"

    bad_mcq = {
        "type": "MCQ",
        "question": "Invalid MCQ?",
        "options": ["A", "B"],
        "answer": "A",
        "explanation": "Only 2 options.",
    }
    ok_bad, _ = validate_question_dict(bad_mcq)
    assert not ok_bad


def test_duplicate_detection():
    known = {normalize_text("What is a primary key in DBMS?")}
    assert is_duplicate_question("What is a primary key in DBMS?!", known)
    assert is_duplicate_question("What is primary key in DBMS?", known, similarity_threshold=0.8)
    assert not is_duplicate_question("Explain TCP three-way handshake.", known)
