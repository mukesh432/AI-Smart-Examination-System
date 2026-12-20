"""Question Bank, Exam Scheduling & Platform Analytics Portal."""

from __future__ import annotations

import streamlit as st

from database.models import get_platform_stats
from modules.admin.analytics import render_admin_analytics
from modules.admin.manage_questions import render_manage_questions


def render_admin_dashboard() -> None:
    """Render Question Bank, Exam Scheduling, and Analytics dashboard."""
    stats = get_platform_stats()
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Completed Exams", stats["total_exams"])
    k2.metric("Coding Submissions", stats["total_coding"])
    k3.metric("Platform Avg Score", f"{stats['avg_score']}%")
    k4.metric("Question Bank", stats["total_questions"])
    k5.metric("Coding Challenges", stats["total_problems"])

    tab_analytics, tab_questions = st.tabs(
        ["📊 Analytics & Challenges", "📚 Questions & Scheduling"]
    )
    with tab_analytics:
        render_admin_analytics()
    with tab_questions:
        render_manage_questions()
