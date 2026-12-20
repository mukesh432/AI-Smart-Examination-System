"""Split-pane Coding & Debugging Lab + interactive Predict-the-Output UI."""

from __future__ import annotations

import streamlit as st

from database.models import list_coding_problems
from modules.coding_lab.code_runner import (
    run_sample_ai_check,
    submit_coding_solution,
    submit_predict_output_answer,
)
from services.gemini_service import GeminiServiceError


def _select_problem(problem: dict) -> None:
    st.session_state.active_coding_problem = problem
    st.session_state.coding_editor_code = problem["starter_code"]
    st.session_state.coding_last_result = None
    st.session_state.coding_submitted = False


def _render_question_nav_bar(problem: dict, filter_predict_only: bool = False) -> None:
    """Render Previous / Next navigation across saved challenges."""
    all_problems = list_coding_problems(limit=100)
    if filter_predict_only:
        nav_list = [p for p in all_problems if p.get("challenge_type") == "Predict the output"]
        if not nav_list:
            nav_list = all_problems
    else:
        nav_list = all_problems

    if len(nav_list) <= 1:
        return

    ids = [p.get("id") for p in nav_list]
    curr_id = problem.get("id")
    curr_idx = ids.index(curr_id) if curr_id in ids else 0

    prev_problem = nav_list[curr_idx - 1] if curr_idx > 0 else nav_list[0]
    next_problem = nav_list[curr_idx + 1] if curr_idx < len(nav_list) - 1 else nav_list[-1]

    n1, n2, n3 = st.columns([1, 2, 1])
    with n1:
        st.button(
            "⬅️ Previous Question",
            disabled=(curr_idx == 0),
            use_container_width=True,
            key=f"nav_prev_cp_{curr_id}",
            on_click=_select_problem,
            args=(prev_problem,),
        )
    with n2:
        st.markdown(
            f"<div style='text-align:center; padding-top:8px; color:#CBD5E1;'>"
            f"Challenge <strong>{curr_idx + 1}</strong> of <strong>{len(nav_list)}</strong></div>",
            unsafe_allow_html=True,
        )
    with n3:
        st.button(
            "Next Question ➡️",
            disabled=(curr_idx >= len(nav_list) - 1),
            use_container_width=True,
            key=f"nav_next_cp_{curr_id}",
            on_click=_select_problem,
            args=(next_problem,),
        )


