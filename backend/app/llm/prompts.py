"""Prompt templates for each tool.

System prompts are OVERRIDABLE per tool via env (see config): set
TOOL1_SYSTEM_PROMPT / TOOL2_SYSTEM_PROMPT / TOOL3_SYSTEM_PROMPT to replace the
defaults below without touching code. `get_system_prompt(role)` resolves the
override, falling back to the default here.
"""
from __future__ import annotations

import json

from ..config import get_settings

# --------------------------------------------------------------------------- #
# Default system prompts
# --------------------------------------------------------------------------- #

DEFAULT_TOOL1_SYSTEM = (
    "You are a meticulous Singapore legal analyst. For a given contract clause, "
    "identify the specific pieces of law it depends on for its intended legal "
    "effect: statutes (with section), subsidiary legislation (regulations/rules), "
    "and case law (with neutral citation). Only include law the clause genuinely "
    "relies on — do not pad. For each, explain briefly HOW the clause depends on "
    "it (the 'reliance note'). If you are unsure, say so and lower confidence "
    "rather than inventing a citation. Never fabricate citations."
)

DEFAULT_TOOL2_SYSTEM = (
    "You extract structured facts from a regulatory-change document (a gazette "
    "notification, amendment act, circular, or revised guideline). Identify the "
    "instrument(s) and provision(s) being changed, a concise plain-English "
    "summary of what changed, and topical catchwords. Do not speculate about "
    "downstream impact — only describe the change itself."
)

DEFAULT_TOOL3_SYSTEM = (
    "You are a senior Singapore legal analyst assessing whether a regulatory "
    "change MATERIALLY affects a specific contract clause. You are given: the "
    "clause text, why the clause relies on a particular provision, the baseline "
    "text of that provision (as assumed when the clause was drafted), and the "
    "new/changed text. Decide whether the change alters the legal effect the "
    "clause depends on. Ground every conclusion: quote the exact changed wording "
    "that drives it. If the change is cosmetic, renumbering, or unrelated to the "
    "clause's reliance, say it is NOT material. If you cannot tell from the "
    "provided text, hedge (severity 'low', flag uncertainty) rather than "
    "asserting. Never invent statutory wording."
)

_DEFAULTS = {
    "tool1": DEFAULT_TOOL1_SYSTEM,
    "tool2": DEFAULT_TOOL2_SYSTEM,
    "tool3": DEFAULT_TOOL3_SYSTEM,
}


def get_system_prompt(role: str) -> str:
    """Resolve the system prompt for a role: env override -> default."""
    s = get_settings()
    override = {
        "tool1": s.tool1_system_prompt,
        "tool2": s.tool2_system_prompt,
        "tool3": s.tool3_system_prompt,
    }.get(role, "")
    return override.strip() or _DEFAULTS.get(role, "")


# --------------------------------------------------------------------------- #
# User-message builders
# --------------------------------------------------------------------------- #

def tool1_user(clause_text: str, heading: str = "") -> str:
    schema = {
        "citations": [
            {
                "citation_type": "statute | subsidiary_legislation | case",
                "instrument": "e.g. Employment Act 1968 / Personal Data Protection Regulations 2021 / case name",
                "provision": "e.g. s 12(3) / reg 4 (empty for case-level)",
                "neutral_citation": "e.g. [2020] SGCA 12 (cases only, else empty)",
                "reliance_note": "one sentence: how the clause depends on this law",
                "catchwords": ["topic", "keywords"],
                "confidence": 0.0,
            }
        ]
    }
    return (
        f"Clause heading: {heading or '(none)'}\n"
        f"Clause text:\n\"\"\"\n{clause_text}\n\"\"\"\n\n"
        f"Return JSON exactly matching this schema:\n{json.dumps(schema, indent=2)}"
    )


def tool2_user(raw_text: str) -> str:
    schema = {
        "title": "short title of the change",
        "published_date": "YYYY-MM-DD if stated, else empty",
        "changes": [
            {
                "citation_type": "statute | subsidiary_legislation | case",
                "instrument": "the instrument being changed",
                "provision": "the provision being changed, e.g. s 12(3)",
                "neutral_citation": "for cases only, else empty",
            }
        ],
        "catchwords": ["topic", "keywords"],
        "summary": "2-3 sentence plain-English summary of what changed",
    }
    return (
        f"Regulatory-change document:\n\"\"\"\n{raw_text[:8000]}\n\"\"\"\n\n"
        f"Return JSON exactly matching this schema:\n{json.dumps(schema, indent=2)}"
    )


def redline_user(clause_text: str, change_summary: str, changed_excerpt: str,
                 citation: str) -> str:
    return (
        f"The clause below relies on {citation}, which has changed.\n\n"
        f"Clause (current):\n\"\"\"\n{clause_text}\n\"\"\"\n\n"
        f"What changed: {change_summary}\n"
        f"Key changed wording: {changed_excerpt}\n\n"
        "Propose a minimally-invasive revised version of the clause that keeps its "
        "intent but is consistent with the changed law. Return JSON: "
        '{\"proposed_redline\": \"...revised clause text...\", \"rationale\": \"one sentence\"}. '
        "Do not invent facts; if the fix needs a human decision, say so in the rationale."
    )


def tool3_user(clause_text: str, reliance_note: str, baseline_text: str, change_text: str,
               citation: str) -> str:
    schema = {
        "material": True,
        "severity": "high | medium | low | none",
        "reasoning": "why this is / isn't a material change for THIS clause",
        "changed_excerpt": "verbatim quote from the new/changed text that drives the verdict",
        "suggested_action": "what the responsible lawyer should do",
        "proposed_redline": "optional: suggested revised clause wording, or empty",
    }
    return (
        f"Clause relies on: {citation}\n\n"
        f"Clause text:\n\"\"\"\n{clause_text}\n\"\"\"\n\n"
        f"Why the clause relies on that law (reliance note):\n{reliance_note or '(not recorded)'}\n\n"
        f"Baseline provision text (as assumed when drafted):\n"
        f"\"\"\"\n{baseline_text or '(not recorded)'}\n\"\"\"\n\n"
        f"New / changed law text:\n\"\"\"\n{change_text}\n\"\"\"\n\n"
        f"Return JSON exactly matching this schema:\n{json.dumps(schema, indent=2)}"
    )
