"""Knowledge Assessment workspace dashboard."""

from __future__ import annotations

import time
import pandas as pd
import plotly.express as px
import streamlit as st

from database.models import (
    create_exam_attempt,
    get_active_attempt,
    list_completed_attempts,
    list_scheduled_exams,
)
from modules.knowledge_assessment.exam_engine import render_exam_engine
from modules.knowledge_assessment.results import render_exam_results
from modules.knowledge_assessment.test_builder import render_test_builder
from services.gemini_service import GeminiServiceError
from services.question_service import generate_exam_questions


def render_knowledge_assessment_workspace(candidate_name: str = "Student") -> None:
    """Entry point for the Knowledge Assessment workspace."""
    if not st.session_state.get("active_attempt_id"):
        active = get_active_attempt()
        if active:
            st.session_state.active_attempt_id = active["id"]

    if st.session_state.get("active_attempt_id"):
        render_exam_engine(st.session_state.active_attempt_id, candidate_name)
        return

    if st.session_state.get("last_completed_attempt_id"):
        render_exam_results(st.session_state.last_completed_attempt_id, candidate_name)
        return

    tab_new, tab_scheduled, tab_history = st.tabs(
        ["📝 New Assessment", "📅 Scheduled Exams", "📈 Performance History"]
    )

    with tab_new:
        render_test_builder(candidate_name)

    with tab_scheduled:
        st.subheader("Scheduled Examinations")
        exams = list_scheduled_exams(active_only=True)
        if not exams:
            st.info("No scheduled examinations are currently active.")
        else:
            for ex in exams:
                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        st.markdown(f"**{ex['title']}**")
                        st.caption(
                            f"{ex['subject']} • {ex['topic']} • {ex['difficulty']} • "
                            f"{ex['question_count']} Qs • {ex['duration_minutes']} mins"
                        )
                    with c2:
                        code_input = ""
                        if ex["access_code"]:
                            code_input = st.text_input(
                                "Access Code",
                                type="password",
                                key=f"sched_code_{ex['id']}",
                            )
                        if st.button("Start", key=f"sched_start_{ex['id']}", type="primary", use_container_width=True):
                            if ex["access_code"] and code_input.strip() != ex["access_code"]:
                                st.error("Invalid access code.")
                            else:
                                try:
                                    qs, _ = generate_exam_questions(
                                        subject=ex["subject"],
                                        chapter=ex["chapter"],
                                        topic=ex["topic"],
                                        difficulty=ex["difficulty"],
                                        count=ex["question_count"],
                                        formats=ex["formats"],
                                        use_bank_fallback=True,
                                    )
                                    now = time.time()
                                    att_id = create_exam_attempt(
                                        candidate_name=candidate_name,
                                        subject=ex["subject"],
                                        chapter=ex["chapter"],
                                        topic=ex["topic"],
                                        difficulty=ex["difficulty"],
                                        duration_minutes=ex["duration_minutes"],
                                        started_at=now,
                                        deadline_ts=now + ex["duration_minutes"] * 60,
                                        questions=qs,
                                        scheduled_exam_id=ex["id"],
                                    )
                                    st.session_state.active_attempt_id = att_id
                                    st.session_state.exam_current_idx = 0
                                    st.session_state.exam_answers = {}
                                    st.session_state.exam_review_flags = []
                                    st.rerun()
                                except GeminiServiceError as exc:
                                    st.error(str(exc))

    with tab_history:
        st.subheader("Assessment History")
        attempts = list_completed_attempts()
        if not attempts:
            st.info("No completed assessments recorded yet.")
        else:
            df = pd.DataFrame(attempts)
            avg_pct = round(df["percentage"].mean(), 1)
            best_pct = round(df["percentage"].max(), 1)
            k1, k2, k3 = st.columns(3)
            k1.metric("Completed Exams", len(df))
            k2.metric("Average Accuracy", f"{avg_pct}%")
            k3.metric("Best Score", f"{best_pct}%")

            fig = px.line(
                df.sort_values("id"),
                x="created_at",
                y="percentage",
                markers=True,
                title="Score Trend Over Time (%)",
                template="plotly_dark",
                color_discrete_sequence=["#22D3EE"],
            )
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(
                df[["id", "candidate_name", "subject", "topic", "difficulty", "score", "max_score", "percentage", "created_at"]],
                use_container_width=True,
                hide_index=True,
            )

            selected_id = st.selectbox(
                "Inspect Past Report",
                options=df["id"].tolist(),
                format_func=lambda x: f"Attempt #{x}",
            )
            if st.button("Open Selected Report", type="primary"):
                st.session_state.last_completed_attempt_id = selected_id
                st.rerun()
