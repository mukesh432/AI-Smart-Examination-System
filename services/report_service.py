"""Report generation service for PDF, CSV, and JSON exports."""

from __future__ import annotations

import io
import json
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config.settings import PASS_PERCENTAGE
from utils.security import escape_html


def generate_json_report(meta: dict[str, Any], eval_result: dict[str, Any], duration_used: str) -> str:
    """Serialize exam report to formatted JSON string."""
    payload = {
        "student": meta.get("student", ""),
        "subject": meta.get("subject", ""),
        "chapter": meta.get("chapter", ""),
        "topic": meta.get("topic", ""),
        "difficulty": meta.get("difficulty", ""),
        "date": meta.get("date", ""),
        "duration_used": duration_used,
        "total_questions": eval_result["total_questions"],
        "attempted_count": eval_result["attempted_count"],
        "correct_count": eval_result["correct_count"],
        "partial_count": eval_result["partial_count"],
        "incorrect_count": eval_result["incorrect_count"],
        "unanswered_count": eval_result["unanswered_count"],
        "score": eval_result["score"],
        "max_score": eval_result["max_score"],
        "percentage": eval_result["percentage"],
        "weak_areas": eval_result["weak_areas"],
        "suggestions": eval_result["suggestions"],
        "answers": eval_result["rows"],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def generate_csv_report(rows: list[dict[str, Any]]) -> bytes:
    """Serialize detailed question rows to UTF-8 CSV bytes."""
    df = pd.DataFrame(rows)
    return df.to_csv(index=False).encode("utf-8-sig")


def generate_pdf_report(
    meta: dict[str, Any],
    eval_result: dict[str, Any],
    duration_used: str,
) -> bytes:
    """Build a safe, styled PDF report using ReportLab with XML/HTML escaping."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#172554"),
            fontSize=18,
            spaceAfter=10,
        )
    )
    styles.add(ParagraphStyle(name="CellSmall", parent=styles["BodyText"], fontSize=7.5, leading=10))

    pct = eval_result["percentage"]
    status_label = "PASS" if pct >= PASS_PERCENTAGE else "NEEDS IMPROVEMENT"

    story = [
        Paragraph("AI-Based Smart Online Examination — Result Report", styles["ReportTitle"]),
        Paragraph(
            f"<b>Student:</b> {escape_html(meta.get('student'))} &nbsp;&nbsp; "
            f"<b>Subject:</b> {escape_html(meta.get('subject'))} &nbsp;&nbsp; "
            f"<b>Topic:</b> {escape_html(meta.get('topic'))}",
            styles["BodyText"],
        ),
        Spacer(1, 6),
        Paragraph(
            f"<b>Difficulty:</b> {escape_html(meta.get('difficulty'))} &nbsp;&nbsp; "
            f"<b>Date:</b> {escape_html(meta.get('date'))} &nbsp;&nbsp; "
            f"<b>Time Taken:</b> {escape_html(duration_used)}",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Score:</b> {eval_result['score']}/{eval_result['max_score']} &nbsp;&nbsp; "
            f"<b>Accuracy:</b> {pct}% &nbsp;&nbsp; "
            f"<b>Status:</b> {status_label}",
            styles["Heading2"],
        ),
        Spacer(1, 10),
    ]

    data = [["#", "Question", "Type", "Your Answer", "Correct Answer", "Result"]]
    for i, r in enumerate(eval_result["rows"], 1):
        data.append(
            [
                str(i),
                Paragraph(escape_html(str(r["Question"])[:180]), styles["CellSmall"]),
                escape_html(r["Type"]),
                Paragraph(escape_html(str(r["Your answer"])[:100]), styles["CellSmall"]),
                Paragraph(escape_html(str(r["Correct answer"])[:100]), styles["CellSmall"]),
                escape_html(f"{r['Result']} ({r['Score']})"),
            ]
        )

    table = Table(data, repeatRows=1, colWidths=[22, 165, 62, 90, 95, 65])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 12))

    for tip in eval_result.get("suggestions", []):
        story.append(Paragraph(f"• {escape_html(tip)}", styles["BodyText"]))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
