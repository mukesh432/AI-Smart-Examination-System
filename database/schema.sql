-- SQLite Schema for AI-Based Smart Online Examination and Assessment System
-- Authentication-free direct access schema

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    chapter TEXT NOT NULL DEFAULT 'General',
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
    q_type TEXT NOT NULL,
    question_text TEXT NOT NULL,
    normalized_text TEXT NOT NULL UNIQUE,
    options_json TEXT NOT NULL DEFAULT '[]',
    pairs_json TEXT NOT NULL DEFAULT '[]',
    answer_json TEXT NOT NULL,
    keywords_json TEXT NOT NULL DEFAULT '[]',
    explanation TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'seed',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_questions_subject_topic ON questions(subject, topic);
CREATE INDEX IF NOT EXISTS idx_questions_norm ON questions(normalized_text);

CREATE TABLE IF NOT EXISTS scheduled_exams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subject TEXT NOT NULL,
    chapter TEXT NOT NULL DEFAULT 'General',
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
    question_count INTEGER NOT NULL,
    duration_minutes INTEGER NOT NULL,
    formats_json TEXT NOT NULL,
    access_code TEXT,
    start_time TEXT,
    end_time TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS exam_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT NOT NULL DEFAULT 'Student',
    scheduled_exam_id INTEGER REFERENCES scheduled_exams(id) ON DELETE SET NULL,
    subject TEXT NOT NULL,
    chapter TEXT NOT NULL DEFAULT 'General',
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    total_questions INTEGER NOT NULL,
    attempted_count INTEGER NOT NULL DEFAULT 0,
    correct_count INTEGER NOT NULL DEFAULT 0,
    score REAL NOT NULL DEFAULT 0,
    max_score REAL NOT NULL DEFAULT 0,
    percentage REAL NOT NULL DEFAULT 0,
    duration_minutes INTEGER NOT NULL DEFAULT 10,
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    started_at REAL NOT NULL,
    deadline_ts REAL NOT NULL,
    ended_at REAL,
    auto_submitted INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL CHECK(status IN ('in_progress', 'completed')) DEFAULT 'in_progress',
    questions_json TEXT NOT NULL,
    answers_json TEXT NOT NULL DEFAULT '{}',
    review_flags_json TEXT NOT NULL DEFAULT '[]',
    results_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_attempts_status ON exam_attempts(status);

CREATE TABLE IF NOT EXISTS coding_problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    language TEXT NOT NULL,
    topic TEXT NOT NULL,
    challenge_type TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
    statement TEXT NOT NULL,
    input_format TEXT NOT NULL,
    output_format TEXT NOT NULL,
    constraints_text TEXT NOT NULL,
    sample_input TEXT NOT NULL DEFAULT '',
    sample_output TEXT NOT NULL DEFAULT '',
    starter_code TEXT NOT NULL,
    hidden_test_cases_json TEXT NOT NULL,
    reference_solution TEXT NOT NULL,
    hints_json TEXT NOT NULL DEFAULT '[]',
    explanation TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'gemini',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS coding_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT NOT NULL DEFAULT 'Student',
    problem_id INTEGER REFERENCES coding_problems(id) ON DELETE SET NULL,
    problem_title TEXT NOT NULL,
    language TEXT NOT NULL,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    code TEXT NOT NULL,
    status TEXT NOT NULL,
    passed_cases INTEGER NOT NULL DEFAULT 0,
    total_cases INTEGER NOT NULL DEFAULT 0,
    execution_time_ms REAL NOT NULL DEFAULT 0,
    stdout TEXT NOT NULL DEFAULT '',
    stderr TEXT NOT NULL DEFAULT '',
    test_results_json TEXT NOT NULL DEFAULT '[]',
    submitted_at TEXT NOT NULL DEFAULT (datetime('now'))
);
