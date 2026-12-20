"""Data access layer using parameterized SQLite queries (no authentication required)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from database.db import db_session
from utils.helpers import normalize_text


# ---------------------------------------------------------------------------
# Question Bank Operations
# ---------------------------------------------------------------------------

def get_all_normalized_questions(db_path: Path | str | None = None) -> set[str]:
    with db_session(db_path) as conn:
        rows = conn.execute("SELECT normalized_text FROM questions").fetchall()
        return {r["normalized_text"] for r in rows}


def save_question(
    q: dict[str, Any],
    source: str = "gemini",
    db_path: Path | str | None = None,
) -> int | None:
    norm_q = normalize_text(q["question"])
    with db_session(db_path) as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO questions (
                    subject, chapter, topic, difficulty, q_type, question_text,
                    normalized_text, options_json, pairs_json, answer_json,
                    keywords_json, explanation, source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    q.get("subject", "General"),
                    q.get("chapter", "General"),
                    q.get("topic", "General"),
                    q.get("difficulty", "Medium"),
                    q["type"],
                    q["question"],
                    norm_q,
                    json.dumps(q.get("options", []), ensure_ascii=False),
                    json.dumps(q.get("pairs", []), ensure_ascii=False),
                    json.dumps(q["answer"], ensure_ascii=False),
                    json.dumps(q.get("keywords", []), ensure_ascii=False),
                    q.get("explanation", ""),
                    source,
                ),
            )
            return int(cur.lastrowid)
        except sqlite3.IntegrityError:
            return None


def query_questions(
    subject: str | None = None,
    topic: str | None = None,
    difficulty: str | None = None,
    formats: list[str] | None = None,
    limit: int = 50,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    sql = "SELECT * FROM questions WHERE 1=1"
    params: list[Any] = []
    if subject and subject != "All":
        sql += " AND LOWER(subject) = LOWER(?)"
        params.append(subject)
    if topic and topic.strip() and topic.lower() not in ("all", "general", "basics"):
        sql += " AND LOWER(topic) LIKE LOWER(?)"
        params.append(f"%{topic.strip()}%")
    if difficulty and difficulty != "All":
        sql += " AND difficulty = ?"
        params.append(difficulty)
    if formats:
        placeholders = ",".join("?" for _ in formats)
        sql += f" AND q_type IN ({placeholders})"
        params.extend(formats)
    sql += " ORDER BY RANDOM() LIMIT ?"
    params.append(limit)

    with db_session(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        result: list[dict[str, Any]] = []
        for r in rows:
            result.append(
                {
                    "id": r["id"],
                    "subject": r["subject"],
                    "chapter": r["chapter"],
                    "topic": r["topic"],
                    "difficulty": r["difficulty"],
                    "type": r["q_type"],
                    "question": r["question_text"],
                    "options": json.loads(r["options_json"]),
                    "pairs": json.loads(r["pairs_json"]),
                    "answer": json.loads(r["answer_json"]),
                    "keywords": json.loads(r["keywords_json"]),
                    "explanation": r["explanation"],
                    "source": r["source"],
                }
            )
        return result


def list_questions_admin(limit: int = 200, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM questions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def delete_question(question_id: int, db_path: Path | str | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))


# ---------------------------------------------------------------------------
# Scheduled Exams Operations
# ---------------------------------------------------------------------------

def create_scheduled_exam(
    title: str,
    subject: str,
    chapter: str,
    topic: str,
    difficulty: str,
    question_count: int,
    duration_minutes: int,
    formats: list[str],
    access_code: str = "",
    db_path: Path | str | None = None,
) -> int:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO scheduled_exams (
                title, subject, chapter, topic, difficulty, question_count,
                duration_minutes, formats_json, access_code
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title.strip(),
                subject,
                chapter.strip() or "General",
                topic.strip() or "General",
                difficulty,
                question_count,
                duration_minutes,
                json.dumps(formats),
                access_code.strip(),
            ),
        )
        return int(cur.lastrowid)


def list_scheduled_exams(active_only: bool = False, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM scheduled_exams"
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id DESC"
    with db_session(db_path) as conn:
        rows = conn.execute(sql).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["formats"] = json.loads(d["formats_json"])
            items.append(d)
        return items


def toggle_scheduled_exam(exam_id: int, is_active: bool, db_path: Path | str | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE scheduled_exams SET is_active = ? WHERE id = ?",
            (1 if is_active else 0, exam_id),
        )


# ---------------------------------------------------------------------------
# Exam Attempts Operations
# ---------------------------------------------------------------------------

def create_exam_attempt(
    candidate_name: str,
    subject: str,
    chapter: str,
    topic: str,
    difficulty: str,
    duration_minutes: int,
    started_at: float,
    deadline_ts: float,
    questions: list[dict[str, Any]],
    scheduled_exam_id: int | None = None,
    db_path: Path | str | None = None,
) -> int:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO exam_attempts (
                candidate_name, scheduled_exam_id, subject, chapter, topic, difficulty,
                total_questions, duration_minutes, started_at, deadline_ts,
                status, questions_json, answers_json, review_flags_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'in_progress', ?, '{}', '[]')
            """,
            (
                candidate_name.strip() or "Student",
                scheduled_exam_id,
                subject,
                chapter,
                topic,
                difficulty,
                len(questions),
                duration_minutes,
                started_at,
                deadline_ts,
                json.dumps(questions, ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid)


def get_active_attempt(db_path: Path | str | None = None) -> dict[str, Any] | None:
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM exam_attempts
            WHERE status = 'in_progress'
            ORDER BY id DESC LIMIT 1
            """
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["questions"] = json.loads(d["questions_json"])
        d["answers"] = json.loads(d["answers_json"])
        d["review_flags"] = json.loads(d["review_flags_json"])
        return d


def update_attempt_progress(
    attempt_id: int,
    answers: dict[str, Any],
    review_flags: list[int],
    db_path: Path | str | None = None,
) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE exam_attempts
            SET answers_json = ?, review_flags_json = ?
            WHERE id = ? AND status = 'in_progress'
            """,
            (json.dumps(answers, ensure_ascii=False), json.dumps(review_flags), attempt_id),
        )


