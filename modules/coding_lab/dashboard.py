"""Coding & Debugging Lab workspace dashboard with controlled sub-navigation."""

from __future__ import annotations

import streamlit as st

from database.models import list_coding_problems
from modules.coding_lab.code_editor import render_code_editor
from modules.coding_lab.problem_generator import render_problem_generator
from modules.coding_lab.results import render_coding_history

CL_TABS = ["💻 Coding Workspace", "📚 Saved Challenges", "📊 Submissions"]


def _set_cl_tab(tab_name: str) -> None:
    if tab_name in CL_TABS:
        st.session_state.coding_lab_tab = tab_name
        st.session_state.cl_tab_radio = tab_name


def _on_cl_tab_change() -> None:
    selected = st.session_state.get("cl_tab_radio")
    if selected in CL_TABS:
        st.session_state.coding_lab_tab = selected


def _open_saved_challenge(problem: dict) -> None:
    """Callback to load a saved challenge and switch directly to Coding Workspace."""
    st.session_state.active_coding_problem = problem
    st.session_state.coding_editor_code = problem["starter_code"]
    st.session_state._loaded_problem_key = str(problem.get("id") or problem["title"])
    st.session_state.coding_last_result = None
    st.session_state.coding_submitted = False
    _set_cl_tab("💻 Coding Workspace")


def render_coding_lab_workspace(candidate_name: str = "Student") -> None:
    """Entry point for the Coding & Debugging Lab workspace."""
    if "coding_lab_tab" not in st.session_state:
        st.session_state.coding_lab_tab = "💻 Coding Workspace"

    curr_idx = CL_TABS.index(st.session_state.coding_lab_tab)
    active_tab = st.radio(
        "Coding Lab Section",
        CL_TABS,
        index=curr_idx,
        horizontal=True,
        key="cl_tab_radio",
        on_change=_on_cl_tab_change,
        label_visibility="collapsed",
    )
    st.divider()

    if active_tab == "💻 Coding Workspace":
        with st.expander(
            "✨ Generate New AI Coding Challenge",
            expanded=not bool(st.session_state.get("active_coding_problem")),
        ):
            render_problem_generator()

        active_problem = st.session_state.get("active_coding_problem")
        if active_problem:
            render_code_editor(candidate_name, active_problem)
        else:
            st.info("Generate a new coding challenge above or open one from **Saved Challenges**.")

    elif active_tab == "📚 Saved Challenges":
        st.subheader("Saved Coding Challenges")
        problems = list_coding_problems(limit=50)
        if not problems:
            st.info("No coding challenges saved yet. Generate one using Gemini in the Coding Workspace.")
        else:
            for p in problems:
                with st.container(border=True):
                    c1, c2 = st.columns([3.5, 1])
                    with c1:
                        st.markdown(f"**{p['title']}**")
                        st.caption(
                            f"{p['language']} • {p['topic']} • {p['challenge_type']} • {p['difficulty']}"
                        )
                    with c2:
                        st.button(
                            "Open",
                            key=f"open_cp_{p['id']}",
                            type="primary",
                            use_container_width=True,
                            on_click=_open_saved_challenge,
                            args=(p,),
                        )

    elif active_tab == "📊 Submissions":
        render_coding_history()
