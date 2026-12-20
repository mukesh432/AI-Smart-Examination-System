"""Exam results analytics, Plotly charts, and PDF/CSV/JSON exports."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from database.models import get_attempt_by_id
from services.evaluation_service import evaluate_exam
from services.report_service import (
    generate_csv_report,
    generate_json_report,
    generate_pdf_report,
)
from utils.helpers import format_duration


def render_exam_results(attempt_id: int, candidate_name: str = "Student") -> None:
    """Render comprehensive results dashboard for a completed exam attempt."""
    attempt = get_attempt_by_id(attempt_id)
    if not attempt:
        st.error("Exam result record not found.")
        return

    eval_res = evaluate_exam(attempt["questions"], attempt["answers"])
    duration_used = format_duration(attempt["duration_seconds"])
    meta = {
        "student": attempt.get("candidate_name", candidate_name),
        "subject": attempt["subject"],
        "chapter": attempt["chapter"],
        "topic": attempt["topic"],
        "difficulty": attempt["difficulty"],
        "date": attempt["created_at"],
    }

    if attempt["auto_submitted"]:
        st.warning("Time expired — your examination was automatically submitted.")
    else:
        st.success("Examination submitted and saved to your performance history.")

    st.subheader(f"Assessment Report — {attempt['subject']} ({attempt['topic']})")

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Score", f"{eval_res['score']}/{eval_res['max_score']}")
    m2.metric("Accuracy", f"{eval_res['percentage']}%")
    m3.metric("Correct", eval_res["correct_count"])
    m4.metric("Incorrect / Partial", f"{eval_res['incorrect_count']} / {eval_res['partial_count']}")
    m5.metric("Time Taken", duration_used)

    st.caption(
        f"Total Questions: {eval_res['total_questions']} • Attempted: {eval_res['attempted_count']} • "
        f"Unanswered: {eval_res['unanswered_count']}"
    )

    c1, c2 = st.columns(2)
    with c1:
        summary_df = pd.DataFrame(
            [
                {"Status": "Correct", "Count": eval_res["correct_count"]},
                {"Status": "Partial", "Count": eval_res["partial_count"]},
                {"Status": "Incorrect", "Count": eval_res["incorrect_count"]},
                {"Status": "Unanswered", "Count": eval_res["unanswered_count"]},
            ]
        )
        fig_pie = px.pie(
            summary_df,
            names="Status",
            values="Count",
            hole=0.58,
            title="Response Distribution",
            color="Status",
            template="plotly_dark",
            color_discrete_map={
                "Correct": "#22C55E",
                "Partial": "#F59E0B",
                "Incorrect": "#EF4444",
                "Unanswered": "#64748B",
            },
        )
        fig_pie.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
        st.plotly_chart(fig_pie, use_container_width=True)

    with c2:
        topic_df = pd.DataFrame(eval_res["topic_breakdown"])
        if not topic_df.empty:
            fig_bar = px.bar(
                topic_df,
                x="Topic",
                y="Accuracy (%)",
                color="Accuracy (%)",
                range_y=[0, 100],
                title="Topic-wise Accuracy (%)",
                template="plotly_dark",
                color_continuous_scale=["#EF4444", "#F59E0B", "#22C55E"],
            )
            fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
            st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("### Performance Insights & Weak Areas")
    for tip in eval_res["suggestions"]:
        st.info(tip)

    st.markdown("### Export Report")
    d1, d2, d3 = st.columns(3)
    with d1:
        pdf_bytes = generate_pdf_report(meta, eval_res, duration_used)
        st.download_button(
            "📄 Download PDF",
            data=pdf_bytes,
            file_name=f"Exam_Report_{attempt['id']}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
    with d2:
        csv_bytes = generate_csv_report(eval_res["rows"])
        st.download_button(
            "📊 Download CSV",
            data=csv_bytes,
            file_name=f"Exam_Report_{attempt['id']}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with d3:
        json_str = generate_json_report(meta, eval_res, duration_used)
        st.download_button(
            "🧾 Download JSON",
            data=json_str,
            file_name=f"Exam_Report_{attempt['id']}.json",
            mime="application/json",
            use_container_width=True,
        )

    st.markdown("### Detailed Question Review")
    for i, r in enumerate(eval_res["rows"], 1):
        with st.expander(f"Q{i} · {r['Result']} ({r['Score']}) · {r['Type']}"):
            st.markdown(f"**Question:** {r['Question']}")
            st.markdown(f"**Your Answer:** {r['Your answer']}")
            st.markdown(f"**Correct Answer:** {r['Correct answer']}")
            st.markdown(f"**Explanation:** {r['Explanation']}")

    if st.button("Back to Assessment Dashboard", type="secondary"):
        st.session_state.pop("last_completed_attempt_id", None)
        st.rerun()
