"""Security utilities: HTML/XML sanitization for safe rendering."""

from __future__ import annotations

import html


def escape_html(value: object) -> str:
    """Escape HTML/XML special characters for safe rendering in ReportLab or HTML."""
    return html.escape(str(value if value is not None else ""), quote=True)
