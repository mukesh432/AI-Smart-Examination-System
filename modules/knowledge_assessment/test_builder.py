"""Knowledge Assessment Test Builder UI."""

from __future__ import annotations

import time
from datetime import datetime
import streamlit as st

from config.settings import DIFFICULTIES, QUESTION_FORMATS, SUBJECTS
from database.models import create_exam_attempt
from services.gemini_service import GeminiServiceError, is_gemini_configured
from services.question_service import generate_exam_questions


def render_test_builder(candidate_name: str = "Student") -> None:
    """Render test configuration form and start an exam attempt."""
    st.subheader("Configure New Knowledge Assessment")

    gemini_ready = is_gemini_configured()
    if not gemini_ready:
        st.warning(
            "Gemini API key is not configured. Add `GEMINI_API_KEY` in `.streamlit/secrets.toml` "
            "or environment variables for dynamic AI question generation. You can still use the "
            "**Stored Question Bank** fallback below."
        )

    col1, col2 = st.columns(2)
    with col1:
        subject = st.selectbox("Subject", SUBJECTS, key="kb_subject")
        if subject == "Other":
            subject = st.text_input("Custom Subject Name", "Artificial Intelligence", key="kb_custom_subj")
        chapter = st.text_input("Chapter / Unit", "Fundamentals", key="kb_chapter")
        topic = st.text_input("Topic", "Basics", key="kb_topic")
    with col2:
        difficulty = st.select_slider("Difficulty", DIFFICULTIES, value="Medium", key="kb_difficulty")
        count = st.slider("Number of Questions", 3, 25, 6, key="kb_count")
        duration = st.slider("Duration (minutes)", 1, 90, 10, key="kb_duration")

    formats = st.multiselect(
        "Question Formats",
        QUESTION_FORMATS,
        default=["MCQ", "True / False", "Fill in the blank", "Matching"],
        key="kb_formats",
    )

    use_bank = st.checkbox(
        "Use stored SQLite Question Bank (recommended if Gemini API key is not configured)",
        value=not gemini_ready,
        key="kb_use_bank",
    )

    if st.button("Start Examination", type="primary", use_container_width=True, key="kb_start_btn"):
        if not formats:
            st.error("Please select at least one question format.")
            return
        if not subject.strip() or not topic.strip():
            st.error("Subject and Topic cannot be empty.")
            return

        with st.spinner("Preparing validated, deduplicated questions..."):
            try:
                questions, warnings = generate_exam_questions(
                    subject=subject.strip(),
                    chapter=chapter.strip() or "General",
                    topic=topic.strip(),
                    difficulty=difficulty,
                    count=count,
                    formats=formats,
                    use_bank_fallback=use_bank,
                )
            except GeminiServiceError as exc:
                st.error(str(exc))
                return

        for w in warnings:
            st.info(w)

        now = time.time()
        deadline = now + duration * 60
        attempt_id = create_exam_attempt(
            candidate_name=candidate_name,
            subject=subject.strip(),
            chapter=chapter.strip() or "General",
            topic=topic.strip(),
            difficulty=difficulty,
            duration_minutes=duration,
            started_at=now,
            deadline_ts=deadline,
            questions=questions,
        )

        st.session_state.active_attempt_id = attempt_id
        st.session_state.exam_current_idx = 0
        st.session_state.exam_answers = {}
        st.session_state.exam_review_flags = []
        st.session_state.confirm_submit = False
        st.session_state.last_completed_attempt_id = None
        st.session_state.exam_meta_date = datetime.now().strftime("%d %b %Y, %I:%M %p")
        st.rerun()