def finalize_exam_attempt(
    attempt_id: int,
    attempted_count: int,
    correct_count: int,
    score: float,
    max_score: float,
    percentage: float,
    duration_seconds: int,
    ended_at: float,
    auto_submitted: bool,
    answers: dict[str, Any],
    results: list[dict[str, Any]],
    db_path: Path | str | None = None,
) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE exam_attempts
            SET attempted_count = ?, correct_count = ?, score = ?, max_score = ?,
                percentage = ?, duration_seconds = ?, ended_at = ?,
                auto_submitted = ?, status = 'completed',
                answers_json = ?, results_json = ?
            WHERE id = ?
            """,
            (
                attempted_count,
                correct_count,
                score,
                max_score,
                percentage,
                duration_seconds,
                ended_at,
                1 if auto_submitted else 0,
                json.dumps(answers, ensure_ascii=False),
                json.dumps(results, ensure_ascii=False),
                attempt_id,
            ),
        )


def get_attempt_by_id(attempt_id: int, db_path: Path | str | None = None) -> dict[str, Any] | None:
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM exam_attempts WHERE id = ?", (attempt_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["questions"] = json.loads(d["questions_json"])
        d["answers"] = json.loads(d["answers_json"])
        d["review_flags"] = json.loads(d["review_flags_json"])
        d["results"] = json.loads(d["results_json"])
        return d


def list_completed_attempts(limit: int = 200, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, candidate_name, subject, chapter, topic, difficulty, total_questions,
                   attempted_count, correct_count, score, max_score, percentage,
                   duration_seconds, auto_submitted, status, created_at
            FROM exam_attempts
            WHERE status = 'completed'
            ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Coding Problems & Submissions Operations
# ---------------------------------------------------------------------------

def save_coding_problem(
    problem: dict[str, Any],
    source: str = "gemini",
    db_path: Path | str | None = None,
) -> int:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO coding_problems (
                title, language, topic, challenge_type, difficulty, statement,
                input_format, output_format, constraints_text, sample_input,
                sample_output, starter_code, hidden_test_cases_json,
                reference_solution, hints_json, explanation, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                problem["title"],
                problem["language"],
                problem["topic"],
                problem["challenge_type"],
                problem["difficulty"],
                problem["statement"],
                problem["input_format"],
                problem["output_format"],
                problem["constraints"],
                problem["sample_input"],
                problem["sample_output"],
                problem["starter_code"],
                json.dumps(problem["hidden_test_cases"], ensure_ascii=False),
                problem["reference_solution"],
                json.dumps(problem.get("hints", []), ensure_ascii=False),
                problem["explanation"],
                source,
            ),
        )
        return int(cur.lastrowid)


def list_coding_problems(limit: int = 100, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM coding_problems ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["constraints"] = d.pop("constraints_text")
            d["hidden_test_cases"] = json.loads(d["hidden_test_cases_json"])
            d["hints"] = json.loads(d["hints_json"])
            items.append(d)
        return items


def get_coding_problem_by_id(problem_id: int, db_path: Path | str | None = None) -> dict[str, Any] | None:
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM coding_problems WHERE id = ?", (problem_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["constraints"] = d.pop("constraints_text")
        d["hidden_test_cases"] = json.loads(d["hidden_test_cases_json"])
        d["hints"] = json.loads(d["hints_json"])
        return d


def save_coding_submission(
    candidate_name: str,
    problem_id: int | None,
    problem_title: str,
    language: str,
    topic: str,
    difficulty: str,
    code: str,
    status: str,
    passed_cases: int,
    total_cases: int,
    execution_time_ms: float,
    stdout: str,
    stderr: str,
    test_results: list[dict[str, Any]],
    db_path: Path | str | None = None,
) -> int:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO coding_submissions (
                candidate_name, problem_id, problem_title, language, topic, difficulty,
                code, status, passed_cases, total_cases, execution_time_ms,
                stdout, stderr, test_results_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_name.strip() or "Student",
                problem_id,
                problem_title,
                language,
                topic,
                difficulty,
                code,
                status,
                passed_cases,
                total_cases,
                execution_time_ms,
                stdout,
                stderr,
                json.dumps(test_results, ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid)


def list_coding_submissions(limit: int = 200, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, candidate_name, problem_id, problem_title, language, topic, difficulty,
                   code, status, passed_cases, total_cases, execution_time_ms,
                   stdout, stderr, test_results_json, submitted_at
            FROM coding_submissions
            ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            try:
                d["details"] = json.loads(d["test_results_json"]) if d["test_results_json"] else {}
            except Exception:
                d["details"] = {}
            items.append(d)
        return items


def get_coding_submission_by_id(sub_id: int, db_path: Path | str | None = None) -> dict[str, Any] | None:
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM coding_submissions WHERE id = ?", (sub_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["details"] = json.loads(d["test_results_json"]) if d["test_results_json"] else {}
        except Exception:
            d["details"] = {}
        return d


def get_platform_stats(db_path: Path | str | None = None) -> dict[str, Any]:
    with db_session(db_path) as conn:
        total_exams = conn.execute("SELECT COUNT(*) FROM exam_attempts WHERE status = 'completed'").fetchone()[0]
        total_coding = conn.execute("SELECT COUNT(*) FROM coding_submissions").fetchone()[0]
        avg_score = conn.execute("SELECT COALESCE(AVG(percentage), 0) FROM exam_attempts WHERE status = 'completed'").fetchone()[0]
        total_questions = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        total_problems = conn.execute("SELECT COUNT(*) FROM coding_problems").fetchone()[0]
        return {
            "total_exams": int(total_exams),
            "total_coding": int(total_coding),
            "avg_score": round(float(avg_score), 1),
            "total_questions": int(total_questions),
            "total_problems": int(total_problems),
        }
