"""Keystone Dynamic FAQ & System Guide knowledge provider.

Reads KEYSTONE_GUIDE.md directly from the repo root so updates to the guide
are dynamically reflected in the conversational assistant without code changes.
Provides both full markdown context (for LLM grounding) and keyword-indexed
section lookup (for 100% offline fallback).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from ..config import REPO_ROOT

GUIDE_PATH = REPO_ROOT / "KEYSTONE_GUIDE.md"


def get_guide_content() -> str:
    """Read the live KEYSTONE_GUIDE.md content from disk."""
    if GUIDE_PATH.exists():
        return GUIDE_PATH.read_text(encoding="utf-8")
    return (
        "# KEYSTONE User Guide\n\n"
        "Keystone anchors contract templates to Singapore statutes, regulations, and case law.\n"
        "Use the Workbench to inspect documents and confirm labels."
    )


def parse_guide_sections() -> List[Dict[str, str]]:
    """Parse KEYSTONE_GUIDE.md into structured sections for search."""
    raw = get_guide_content()
    sections = []
    # Match any markdown heading (#, ##, ###) and its body until the next heading or end of file
    pattern = re.compile(r"(?m)^(#{1,3})\s+([^\n]+)\n([\s\S]*?)(?=(?:^#{1,3}\s+)|\Z)")
    for match in pattern.finditer(raw):
        level, title, body = match.groups()
        title = title.strip()
        body = body.strip()
        if title:
            sections.append({
                "title": title,
                "body": body,
                "full": f"{level} {title}\n\n{body}",
            })
    return sections


def search_guide_offline(query: str) -> str:
    """Deterministic keyword-based lookup in KEYSTONE_GUIDE.md when offline."""
    query_lower = query.lower()
    sections = parse_guide_sections()

    best_match = None
    max_score = 0

    keywords = [w for w in re.findall(r"\w+", query_lower) if len(w) > 2]

    for sec in sections:
        score = 0
        title_lower = sec["title"].lower()
        body_lower = sec["body"].lower()

        for kw in keywords:
            if kw in title_lower:
                score += 5
            if kw in body_lower:
                score += 1

        if score > max_score:
            max_score = score
            best_match = sec

    if best_match and max_score > 0:
        return (
            f"Here is the relevant guide from **KEYSTONE_GUIDE.md** ({best_match['title']}):\n\n"
            f"{best_match['body']}"
        )

    # General fallback
    return (
        "Here is an overview of **Keystone** from the user guide:\n\n"
        "Keystone provides two views: **💬 Assistant** for conversational triage and **🏛️ Workbench** for deep verification.\n\n"
        "- **Anchor Contract to Law:** Links clauses to Singapore Acts, Regulations, or Precedents.\n"
        "- **Scan Regulatory Radar:** Ingests new gazettes, circulars, or court rulings.\n"
        "- **Run Impact & Ripple Audit:** Evaluates direct collisions and multi-hop graph dependencies.\n\n"
        "To explore or confirm labels, switch to the **🏛️ Workbench** tab."
    )
