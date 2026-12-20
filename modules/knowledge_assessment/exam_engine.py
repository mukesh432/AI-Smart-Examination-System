"""Interactive one-question-at-a-time Exam Engine with fragment timer and SQLite persistence."""

from __future__ import annotations

import time
import streamlit as st

from database.models import (
    finalize_exam_attempt,
    get_attempt_by_id,
    update_attempt_progress,
)
from services.evaluation_service import evaluate_exam


def _is_q_answered(q: dict, ans: object) -> bool:
    if ans is None:
        return False
    if q["type"] == "Matching":
        return isinstance(ans, dict) and any(v is not None and str(v).strip() != "" for v in ans.values())
    return str(ans).strip() != ""


def _submit_attempt(attempt: dict, auto_submitted: bool) -> None:
    """Evaluate and persist the finalized exam attempt to SQLite."""
    questions = attempt["questions"]
    answers = st.session_state.get("exam_answers", {})
    ended_at = time.time()
    duration_seconds = min(
        attempt["duration_minutes"] * 60,
        max(0, int(ended_at - attempt["started_at"])),
    )

    eval_res = evaluate_exam(questions, answers)
    finalize_exam_attempt(
        attempt_id=attempt["id"],
        attempted_count=eval_res["attempted_count"],
        correct_count=eval_res["correct_count"],
        score=eval_res["score"],
        max_score=eval_res["max_score"],
        percentage=eval_res["percentage"],
        duration_seconds=duration_seconds,
        ended_at=ended_at,
        auto_submitted=auto_submitted,
        answers=answers,
        results=eval_res["rows"],
    )

    st.session_state.last_completed_attempt_id = attempt["id"]
    for key in (
        "active_attempt_id",
        "exam_current_idx",
        "exam_answers",
        "exam_review_flags",
        "confirm_submit",
    ):
        st.session_state.pop(key, None)


@st.fragment(run_every=1)
def _render_countdown_fragment(deadline_ts: float, total_seconds: int) -> None:
    """Update only the timer widget every second without interrupting form inputs."""
    remaining = max(0, int(deadline_ts - time.time()))
    mins, secs = divmod(remaining, 60)
    ratio = min(1.0, max(0.0, remaining / max(1, total_seconds)))

    if remaining <= 60:
        css_cls = "timer-danger"
    elif remaining <= max(120, int(total_seconds * 0.25)):
        css_cls = "timer-warning"
    else:
        css_cls = "timer-normal"

    st.markdown(
        f'<div class="timer-badge {css_cls}">⏱️ Time Remaining: <strong>{mins:02d}:{secs:02d}</strong></div>',
        unsafe_allow_html=True,
    )
    st.progress(ratio)

    if remaining <= 0:
        st.rerun(scope="app")


