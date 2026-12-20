"""Admin question bank, import/export, and exam scheduling module."""

from __future__ import annotations

import json
import pandas as pd
import streamlit as st

from config.settings import DIFFICULTIES, QUESTION_FORMATS, SUBJECTS
from database.models import (
    create_scheduled_exam,
    delete_question,
    list_questions_admin,
    list_scheduled_exams,
    save_question,
    toggle_scheduled_exam,
)
from utils.validators import validate_question_dict


def render_manage_questions() -> None:
    """Render question bank CRUD, JSON import/export, and exam scheduling."""
    tab_bank, tab_io, tab_sched = st.tabs(
        ["📚 Question Bank", "📥 Import / Export", "📅 Exam Scheduling"]
    )

    with tab_bank:
        st.subheader("Question Bank")
        qs = list_questions_admin(limit=250)
        if not qs:
            st.info("Question bank is empty.")
        else:
            df = pd.DataFrame(qs)[["id", "subject", "topic", "difficulty", "q_type", "question_text", "source"]]
            st.dataframe(df, use_container_width=True, hide_index=True)

            del_id = st.number_input("Question ID to delete", min_value=1, step=1)
            if st.button("Delete Question", type="secondary"):
                delete_question(int(del_id))
                st.success(f"Deleted question #{int(del_id)} (if it existed).")
                st.rerun()

    with tab_io:
        st.subheader("Import / Export Questions (JSON)")
        qs = list_questions_admin(limit=500)
        export_payload = [
            {
                "subject": r["subject"],
                "chapter": r["chapter"],
                "topic": r["topic"],
                "difficulty": r["difficulty"],
                "type": r["q_type"],
                "question": r["question_text"],
                "options": json.loads(r["options_json"]),
                "pairs": json.loads(r["pairs_json"]),
                "answer": json.loads(r["answer_json"]),
                "keywords": json.loads(r["keywords_json"]),
                "explanation": r["explanation"],
            }
            for r in qs
        ]
        st.download_button(
            "⬇️ Export Question Bank (JSON)",
            data=json.dumps(export_payload, indent=2, ensure_ascii=False),
            file_name="question_bank_export.json",
            mime="application/json",
        )

        uploaded = st.file_uploader("Import Questions JSON File", type=["json"])
        if uploaded is not None:
            try:
                items = json.loads(uploaded.read().decode("utf-8"))
                if not isinstance(items, list):
                    st.error("JSON root must be a list of question objects.")
                else:
                    added = 0
                    skipped = 0
                    for item in items:
                        ok, _ = validate_question_dict(item)
                        if ok and save_question(item, source="admin"):
                            added += 1
                        else:
                            skipped += 1
                    st.success(f"Imported {added} question(s); skipped {skipped} invalid or duplicate item(s).")
            except Exception as exc:
                st.error(f"Failed to parse JSON: {exc}")

    with tab_sched:
        st.subheader("Schedule New Examination")
        with st.form("schedule_exam_form"):
            title = st.text_input("Exam Title", placeholder="Mid-Term Python Assessment")
            c1, c2 = st.columns(2)
            with c1:
                subject = st.selectbox("Subject", SUBJECTS)
                chapter = st.text_input("Chapter", "General")
                topic = st.text_input("Topic", "Basics")
            with c2:
                difficulty = st.selectbox("Difficulty", DIFFICULTIES, index=1)
                q_count = st.slider("Question Count", 3, 30, 10)
                duration = st.slider("Duration (minutes)", 5, 120, 20)
            formats = st.multiselect("Formats", QUESTION_FORMATS, default=["MCQ", "True / False"])
            access_code = st.text_input("Optional Access Code", placeholder="Leave blank for open access")
            submit_sched = st.form_submit_button("Create Scheduled Exam", type="primary")

        if submit_sched:
            if not title.strip() or not formats:
                st.error("Exam title and at least one format are required.")
            else:
                create_scheduled_exam(
                    title=title,
                    subject=subject,
                    chapter=chapter,
                    topic=topic,
                    difficulty=difficulty,
                    question_count=q_count,
                    duration_minutes=duration,
                    formats=formats,
                    access_code=access_code,
                )
                st.success("Scheduled exam created.")
                st.rerun()

        st.markdown("#### Existing Scheduled Exams")
        exams = list_scheduled_exams(active_only=False)
        for ex in exams:
            c1, c2 = st.columns([3.5, 1])
            with c1:
                status_txt = "Active" if ex["is_active"] else "Inactive"
                st.markdown(f"**#{ex['id']} · {ex['title']}** ({status_txt})")
                st.caption(f"{ex['subject']} • {ex['topic']} • {ex['question_count']} Qs • {ex['duration_minutes']} min")
            with c2:
                lbl = "Deactivate" if ex["is_active"] else "Activate"
                if st.button(lbl, key=f"tog_ex_{ex['id']}", use_container_width=True):
                    toggle_scheduled_exam(ex["id"], not bool(ex["is_active"]))
                    st.rerun()
