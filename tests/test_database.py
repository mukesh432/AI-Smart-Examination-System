"""Tests for SQLite database initialization, exam attempt persistence, and platform stats."""

from __future__ import annotations

import time

from database.db import init_db
from database.models import (
    create_exam_attempt,
    finalize_exam_attempt,
    get_active_attempt,
    get_platform_stats,
    list_completed_attempts,
    save_coding_submission,
    update_attempt_progress,
)


def test_db_init_and_seed(tmp_path):
    db_file = tmp_path / "test_exam.db"
    init_db(db_file)
    assert db_file.exists()
    stats = get_platform_stats(db_file)
    assert stats["total_questions"] >= 19
    assert stats["total_exams"] == 0


def test_exam_attempt_persistence_and_resume(tmp_path):
    db_file = tmp_path / "test_attempts.db"
    init_db(db_file)

    qs = [{"type": "MCQ", "question": "2+2?", "options": ["3", "4", "5", "6"], "answer": "4", "explanation": "2+2=4"}]
    now = time.time()
    att_id = create_exam_attempt(
        candidate_name="Alex",
        subject="Math",
        chapter="Arithmetic",
        topic="Addition",
        difficulty="Easy",
        duration_minutes=10,
        started_at=now,
        deadline_ts=now + 600,
        questions=qs,
        db_path=db_file,
    )

    active = get_active_attempt(db_path=db_file)
    assert active is not None
    assert active["id"] == att_id
    assert active["candidate_name"] == "Alex"

    update_attempt_progress(att_id, {"0": "4"}, [0], db_path=db_file)
    resumed = get_active_attempt(db_path=db_file)
    assert resumed["answers"] == {"0": "4"}
    assert resumed["review_flags"] == [0]

    finalize_exam_attempt(
        attempt_id=att_id,
        attempted_count=1,
        correct_count=1,
        score=1.0,
        max_score=1.0,
        percentage=100.0,
        duration_seconds=30,
        ended_at=now + 30,
        auto_submitted=False,
        answers={"0": "4"},
        results=[{"Result": "Correct"}],
        db_path=db_file,
    )
    assert get_active_attempt(db_path=db_file) is None
    history = list_completed_attempts(db_path=db_file)
    assert len(history) == 1
    assert history[0]["percentage"] == 100.0


def test_coding_submission_persistence(tmp_path):
    db_file = tmp_path / "test_coding_db.db"
    init_db(db_file)
    sub_id = save_coding_submission(
        candidate_name="Alex",
        problem_id=None,
        problem_title="Reverse String",
        language="Python",
        topic="Strings",
        difficulty="Easy",
        code="print(input()[::-1])",
        status="Passed",
        passed_cases=2,
        total_cases=2,
        execution_time_ms=42.5,
        stdout="cba",
        stderr="",
        test_results=[],
        db_path=db_file,
    )
    assert sub_id > 0
    stats = get_platform_stats(db_file)
    assert stats["total_coding"] == 1
