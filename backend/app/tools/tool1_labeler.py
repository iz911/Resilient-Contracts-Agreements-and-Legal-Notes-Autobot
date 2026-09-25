"""Tool 1 — label each clause with the piece(s) of law it relies on.

Two engines:
  * regex  (always available, no key): structured citation pattern-matching.
  * llm    (if TOOL1_* configured): richer extraction of less-structured
           references plus a 'reliance note' explaining the dependency.

Both return the SAME proposal shape. Proposals are surfaced to the user for
confirmation (human-in-the-loop) rather than written blindly — the router sets
`confirmed` based on how they came in (manual = confirmed, auto = pending).
"""
from __future__ import annotations

from ..citations import Citation, extract_catchwords, extract_citations, make_key
from ..llm import LLMError, get_client
from ..llm.prompts import get_system_prompt, tool1_user


def _proposal_from_citation(c: Citation, method: str, confidence: float,
                            reliance_note: str = "", catchwords: list | None = None) -> dict:
    return {
        "citation_type": c.citation_type,
        "instrument": c.instrument,
        "provision": c.provision,
        "neutral_citation": c.neutral_citation,
        "normalized_key": c.normalized_key,
        "reliance_note": reliance_note,
        "catchwords": catchwords if catchwords is not None else c.catchwords,
        "method": method,
        "confidence": confidence,
    }


def propose_labels_regex(clause_text: str, heading: str = "") -> list[dict]:
    cats = extract_citations(clause_text)
    catchwords = extract_catchwords(f"{heading} {clause_text}")
    return [
        _proposal_from_citation(c, method="regex", confidence=0.5, catchwords=catchwords)
        for c in cats
    ]


def propose_labels_llm(clause_text: str, heading: str = "") -> list[dict]:
    client = get_client("tool1")
    if client is None:
        raise LLMError("Tool 1 LLM is not configured.")
    data = client.chat_json(get_system_prompt("tool1"), tool1_user(clause_text, heading))
    proposals: list[dict] = []
    items = data if isinstance(data, list) else (data.get("citations", []) if isinstance(data, dict) else [])
    for item in items:
        if not isinstance(item, dict):
            continue
        ctype = (item.get("citation_type") or "statute").strip()
        instrument = (item.get("instrument") or "").strip()
        provision = (item.get("provision") or "").strip()
        neutral = (item.get("neutral_citation") or "").strip()
        if not instrument and not neutral:
            continue
        key = make_key(ctype, instrument, provision, neutral)
        proposals.append({
            "citation_type": ctype,
            "instrument": instrument,
            "provision": provision,
            "neutral_citation": neutral,
            "normalized_key": key,
            "reliance_note": (item.get("reliance_note") or "").strip(),
            "catchwords": item.get("catchwords") or [],
            "method": "llm",
            "confidence": float(item.get("confidence", 0.7) or 0.7),
        })
    return proposals


def propose_labels(clause_text: str, heading: str = "", engine: str = "auto") -> dict:
    """Return {'engine': used, 'proposals': [...]}.

    engine: 'auto' (LLM if configured, else regex) | 'llm' | 'regex'.
    Falls back to regex if the LLM errors, so the demo never dead-ends.
    """
    engine = (engine or "auto").lower()
    want_llm = engine in ("auto", "llm") and get_client("tool1") is not None
    if want_llm:
        try:
            return {"engine": "llm", "proposals": propose_labels_llm(clause_text, heading)}
        except LLMError as e:
            if engine == "llm":
                raise
            # auto -> fall back to regex
            return {
                "engine": "regex",
                "fallback_reason": str(e),
                "proposals": propose_labels_regex(clause_text, heading),
            }
    return {"engine": "regex", "proposals": propose_labels_regex(clause_text, heading)}
