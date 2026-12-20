"""Main Streamlit entrypoint for AI-Based Smart Online Examination and Assessment System."""

from __future__ import annotations

import streamlit as st

from config.settings import APP_ICON, APP_TITLE, CODING_LANGUAGES, CSS_PATH, SUBJECTS
from database.db import init_db
from database.models import get_active_attempt, get_platform_stats
from modules.admin.dashboard import render_admin_dashboard
from modules.coding_lab.dashboard import render_coding_lab_workspace
from modules.knowledge_assessment.dashboard import render_knowledge_assessment_workspace
from services.gemini_service import is_gemini_configured

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_OPTIONS = [
    "Dashboard",
    "Knowledge Assessment",
    "Coding & Debugging Lab",
    "Question Bank & Analytics",
]


def _load_css() -> None:
    if CSS_PATH.exists():
        css_text = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def _init_database_once() -> None:
    if not st.session_state.get("_db_initialized"):
        init_db()
        st.session_state._db_initialized = True


def _navigate_to(target: str) -> None:
    """Callback to switch workspace safely before widget instantiation."""
    if target in NAV_OPTIONS:
        st.session_state.current_workspace = target
        st.session_state.nav_radio = target


def _on_nav_radio_change() -> None:
    """Sync sidebar radio selection into current_workspace."""
    selected = st.session_state.get("nav_radio")
    if selected in NAV_OPTIONS:
        st.session_state.current_workspace = selected


def _render_home_dashboard() -> None:
    """Render a clean, balanced overview dashboard."""
    stats = get_platform_stats()

    # Show meaningful non-zero metrics dynamically
    metric_items: list[tuple[str, str | int]] = [
        ("Question Bank", stats["total_questions"]),
        ("Subjects", len(SUBJECTS) - 1),
        ("Coding Languages", len(CODING_LANGUAGES)),
    ]
    if stats["total_exams"] > 0:
        metric_items.append(("Completed Exams", stats["total_exams"]))
        metric_items.append(("Average Score", f"{stats['avg_score']}%"))
    if stats["total_coding"] > 0:
        metric_items.append(("Coding Submissions", stats["total_coding"]))

    cols = st.columns(len(metric_items))
    for col, (label, val) in zip(cols, metric_items):
        col.metric(label, val)

    st.markdown("### Workspaces")
    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:
        st.markdown(
            '<div class="feature-card">'
            '<span class="badge badge-blue">EXAM ENGINE</span>'
            '<h3>📝 Knowledge Assessment</h3>'
            '<p>Topic-wise AI exams across MCQ, True/False, Fill in the Blank, Matching, Short Answer, '
            'and Conceptual questions with live timer, auto-submit, and PDF/CSV/JSON reports.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Open Knowledge Assessment",
            type="primary",
            use_container_width=True,
            key="home_kb_btn",
            on_click=_navigate_to,
            args=("Knowledge Assessment",),
        )

    with c2:
        st.markdown(
            '<div class="feature-card">'
            '<span class="badge badge-cyan">AI CODE ANALYSIS</span>'
            '<h3>💻 Coding & Debugging Lab</h3>'
            '<p>Generate programming, debugging, and SQL challenges in Python, Java, C, C++, and SQL '
            'with AI output prediction, complexity analysis, and detailed feedback.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Open Coding & Debugging Lab",
            type="primary",
            use_container_width=True,
            key="home_cl_btn",
            on_click=_navigate_to,
            args=("Coding & Debugging Lab",),
        )

    with c3:
        st.markdown(
            '<div class="feature-card">'
            '<span class="badge badge-violet">ANALYTICS & BANK</span>'
            '<h3>📊 Question Bank & Analytics</h3>'
            '<p>Manage saved questions, import or export JSON question sets, schedule timed exams, '
            'and inspect performance trends.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Open Question Bank & Analytics",
            type="secondary",
            use_container_width=True,
            key="home_adm_btn",
            on_click=_navigate_to,
            args=("Question Bank & Analytics",),
        )


def main() -> None:
    _load_css()
    _init_database_once()

    st.markdown(
        f'<div class="portal-header">'
        f'<h1>{APP_ICON} {APP_TITLE}</h1>'
        f'<p>AI-powered examinations, code analysis, and performance analytics.</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if "current_workspace" not in st.session_state:
        st.session_state.current_workspace = "Dashboard"

    # Resume any in-progress exam directly if present
    active_attempt = get_active_attempt()
    if active_attempt and not st.session_state.get("active_attempt_id"):
        st.session_state.active_attempt_id = active_attempt["id"]
        st.session_state.current_workspace = "Knowledge Assessment"

    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        candidate_name = st.text_input("Candidate Name", value="Student", key="candidate_name_input")
        st.divider()

        exam_locked = bool(st.session_state.get("active_attempt_id"))
        if exam_locked:
            st.info("Examination in progress — navigation locked until submission.")
            workspace = "Knowledge Assessment"
        else:
            current_idx = NAV_OPTIONS.index(st.session_state.current_workspace)
            workspace = st.radio(
                "Workspace",
                NAV_OPTIONS,
                index=current_idx,
                key="nav_radio",
                on_change=_on_nav_radio_change,
            )

        st.divider()
        if is_gemini_configured():
            st.caption("🟢 AI Engine Ready")
        else:
            st.caption("🟡 AI Key Not Configured")

    if workspace == "Dashboard":
        _render_home_dashboard()
    elif workspace == "Knowledge Assessment":
        render_knowledge_assessment_workspace(candidate_name)
    elif workspace == "Coding & Debugging Lab":
        render_coding_lab_workspace(candidate_name)
    elif workspace == "Question Bank & Analytics":
        render_admin_dashboard()


if __name__ == "__main__":
    main()
