"""Parse a .pdf file into clause-like segments using PyMuPDF (fitz).

PDF parsing strategy:
1. Extract text page by page.
2. Apply clause-reference regex patterns to identify boundaries.
3. Group text under each detected heading into a ParsedClause.
"""
from __future__ import annotations

import re
from pathlib import Path

import pymupdf as fitz

from .docx_parser import ParsedClause

_CLAUSE_REF_RE = re.compile(
    r"^(?:(?:Clause|Article|Section|CLAUSE|ARTICLE|SECTION)\s+)?(\d+(?:\.\d+)*)\s*[.:\-–—]?\s*(.*)",
    re.IGNORECASE,
)


def parse_pdf(filepath: str | Path) -> list[ParsedClause]:
    """Parse a PDF file into structured clause segments."""
    doc = fitz.open(str(filepath))
    all_text = ""
    for page in doc:
        all_text += page.get_text("text") + "\n"
    doc.close()

    lines = all_text.split("\n")
    clauses: list[ParsedClause] = []
    current_ref = ""
    current_heading = ""
    current_body_lines: list[str] = []
    order = 0

    def flush():
        nonlocal order
        if current_ref or current_body_lines:
            text = " ".join(current_body_lines).strip()
            # Normalize excessive whitespace
            text = re.sub(r"\s+", " ", text)
            if text and len(text) > 20:  # Skip very short noise lines/headers
                clauses.append(ParsedClause(
                    clause_ref=current_ref or str(order + 1),
                    heading=current_heading,
                    text=text,
                    order_index=order,
                ))
                order += 1

    for line in lines:
        line = line.strip()
        if not line:
            continue

        m = _CLAUSE_REF_RE.match(line)
        if m:
            flush()
            current_ref = m.group(1)
            current_heading = m.group(2).strip() if m.group(2) else ""
            current_body_lines = []
        else:
            current_body_lines.append(line)

    flush()
    return clauses