def render_exam_engine(attempt_id: int, candidate_name: str = "Student") -> None:
    """Render the active examination interface."""
    attempt = get_attempt_by_id(attempt_id)
    if not attempt:
        st.session_state.pop("active_attempt_id", None)
        st.error("Active examination record not found.")
        return

    if attempt["status"] == "completed":
        st.session_state.last_completed_attempt_id = attempt["id"]
        st.session_state.pop("active_attempt_id", None)
        st.rerun()
        return

    # Initialize session buffers from SQLite (supports resume after refresh)
    if "exam_answers" not in st.session_state:
        st.session_state.exam_answers = attempt.get("answers", {})
    if "exam_review_flags" not in st.session_state:
        st.session_state.exam_review_flags = attempt.get("review_flags", [])
    if "exam_current_idx" not in st.session_state:
        st.session_state.exam_current_idx = 0

    # Enforce deadline immediately on rerun
    if time.time() >= attempt["deadline_ts"]:
        _submit_attempt(attempt, auto_submitted=True)
        st.rerun()
        return

    questions = attempt["questions"]
    total_q = len(questions)
    idx = max(0, min(st.session_state.exam_current_idx, total_q - 1))
    st.session_state.exam_current_idx = idx
    q = questions[idx]

    # Top header & non-disruptive timer
    h1, h2 = st.columns([2.2, 1.2])
    with h1:
        st.markdown(f"### {attempt['subject']} — {attempt['topic']}")
        st.caption(
            f"Candidate: {attempt.get('candidate_name', candidate_name)} • Difficulty: {attempt['difficulty']} • "
            f"Question {idx + 1} of {total_q}"
        )
    with h2:
        _render_countdown_fragment(attempt["deadline_ts"], attempt["duration_minutes"] * 60)

    st.divider()

    main_col, nav_col = st.columns([2.6, 1.1])

    with main_col:
        st.markdown(
            f'<div class="question-card"><span class="badge badge-blue">Q{idx + 1} · {q["type"]}</span>'
            f'<h4 style="margin-top:10px;">{q["question"]}</h4></div>',
            unsafe_allow_html=True,
        )

        str_idx = str(idx)
        current_ans = st.session_state.exam_answers.get(str_idx)

        def _save_ans(val: object) -> None:
            st.session_state.exam_answers[str_idx] = val
            update_attempt_progress(
                attempt["id"],
                st.session_state.exam_answers,
                st.session_state.exam_review_flags,
            )

        if q["type"] == "MCQ":
            opts = q.get("options", [])
            pre_idx = opts.index(current_ans) if current_ans in opts else None
            choice = st.radio(
                "Select one option:",
                opts,
                index=pre_idx,
                key=f"q_widget_{attempt['id']}_{idx}",
            )
            if choice != current_ans:
                _save_ans(choice)

        elif q["type"] == "True / False":
            opts = ["True", "False"]
            pre_idx = opts.index(current_ans) if current_ans in opts else None
            choice = st.radio(
                "Select True or False:",
                opts,
                index=pre_idx,
                key=f"q_widget_{attempt['id']}_{idx}",
            )
            if choice != current_ans:
                _save_ans(choice)

        elif q["type"] == "Fill in the blank":
            val = st.text_input(
                "Enter your answer:",
                value=str(current_ans or ""),
                key=f"q_widget_{attempt['id']}_{idx}",
            )
            if val != (current_ans or ""):
                _save_ans(val)

        elif q["type"] == "Matching":
            pairs = q.get("pairs", [])
            rights = q.get("shuffled_rights") or [p[1] for p in pairs]
            match_dict = dict(current_ans) if isinstance(current_ans, dict) else {}
            changed = False
            for j, pair in enumerate(pairs):
                c1, c2 = st.columns([1.2, 2])
                c1.markdown(f"**{pair[0]}**")
                existing_val = match_dict.get(pair[0])
                pre_sel = rights.index(existing_val) if existing_val in rights else None
                picked = c2.selectbox(
                    f"Match for {pair[0]}",
                    rights,
                    index=pre_sel,
                    key=f"q_match_{attempt['id']}_{idx}_{j}",
                    label_visibility="collapsed",
                )
                if picked != existing_val:
                    match_dict[pair[0]] = picked
                    changed = True
            if changed:
                _save_ans(match_dict)

        else:  # Short Answer or Conceptual
            val = st.text_area(
                "Write your answer:",
                value=str(current_ans or ""),
                height=140,
                key=f"q_widget_{attempt['id']}_{idx}",
            )
            if val != (current_ans or ""):
                _save_ans(val)

        # Navigation & Question Controls
        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button("⬅️ Previous", disabled=(idx == 0), use_container_width=True):
                st.session_state.exam_current_idx = idx - 1
                st.rerun()
        with b2:
            is_flagged = idx in st.session_state.exam_review_flags
            flag_label = "Unmark Review" if is_flagged else "🚩 Mark Review"
            if st.button(flag_label, use_container_width=True):
                if is_flagged:
                    st.session_state.exam_review_flags.remove(idx)
                else:
                    st.session_state.exam_review_flags.append(idx)
                update_attempt_progress(
                    attempt["id"],
                    st.session_state.exam_answers,
                    st.session_state.exam_review_flags,
                )
                st.rerun()
        with b3:
            if st.button("🧹 Clear", use_container_width=True):
                st.session_state.exam_answers.pop(str_idx, None)
                st.session_state.pop(f"q_widget_{attempt['id']}_{idx}", None)
                for j in range(10):
                    st.session_state.pop(f"q_match_{attempt['id']}_{idx}_{j}", None)
                update_attempt_progress(
                    attempt["id"],
                    st.session_state.exam_answers,
                    st.session_state.exam_review_flags,
                )
                st.rerun()
        with b4:
            if st.button("Next ➡️", disabled=(idx >= total_q - 1), use_container_width=True):
                st.session_state.exam_current_idx = idx + 1
                st.rerun()

    with nav_col:
        st.markdown("#### Question Palette")
        answered_total = sum(
            1 for i, qq in enumerate(questions) if _is_q_answered(qq, st.session_state.exam_answers.get(str(i)))
        )
        st.caption(f"Answered: **{answered_total}/{total_q}** • Marked: **{len(st.session_state.exam_review_flags)}**")

        cols_per_row = 4
        for row_start in range(0, total_q, cols_per_row):
            row_cols = st.columns(cols_per_row)
            for offset in range(cols_per_row):
                q_i = row_start + offset
                if q_i >= total_q:
                    break
                is_curr = q_i == idx
                is_ans = _is_q_answered(questions[q_i], st.session_state.exam_answers.get(str(q_i)))
                is_rev = q_i in st.session_state.exam_review_flags
                prefix = "●" if is_curr else ("🚩" if is_rev else ("✓" if is_ans else "○"))
                btn_type = "primary" if is_curr else "secondary"
                if row_cols[offset].button(
                    f"{prefix} {q_i + 1}",
                    key=f"pal_{attempt['id']}_{q_i}",
                    type=btn_type,
                    use_container_width=True,
                ):
                    st.session_state.exam_current_idx = q_i
                    st.rerun()

        st.markdown("---")
        if not st.session_state.get("confirm_submit"):
            if st.button("Submit Examination", type="primary", use_container_width=True):
                st.session_state.confirm_submit = True
                st.rerun()
        else:
            unanswered = total_q - answered_total
            st.warning(
                f"Confirm submission? You have **{unanswered}** unanswered question(s)."
            )
            c_yes, c_no = st.columns(2)
            if c_yes.button("Confirm", type="primary", use_container_width=True):
                _submit_attempt(attempt, auto_submitted=False)
                st.rerun()
            if c_no.button("Cancel", use_container_width=True):
                st.session_state.confirm_submit = False
                st.rerun()
