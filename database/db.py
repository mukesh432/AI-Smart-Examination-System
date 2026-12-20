"""SQLite connection management, schema initialization, and seed data loader."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from config.settings import DB_PATH, QUESTIONS_DIR
from utils.helpers import get_logger, normalize_text

logger = get_logger(__name__)
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with row_factory and foreign keys."""
    target = str(db_path or DB_PATH)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that commits on success and rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None) -> None:
    """Initialize all database tables from schema.sql and seed baseline questions."""
    target = Path(db_path) if db_path else DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_session(target) as conn:
        conn.executescript(schema_sql)
    seed_default_questions(target)
    logger.info("Database initialized at %s", target)


def seed_default_questions(db_path: Path | str | None = None) -> int:
    """Seed built-in starter questions from data/questions/seed_bank.json if table is empty."""
    seed_file = QUESTIONS_DIR / "seed_bank.json"
    if not seed_file.exists():
        return 0
    with db_session(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        if count > 0:
            return 0
        items = json.loads(seed_file.read_text(encoding="utf-8"))
        inserted = 0
        for item in items:
            norm_q = normalize_text(item["question"])
            try:
                conn.execute(
                    """
                    INSERT INTO questions (
                        subject, chapter, topic, difficulty, q_type, question_text,
                        normalized_text, options_json, pairs_json, answer_json,
                        keywords_json, explanation, source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["subject"],
                        item.get("chapter", "General"),
                        item["topic"],
                        item.get("difficulty", "Medium"),
                        item["type"],
                        item["question"],
                        norm_q,
                        json.dumps(item.get("options", []), ensure_ascii=False),
                        json.dumps(item.get("pairs", []), ensure_ascii=False),
                        json.dumps(item["answer"], ensure_ascii=False),
                        json.dumps(item.get("keywords", []), ensure_ascii=False),
                        item["explanation"],
                        "seed",
                    ),
                )
                inserted += 1
            except sqlite3.IntegrityError:
                continue
        return inserted
