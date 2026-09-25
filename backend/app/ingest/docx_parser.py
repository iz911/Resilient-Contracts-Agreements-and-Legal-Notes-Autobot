"""Parse a .docx file into an ordered list of clause-like segments.

Strategy:
1. Extract all paragraphs from the document.
2. Identify clause headings by Word style (Heading 1/2/3) or by pattern matching
   (e.g. "1.1", "Clause 5", "SECTION 3.2").
3. Group body text under each heading to form a ParsedClause.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument


@dataclass
class ParsedClause:
    clause_ref: str       # e.g. "5.3" or "Clause 5"
    heading: str          # e.g. "Fees & GST"
    text: str             # Full body text of the clause
    order_index: int


_CLAUSE_REF_RE = re.compile(
    r"^(?:(?:Clause|Article|Section|CLAUSE|ARTICLE|SECTION|Schedule|SCHEDULE)\s+)?(\d+(?:\.\d+)*|\([0-9a-zA-Z]+\))\s*[.:\-–—]?\s*(.*)",
    re.IGNORECASE,
)


def parse_docx(filepath: str | Path) -> list[ParsedClause]:
    """Parse a .docx file into structured clause segments."""
    doc = DocxDocument(str(filepath))
    clauses: list[ParsedClause] = []
    current_ref = ""
    current_heading = ""
    current_body_lines: list[str] = []
    order = 0

    def flush():
        nonlocal order
        if current_ref or current_body_lines:
            text = "\n".join(current_body_lines).strip()
            if text:
                clauses.append(ParsedClause(
                    clause_ref=current_ref or str(order + 1),
                    heading=current_heading or ("General Provisions" if order == 0 else ""),
                    text=text,
                    order_index=order,
                ))
                order += 1

    # Extract paragraphs
    paragraphs = list(doc.paragraphs)

    # Also capture table contents if present (e.g. schedules, commercial terms)
    for table in doc.tables:
        for row in table.rows:
            cell_texts = [c.text.strip() for c in row.cells if c.text.strip()]
            if cell_texts:
                # Add as simulated paragraph
                class SimplePara:
                    def __init__(self, t):
                        self.text = t
                        self.style = None
                        self.runs = []
                paragraphs.append(SimplePara(" — ".join(cell_texts)))

    for para in paragraphs:
        text = para.text.strip()
        if not text:
            continue

        is_heading_style = bool(
            para.style and hasattr(para.style, "name") and para.style.name and
            para.style.name.lower().startswith("heading")
        )

        is_bold_heading = bool(
            hasattr(para, "runs") and para.runs and
            all(r.bold for r in para.runs if r.text.strip()) and
            len(text) < 90
        )

        is_all_caps_heading = bool(
            text.isupper() and len(text.split()) <= 7 and len(text) < 70
        )

        m = _CLAUSE_REF_RE.match(text)

        if is_heading_style or is_bold_heading or is_all_caps_heading or m:
            flush()
            if m:
                current_ref = m.group(1).strip("()")
                current_heading = m.group(2).strip() if m.group(2) else ""
            else:
                current_ref = ""
                current_heading = text
            current_body_lines = []
        else:
            current_body_lines.append(text)

    flush()

    # Fallback: if only 1 massive block was created and it contains numbered lines, split it
    if len(clauses) <= 1 and clauses and len(clauses[0].text) > 300:
        lines = clauses[0].text.split("\n")
        split_clauses: list[ParsedClause] = []
        sub_ref = ""
        sub_heading = ""
        sub_body: list[str] = []
        sub_order = 0

        def sub_flush():
            nonlocal sub_order
            if sub_ref or sub_body:
                t = "\n".join(sub_body).strip()
                if t:
                    split_clauses.append(ParsedClause(
                        clause_ref=sub_ref or str(sub_order + 1),
                        heading=sub_heading,
                        text=t,
                        order_index=sub_order,
                    ))
                    sub_order += 1

        for line in lines:
            lm = _CLAUSE_REF_RE.match(line.strip())
            if lm:
                sub_flush()
                sub_ref = lm.group(1).strip("()")
                sub_heading = lm.group(2).strip() if lm.group(2) else ""
                sub_body = []
            else:
                sub_body.append(line)
        sub_flush()
        if len(split_clauses) > 1:
            return split_clauses

    return clauses
