"""Shared helper functions and logging setup."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from config.settings import DATA_DIR


def get_logger(name: str = "smart_exam") -> logging.Logger:
    """Return a configured application logger writing to data/app.log."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        log_file = DATA_DIR / "app.log"
        fh = logging.FileHandler(log_file, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        fh.setFormatter(formatter)
        logger.addHandler(fh)
    return logger


def normalize_text(text: str) -> str:
    """Normalize text for duplicate detection and fill-in-the-blank comparison."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", str(text).lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def clean_json_text(raw: str) -> str:
    """Strip markdown code fences from an LLM JSON response."""
    text = (raw or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def safe_json_loads(raw: str) -> Any:
    """Parse JSON safely after stripping markdown code fences."""
    return json.loads(clean_json_text(raw))


def format_duration(seconds: int | float) -> str:
    """Format elapsed seconds as Xm Ys."""
    secs = max(0, int(seconds))
    mins, rem = divmod(secs, 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours}h {mins}m {rem}s"
    return f"{mins}m {rem}s"
