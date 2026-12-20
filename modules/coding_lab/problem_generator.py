"""AI Coding Challenge Generator UI."""

from __future__ import annotations

import streamlit as st

from config.settings import CODING_CHALLENGE_TYPES, CODING_LANGUAGES, CODING_TOPICS, DIFFICULTIES
from database.models import list_coding_problems
from services.coding_service import create_ai_coding_problem
from services.gemini_service import GeminiServiceError, is_gemini_configured


def render_problem_generator() -> None:
    """Render AI coding problem generator and problem bank selector."""
    gemini_ready = is_gemini_configured()
    if not gemini_ready:
        st.warning(
            "Gemini API key is not configured. Configure `GEMINI_API_KEY` in `.streamlit/secrets.toml` "
            "or environment variables to generate new coding challenges."
        )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        language = st.selectbox("Language", CODING_LANGUAGES, key="cl_lang")
    with c2:
        topic = st.selectbox("Topic", CODING_TOPICS, key="cl_topic")
    with c3:
        challenge_type = st.selectbox("Challenge Type", CODING_CHALLENGE_TYPES, key="cl_type")
    with c4:
        difficulty = st.selectbox("Difficulty", DIFFICULTIES, index=1, key="cl_diff")

    if st.button("Generate Coding Challenge", type="primary", use_container_width=True, key="cl_gen_btn"):
        existing_titles = [p["title"] for p in list_coding_problems(limit=25)]
        with st.spinner("Generating coding challenge with Gemini..."):
            try:
                problem = create_ai_coding_problem(
                    language=language,
                    topic=topic,
                    challenge_type=challenge_type,
                    difficulty=difficulty,
                    exclude_titles=existing_titles,
                )
            except GeminiServiceError as exc:
                st.error(str(exc))
                return

        st.session_state.active_coding_problem = problem
        st.session_state.coding_editor_code = problem["starter_code"]
        st.session_state.coding_last_result = None
        st.session_state.coding_submitted = False
        st.rerun()
