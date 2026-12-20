"""Platform-wide analytics and coding challenge repository."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from database.models import list_coding_problems, list_completed_attempts


def render_admin_analytics() -> None:
    """Render exam and coding analytics."""
    st.subheader("Platform Performance Analytics")
    attempts = list_completed_attempts(limit=300)
    if not attempts:
        st.info("No completed exam attempts recorded yet.")
    else:
        df = pd.DataFrame(attempts)
        c1, c2 = st.columns(2)
        with c1:
            subj_avg = df.groupby("subject", as_index=False)["percentage"].mean()
            fig = px.bar(
                subj_avg,
                x="subject",
                y="percentage",
                title="Average Score by Subject (%)",
                range_y=[0, 100],
                template="plotly_dark",
                color_discrete_sequence=["#3B82F6"],
            )
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig2 = px.histogram(
                df,
                x="percentage",
                nbins=10,
                title="Score Distribution (%)",
                template="plotly_dark",
                color_discrete_sequence=["#22D3EE"],
            )
            fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown("#### Recent Exam Attempts")
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Coding Challenge Repository")
    problems = list_coding_problems(limit=100)
    if not problems:
        st.info("No coding challenges stored yet.")
    else:
        cp_df = pd.DataFrame(
            [
                {
                    "ID": p["id"],
                    "Title": p["title"],
                    "Language": p["language"],
                    "Topic": p["topic"],
                    "Type": p["challenge_type"],
                    "Difficulty": p["difficulty"],
                    "Source": p["source"],
                }
                for p in problems
            ]
        )
        st.dataframe(cp_df, use_container_width=True, hide_index=True)