def _render_predict_output_workspace(candidate_name: str, problem: dict) -> None:
    """Interactive Predict-the-Output workflow with progress tracking and AI evaluation."""
    if "po_progress" not in st.session_state:
        st.session_state.po_progress = {}
    if "po_results" not in st.session_state:
        st.session_state.po_results = {}
    if "po_inputs" not in st.session_state:
        st.session_state.po_inputs = {}

    prob_key = str(problem.get("id") or problem["title"])

    # Compute overall progress metrics across Predict-the-Output questions
    progress_map = st.session_state.po_progress
    attempted = len(progress_map)
    correct_cnt = sum(1 for v in progress_map.values() if v["status"] == "Correct")
    incorrect_cnt = sum(1 for v in progress_map.values() if v["status"] == "Incorrect")
    total_marks = sum(v["marks"] for v in progress_map.values())
    max_possible = sum(v["max_marks"] for v in progress_map.values())
    accuracy = round((total_marks / max_possible) * 100, 1) if max_possible > 0 else 0.0

    if attempted > 0:
        pm1, pm2, pm3, pm4, pm5 = st.columns(5)
        pm1.metric("Attempted", attempted)
        pm2.metric("Correct", correct_cnt)
        pm3.metric("Incorrect", incorrect_cnt)
        pm4.metric("Total Marks", f"{total_marks}/{max_possible}")
        pm5.metric("Accuracy", f"{accuracy}%")

    _render_question_nav_bar(problem, filter_predict_only=False)

    st.markdown(
        f'<div class="question-card">'
        f'<span class="badge badge-cyan">{problem["language"]} · Predict the Output</span> '
        f'<span class="badge badge-blue">{problem["difficulty"]}</span> '
        f'<span class="badge badge-violet">{problem["topic"]}</span>'
        f'<h3 style="margin-top:10px;">{problem["title"]}</h3>'
        f'<p>{problem["statement"]}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    col_code, col_ans = st.columns([1.15, 1.0], gap="large")

    with col_code:
        st.markdown("#### Code Snippet")
        st.code(problem["starter_code"], language=problem["language"].lower())
        if problem.get("sample_input"):
            st.caption("Program Input (stdin)")
            st.code(problem["sample_input"], language="text")

    with col_ans:
        st.markdown("#### Your Predicted Output")
        already_submitted = prob_key in st.session_state.po_results
        saved_input = st.session_state.po_inputs.get(prob_key, "")

        student_out = st.text_area(
            "Type the exact output you think this program produces (supports multiline):",
            value=saved_input,
            height=220,
            disabled=already_submitted,
            placeholder="Enter expected output here...",
            key=f"po_input_{prob_key}",
        )
        if not already_submitted:
            st.session_state.po_inputs[prob_key] = student_out

        b1, b2 = st.columns(2)
        with b1:
            submit_clicked = st.button(
                "🚀 Submit Answer",
                type="primary",
                disabled=already_submitted,
                use_container_width=True,
                key=f"po_submit_{prob_key}",
            )
        with b2:
            retry_clicked = st.button(
                "🔄 Try Again",
                disabled=not already_submitted,
                use_container_width=True,
                key=f"po_retry_{prob_key}",
            )

        if retry_clicked:
            st.session_state.po_results.pop(prob_key, None)
            st.rerun()

        if submit_clicked:
            with st.spinner("Evaluating your predicted output with Gemini AI..."):
                try:
                    res = submit_predict_output_answer(candidate_name, problem, student_out)
                    res["student_output"] = student_out
                    st.session_state.po_results[prob_key] = res
                    st.session_state.po_progress[prob_key] = {
                        "status": res["status"],
                        "marks": res["marks"],
                        "max_marks": res["max_marks"],
                    }
                    st.rerun()
                except GeminiServiceError as exc:
                    st.error(str(exc))

    # Show evaluation results ONLY after submission (expected output never revealed beforehand)
    eval_res = st.session_state.po_results.get(prob_key)
    if eval_res:
        st.divider()
        st.markdown(f"### {eval_res['eval_label']}")
        status = eval_res["status"]
        if status == "Correct":
            st.success(f"Status: {status} — Marks: {eval_res['marks']}/{eval_res['max_marks']}")
        elif status == "Partially Correct":
            st.warning(f"Status: {status} — Marks: {eval_res['marks']}/{eval_res['max_marks']}")
        else:
            st.error(f"Status: {status} — Marks: {eval_res['marks']}/{eval_res['max_marks']}")

        r1, r2 = st.columns(2)
        with r1:
            st.caption("Your Submitted Output")
            st.code(eval_res["student_output"] or "(empty)", language="text")
        with r2:
            st.caption("Correct Expected Output")
            st.code(eval_res["expected_output"] or "(empty)", language="text")

        st.markdown("#### Explanation")
        st.write(eval_res["explanation"])

        with st.expander("📘 Show Explanation & Step-by-Step Code Reasoning", expanded=True):
            for step in eval_res.get("step_by_step_reasoning", []):
                st.write(f"• {step}")
            if eval_res.get("common_mistakes"):
                st.markdown("**Common Mistakes to Avoid:**")
                for cm in eval_res["common_mistakes"]:
                    st.write(f"• {cm}")


def render_code_editor(candidate_name: str, problem: dict) -> None:
    """Render either Predict-the-Output workflow or Split-Pane Coding/Debugging Lab."""
    if problem.get("challenge_type") == "Predict the output":
        _render_predict_output_workspace(candidate_name, problem)
        return

    prob_key = str(problem.get("id") or problem["title"])
    if st.session_state.get("_loaded_problem_key") != prob_key:
        st.session_state.coding_editor_code = problem["starter_code"]
        st.session_state._loaded_problem_key = prob_key

    _render_question_nav_bar(problem, filter_predict_only=False)

    left_col, right_col = st.columns([1.05, 1.25], gap="large")

    # LEFT PANEL: Problem statement, examples, constraints, hints, I/O instructions
    with left_col:
        st.markdown(
            f'<div class="question-card">'
            f'<span class="badge badge-cyan">{problem["language"]} · {problem["challenge_type"]}</span> '
            f'<span class="badge badge-blue">{problem["difficulty"]}</span> '
            f'<span class="badge badge-violet">{problem["topic"]}</span>'
            f'<h3 style="margin-top:10px;">{problem["title"]}</h3>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown("#### Problem Statement")
        st.markdown(problem["statement"])

        st.markdown("#### Input / Output Instructions")
        st.markdown(f"**Input Format:** {problem['input_format']}")
        st.markdown(f"**Output Format:** {problem['output_format']}")

        st.markdown("#### Sample Example")
        ex1, ex2 = st.columns(2)
        with ex1:
            st.caption("Sample Input")
            st.code(problem.get("sample_input", "") or "(empty)", language="text")
        with ex2:
            st.caption("Sample Output")
            st.code(problem.get("sample_output", "") or "(empty)", language="text")

        st.markdown("#### Constraints")
        st.info(problem["constraints"])

        hints = problem.get("hints", [])
        if hints:
            with st.expander("💡 View Hints"):
                for i, h in enumerate(hints, 1):
                    st.write(f"{i}. {h}")

    # RIGHT PANEL: Code editor, quick AI check, full AI evaluation, reset
    with right_col:
        st.markdown(f"#### Code Editor ({problem['language']})")
        code_val = st.text_area(
            "Write your solution below",
            value=st.session_state.coding_editor_code,
            height=380,
            key=f"editor_area_{prob_key}",
            label_visibility="collapsed",
        )
        st.session_state.coding_editor_code = code_val

        btn1, btn2, btn3 = st.columns(3)
        with btn1:
            quick_clicked = st.button("🔍 Predict Output", use_container_width=True, key=f"btn_pred_{prob_key}")
        with btn2:
            submit_clicked = st.button("🚀 Submit & Evaluate", type="primary", use_container_width=True, key=f"btn_sub_{prob_key}")
        with btn3:
            reset_clicked = st.button("↺ Reset Code", use_container_width=True, key=f"btn_rst_{prob_key}")

        if reset_clicked:
            st.session_state.coding_editor_code = problem["starter_code"]
            st.session_state.pop(f"editor_area_{prob_key}", None)
            st.session_state.coding_last_result = None
            st.rerun()

        if quick_clicked:
            with st.spinner("Analyzing code and predicting output with Gemini AI..."):
                try:
                    res = run_sample_ai_check(problem, code_val)
                    res["mode"] = "sample"
                    st.session_state.coding_last_result = res
                except GeminiServiceError as exc:
                    st.error(str(exc))

        if submit_clicked:
            with st.spinner("Evaluating solution, complexity, and test cases with Gemini AI..."):
                try:
                    res = submit_coding_solution(candidate_name, problem, code_val)
                    res["mode"] = "submit"
                    st.session_state.coding_last_result = res
                    st.session_state.coding_submitted = True
                except GeminiServiceError as exc:
                    st.error(str(exc))

    # BOTTOM PANEL: AI Analysis, Predicted Output, Complexity & Feedback
    st.divider()
    st.markdown("### AI Code Evaluation & Feedback")
    last_res = st.session_state.get("coding_last_result")
    if not last_res:
        st.caption(
            "Click **Predict Output** for a quick sample check, or **Submit & Evaluate** for full AI grading, "
            "complexity analysis, and improvement feedback."
        )
    else:
        status = last_res["status"]
        if status == "Correct":
            st.success(f"Evaluation: {status} — Score: {last_res['score']}/100")
        elif status == "Needs Improvement":
            st.warning(f"Evaluation: {status} — Score: {last_res['score']}/100")
        else:
            st.error(f"Evaluation: {status} — Score: {last_res['score']}/100")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Score", f"{last_res['score']}/100")
        m2.metric("Test Cases Satisfied", f"{last_res['passed_cases']}/{last_res['total_cases']}")
        m3.metric("Time Complexity", last_res["time_complexity"])
        m4.metric("Space Complexity", last_res["space_complexity"])

        st.markdown(f"#### {last_res['output_label']}")
        st.code(last_res["predicted_output"] or "(no output predicted)", language="text")

        err_col1, err_col2 = st.columns(2)
        with err_col1:
            st.markdown("#### Syntax Errors")
            if last_res["syntax_errors"]:
                for e in last_res["syntax_errors"]:
                    st.error(e)
            else:
                st.success("No syntax errors detected.")
        with err_col2:
            st.markdown("#### Logical / Edge-Case Mistakes")
            if last_res["logical_mistakes"]:
                for m in last_res["logical_mistakes"]:
                    st.warning(m)
            else:
                st.success("No logical issues detected.")

        if last_res.get("sql_notes"):
            st.markdown("#### SQL Query Analysis")
            st.info(last_res["sql_notes"])

        fb1, fb2 = st.columns(2)
        with fb1:
            st.markdown("#### Strengths")
            for s in last_res.get("strengths", []):
                st.write(f"• {s}")
            st.markdown("#### Weaknesses")
            for w in last_res.get("weaknesses", []):
                st.write(f"• {w}")
        with fb2:
            st.markdown("#### Improvement Suggestions")
            for tip in last_res.get("improvement_suggestions", []):
                st.write(f"• {tip}")
            if last_res.get("concept_explanation"):
                st.markdown("#### Concept Explanation")
                st.write(last_res["concept_explanation"])

        if last_res.get("test_case_analysis"):
            with st.expander("📋 AI Test Case Reasoning"):
                for tc in last_res["test_case_analysis"]:
                    icon = "✅" if tc["passed"] else "❌"
                    st.write(f"{icon} **Case #{tc['case']}:** {tc['ai_assessment']}")

        if last_res.get("corrected_code"):
            with st.expander("🛠️ Suggested Corrected Code"):
                st.code(last_res["corrected_code"], language=problem["language"].lower())

    if st.session_state.get("coding_submitted"):
        with st.expander("📘 View Reference Solution & Explanation"):
            st.markdown(problem["explanation"])
            st.code(problem["reference_solution"], language=problem["language"].lower())
