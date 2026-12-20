"""Coding & Predict-the-Output submission history and detail viewer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from database.models import get_coding_submission_by_id, list_coding_submissions


def _select_submission(sub_id: int) -> None:
    st.session_state.selected_coding_sub_id = sub_id


def _clear_submission() -> None:
    st.session_state.pop("selected_coding_sub_id", None)


def _render_submission_detail(sub: dict) -> None:
    """Display complete evaluation details for a selected submission."""
    st.button("⬅️ Back to Submissions", on_click=_clear_submission, type="secondary")

    details = sub.get("details") if isinstance(sub.get("details"), dict) else {}
    mode = details.get("mode", "code")
    score = details.get("score")
    max_score = details.get("max_score", 100)

    st.markdown(
        f'<div class="question-card">'
        f'<span class="badge badge-cyan">{sub["language"]} · {sub["difficulty"]}</span> '
        f'<span class="badge badge-blue">{sub["status"]}</span>'
        f'<h3 style="margin-top:10px;">{sub["problem_title"]}</h3>'
        f'<p>Submitted by <strong>{sub["candidate_name"]}</strong> on {sub["submitted_at"]}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Status", sub["status"])
    m2.metric("Marks", f"{score}/{max_score}" if score is not None else f"{sub['passed_cases']}/{sub['total_cases']} cases")
    m3.metric("Passed Cases", f"{sub['passed_cases']}/{sub['total_cases']}")
    m4.metric("Analysis Time", f"{sub['execution_time_ms']} ms")

    if mode == "predict_output":
        c1, c2 = st.columns(2)
        with c1:
            st.caption("Your Submitted Output")
            st.code(sub.get("code") or "(empty)", language="text")
        with c2:
            st.caption("Expected Output")
            st.code(details.get("expected_output") or sub.get("stdout") or "(empty)", language="text")
        if details.get("explanation"):
            st.markdown("#### Explanation")
            st.write(details["explanation"])
        if details.get("step_by_step_reasoning"):
            st.markdown("#### Step-by-Step Reasoning")
            for step in details["step_by_step_reasoning"]:
                st.write(f"• {step}")
    else:
        st.markdown("#### Submitted Code")
        st.code(sub.get("code") or "", language=sub["language"].lower())

        if details.get("predicted_output") or sub.get("stdout"):
            st.markdown(f"#### {details.get('output_label', 'AI-Predicted Output — Not Executed')}")
            st.code(details.get("predicted_output") or sub.get("stdout"), language="text")

        if details.get("time_complexity") or details.get("space_complexity"):
            st.caption(
                f"Time Complexity: **{details.get('time_complexity', 'N/A')}** • "
                f"Space Complexity: **{details.get('space_complexity', 'N/A')}**"
            )

        if details.get("strengths") or details.get("weaknesses") or details.get("improvement_suggestions"):
            f1, f2 = st.columns(2)
            with f1:
                st.markdown("#### Strengths")
                for s in details.get("strengths", []):
                    st.write(f"• {s}")
                st.markdown("#### Weaknesses")
                for w in details.get("weaknesses", []):
                    st.write(f"• {w}")
            with f2:
                st.markdown("#### Improvement Suggestions")
                for tip in details.get("improvement_suggestions", []):
                    st.write(f"• {tip}")
        elif sub.get("stderr"):
            st.markdown("#### Feedback / Notes")
            st.info(sub["stderr"])

        if details.get("corrected_code"):
            with st.expander("🛠️ Suggested Corrected Code"):
                st.code(details["corrected_code"], language=sub["language"].lower())


def render_coding_history() -> None:
    """Render coding submission history with clickable detail view."""
    selected_id = st.session_state.get("selected_coding_sub_id")
    if selected_id is not None:
        sub = get_coding_submission_by_id(int(selected_id))
        if sub:
            _render_submission_detail(sub)
            return
        st.session_state.pop("selected_coding_sub_id", None)

    st.subheader("Coding Submissions")
    subs = list_coding_submissions()
    if not subs:
        st.info("No coding submissions yet. Open a challenge to get started.")
        return

    df = pd.DataFrame(subs)
    passed_total = int((df["status"] == "Passed").sum())
    k1, k2, k3 = st.columns(3)
    k1.metric("Total Submissions", len(df))
    k2.metric("Passed Challenges", passed_total)
    k3.metric("Pass Rate", f"{round(passed_total / len(df) * 100, 1)}%")

    fig = px.bar(
        df.groupby("language", as_index=False)["id"].count().rename(columns={"id": "Submissions"}),
        x="language",
        y="Submissions",
        title="Submissions by Language",
        template="plotly_dark",
        color_discrete_sequence=["#3B82F6"],
    )
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Submission History")
    for s in subs:
        details = s.get("details") if isinstance(s.get("details"), dict) else {}
        marks_str = (
            f"{details['score']}/{details.get('max_score', 100)}"
            if "score" in details
            else f"{s['passed_cases']}/{s['total_cases']} cases"
        )
        with st.container(border=True):
            c1, c2 = st.columns([3.5, 1])
            with c1:
                st.markdown(f"**{s['problem_title']}** — `{s['language']}` · **{s['status']}** · Marks: **{marks_str}**")
                st.caption(f"Candidate: {s['candidate_name']} • Submitted: {s['submitted_at']}")
            with c2:
                st.button(
                    "View Details",
                    key=f"view_sub_{s['id']}",
                    type="primary",
                    use_container_width=True,
                    on_click=_select_submission,
                    args=(s["id"],),
                )
