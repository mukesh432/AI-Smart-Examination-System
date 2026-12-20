"""Application-wide settings, constants, and API key resolution."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
QUESTIONS_DIR = DATA_DIR / "questions"
REPORTS_DIR = DATA_DIR / "reports"
DB_PATH = DATA_DIR / "exam_system.db"
ASSETS_DIR = BASE_DIR / "assets"
CSS_PATH = ASSETS_DIR / "css" / "style.css"

# Ensure required runtime directories exist
for _dir in (DATA_DIR, QUESTIONS_DIR, REPORTS_DIR, ASSETS_DIR / "css", ASSETS_DIR / "images"):
    _dir.mkdir(parents=True, exist_ok=True)

APP_TITLE = "AI-Based Smart Online Examination and Assessment System"
APP_SHORT_TITLE = "SmartExam AI"
APP_ICON = "🧠"

# Design system palette (Deep Navy Theme)
COLORS = {
    "bg_main": "#0B1220",
    "bg_secondary": "#111C2E",
    "bg_card": "#17243A",
    "primary": "#3B82F6",
    "secondary": "#22D3EE",
    "text_primary": "#F8FAFC",
    "text_secondary": "#CBD5E1",
    "border": "#334155",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "button_text": "#FFFFFF",
}

# Gemini API configuration
GEMINI_PLACEHOLDER_KEY = "PASTE_YOUR_GEMINI_API_KEY_HERE"
DEFAULT_GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_TIMEOUT_SECONDS = 45
GEMINI_MAX_RETRIES = 3

# Knowledge Assessment options
SUBJECTS = [
    "Python",
    "DBMS",
    "Java",
    "Operating System",
    "Computer Networks",
    "Data Structures & Algorithms",
    "Data Science",
    "Artificial Intelligence",
    "Software Engineering",
    "Other",
]

DIFFICULTIES = ["Easy", "Medium", "Hard"]

QUESTION_FORMATS = [
    "MCQ",
    "True / False",
    "Fill in the blank",
    "Matching",
    "Short Answer",
    "Conceptual",
]

# Coding & Debugging Lab options
CODING_LANGUAGES = ["Python", "Java", "C", "C++", "SQL"]

CODING_TOPICS = [
    "Arrays",
    "Strings",
    "Loops",
    "Functions",
    "Recursion",
    "OOP",
    "Searching",
    "Sorting",
    "Data Structures",
    "Algorithms",
    "SQL",
]

CODING_CHALLENGE_TYPES = [
    "Write a program",
    "Debug the code",
    "Predict the output",
    "Solve an algorithmic problem",
    "SQL query challenge",
]

PASS_PERCENTAGE = 40.0


def get_gemini_api_key() -> str | None:
    """Resolve Gemini API key from Streamlit secrets or environment variables.

    Returns None if unset or still set to the placeholder string.
    """
    key = None
    try:
        import streamlit as st

        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
            key = str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        key = None

    if not key:
        key = os.environ.get("GEMINI_API_KEY", "").strip()

    if not key or key == GEMINI_PLACEHOLDER_KEY:
        return None
    return key


def get_gemini_model_name() -> str:
    """Resolve configurable Gemini model name from secrets or environment."""
    try:
        import streamlit as st

        if hasattr(st, "secrets") and "GEMINI_MODEL" in st.secrets:
            val = str(st.secrets["GEMINI_MODEL"]).strip()
            if val:
                return val
    except Exception:
        pass
    return os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
