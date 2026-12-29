"""Tool 3 — compare a regulatory change against the labeled clauses.

Two stages, as designed:
  Stage 1 (cheap, deterministic): does any confirmed clause label collide with
          the change? Exact on normalized_key, else fuzzy (same Act different
          section, or catchword overlap).
  Stage 2 (expensive, grounded): for each candidate, read the fuller text and
          decide whether the change MATERIALLY affects that specific clause,
          quoting the exact changed wording (grounding). LLM if configured, else
          a deterministic diff that still catches numeric/threshold changes.

Only material (or uncertain) matches become actionable alerts; immaterial ones
are recorded too, so the tool can *show* it correctly declined to cry wolf.
"""
from __future__ import annotations

import re

from sqlalchemy.orm import Session

from ..citations import (
    _LEGAL_TERMS, act_level_key, clause_type_topics, extract_citations, legal_topic, topic_pattern,
)
from ..llm import LLMError, get_client
from ..llm.prompts import get_system_prompt, redline_user, tool3_user
from ..models import Clause, Label, Match, RegulatoryChange
from .tool2_judicial_watch import ruling_summary

# Commas only inside a number, so "2024," at the end of a phrase reads as 2024.
_NUM_RE = re.compile(r"\$?\d(?:[\d,]*\d)?(?:\.\d+)?%?")

# Case citations and paragraph pinpoints: "[2020] SGCA 119", "[2021] 1 SLR 631", "[2015] UKSC 67", "at [82]". Their
# numbers are references, never figures the law sets.
_CASE_REFERENCE_RE = re.compile(
    r"\[(?:19|20)\d{2}\]\s+(?:\d+\s+)?[A-Z][\w()]*(?:\s+[A-Z][\w()]*)?\s+\d+|\[\d+[^\]\n]{0,12}\]"
)

# For describing figures in words: amounts keep "million"/"billion", and dates, the years in the names of
# Acts and section numbers are left out, so "from 1 July 2026 ... raised from 63 to 64" reads as 64.
_FIGURE_RE = re.compile(r"\$?\d(?:[\d,]*\d)?(?:\.\d+)?(?:%|\s+(?:million|billion))?", re.I)
_NOT_A_FIGURE_RE = re.compile(
    r"\b(?:\d{1,2}\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b"
    r"|\b(?:Act|Regulations?|Rules|Order|Code)\s+(?:19|20)\d{2}\b"
    r"|\b(?:section|sections|s|ss|reg|regulation|rule|para|paragraph|part)\.?\s+\d+[A-Z]*\b",
    re.I,
)


# --------------------------------------------------------------------------- #
# Stage 1
# --------------------------------------------------------------------------- #
def stage1_candidates(db: Session, change: RegulatoryChange) -> list[tuple[Clause, Label | None, str, str]]:
    keys = set(change.normalized_keys or [])
    act_keys = {act_level_key(k) for k in keys}
    change_catch = {w.lower() for w in (change.catchwords or [])}

    candidates: list[tuple[Clause, Label | None, str, str]] = []
    matched_clause_ids: set[int] = set()

    # 1. Primary: Confirmed Labels (Deterministic anchor matching)
    labels = db.query(Label).filter(Label.confirmed.is_(True)).all()
    for label in labels:
        clause = label.clause
        if not clause:
            continue
        lk = label.normalized_key
        lk_act = act_level_key(lk)
        is_act_level_label = ":s" not in lk
        if lk in keys:
            candidates.append((clause, label, "exact_citation", lk))
            matched_clause_ids.add(clause.id)
        elif is_act_level_label and lk_act in act_keys:
            # Clause cites the whole Act; the change amends that Act -> direct hit.
            candidates.append((clause, label, "exact_citation", lk_act))
            matched_clause_ids.add(clause.id)
        elif lk_act in act_keys:
            # Clause cites a section; change touches a different section of same Act.
            candidates.append((clause, label, "fuzzy_topic", lk_act))
            matched_clause_ids.add(clause.id)
        else:
            lcw = {w.lower() for w in (label.catchwords or [])}
            if change_catch and len(change_catch & lcw) >= 2:
                candidates.append((clause, label, "fuzzy_topic", "catchwords:" + ",".join(sorted(change_catch & lcw))))
                matched_clause_ids.add(clause.id)

    # 2. Candidate: Unconfirmed Labels (Proposals awaiting partner review)
    unconfirmed = db.query(Label).filter(Label.confirmed.is_(False)).all()
    for label in unconfirmed:
        clause = label.clause
        if not clause or clause.id in matched_clause_ids:
            continue
        lk = label.normalized_key
        lk_act = act_level_key(lk)
        lcw = {w.lower() for w in (label.catchwords or [])}
        if lk in keys:
            candidates.append((clause, label, "fuzzy_topic", f"unconfirmed:{lk}"))
            matched_clause_ids.add(clause.id)
        elif lk_act in act_keys:
            candidates.append((clause, label, "fuzzy_topic", f"unconfirmed:{lk_act}"))
            matched_clause_ids.add(clause.id)
        elif change_catch and len(change_catch & lcw) >= 2:
            candidates.append((clause, label, "fuzzy_topic", "unconfirmed_catchwords:" + ",".join(sorted(change_catch & lcw))))
            matched_clause_ids.add(clause.id)

    # 3. Topic Fallback: Unanchored Clauses (Clauses with no matching label)
    # High-precision: requires at least 2 distinct overlapping keywords from _LEGAL_TERMS, or a change that
    # names a kind of clause ("confidentiality clauses") and a clause of that kind.
    legal_change_catch = {w for w in change_catch if w in _LEGAL_TERMS}
    change_topics = {legal_topic(w) for w in legal_change_catch}
    clause_types = clause_type_topics(f"{change.title or ''}\n{change.full_text or ''}")
    if len(legal_change_catch) >= 2 or clause_types:
        all_clauses = db.query(Clause).all()
        for clause in all_clauses:
            if clause.id in matched_clause_ids:
                continue
            doc_title = clause.document.title if clause.document else ""
            heading = (clause.heading or "").lower()
            own_words = f"{heading} {clause.text or ''}".lower()
            clause_content = f"{doc_title.lower()} {own_words}"
            overlap = [w for w in legal_change_catch if re.search(rf"\b{re.escape(w)}\b", clause_content)]
            topics = sorted(t for t in change_topics | clause_types if topic_pattern(t).search(clause_content))
            # A clause of the kind the change names: the topic is in its heading, or runs through its wording.
            of_the_kind = sorted(t for t in clause_types
                                 if topic_pattern(t).search(heading) or len(topic_pattern(t).findall(own_words)) >= 2)
            if len(overlap) >= 2:
                candidates.append((clause, None, "fuzzy_topic", "topic_catchwords:" + ",".join(sorted(overlap))))
                matched_clause_ids.add(clause.id)
            elif len(topics) >= 2:
                candidates.append((clause, None, "fuzzy_topic", "topic_catchwords:" + ",".join(topics)))
                matched_clause_ids.add(clause.id)
            elif of_the_kind:
                candidates.append((clause, None, "fuzzy_topic", "clause_type:" + ",".join(of_the_kind)))
                matched_clause_ids.add(clause.id)

    return candidates


# --------------------------------------------------------------------------- #
# Stage 2
# --------------------------------------------------------------------------- #
def _numbers(text: str) -> set[str]:
    return {m.group(0) for m in _NUM_RE.finditer(_CASE_REFERENCE_RE.sub(" ", text or ""))}


def _sentence_containing(text: str, token: str) -> str:
    for sent in re.split(r"(?<=[.!?])\s+", text or ""):
        if token in sent:
            return sent.strip()
    return ""


def _sentence_citing(text: str, label: Label) -> str:
    """The first sentence that cites the law the label is anchored to, else one that cites the same Act."""
    same_act = ""
    for sent in re.split(r"(?<=[.!?])\s+|\n+", text or ""):
        keys = {c.normalized_key for c in extract_citations(sent)}
        if label.normalized_key in keys:
            return sent.strip()
        if not same_act and act_level_key(label.normalized_key) in {act_level_key(k) for k in keys}:
            same_act = sent.strip()
    return same_act


def _diff_assess(label: Label | None, change: RegulatoryChange, match_type: str = "exact_citation", clause: Clause | None = None) -> dict:
    baseline = (label.baseline_text or "").strip() if label else ""
    new = (change.full_text or "").strip()

    if label is None:
        # Unanchored clause topic match: find verbatim sentence from change text
        excerpt = ""
        if change.catchwords:
            for cw in change.catchwords:
                excerpt = _sentence_containing(new, cw)
                if excerpt:
                    break
        if not excerpt:
            excerpt = (ruling_summary(change) or new[:300])

        clause_name = f"'{clause.heading}'" if (clause and clause.heading) else "this clause"
        return {
            "material": None,  # Calibrated Restraint: uncertain -> route to partner review
            "severity": "low",
            "reasoning": (
                f"The change touches the same subject as {clause_name}, which isn't anchored to any law yet. "
                "A lawyer should check whether it applies, and anchor the clause if it does."
            ),
            "changed_excerpt": excerpt,
            "suggested_action": "Read the clause in the Document Library and anchor it to the law it relies on.",
            "proposed_redline": "",
            "method": "diff",
        }

    # Without an LLM we don't assert materiality on a weak (fuzzy) signal — we
    # route it to a human. Numeric materiality is only trusted on exact hits.
    if match_type.startswith("fuzzy"):
        excerpt = ""
        if change.catchwords:
            for cw in change.catchwords:
                excerpt = _sentence_containing(new, cw)
                if excerpt:
                    break
        if not excerpt:
            excerpt = (ruling_summary(change) or new[:300])

        return {
            "material": None,
            "severity": "low",
            "reasoning": ("The change amends the Act this clause relies on, but a different or broader "
                          "provision. A lawyer should confirm whether it matters here."),
            "changed_excerpt": excerpt,
            "suggested_action": "Confirm whether this change affects the clause.",
            "proposed_redline": "",
            "method": "diff",
        }

    if change.source == "judgment" or label.citation_type == "case":
        # A ruling's figures are the facts of its own case (sums claimed, costs, dates), not amendments, so comparing
        # figures can't show that the law changed. Only someone reading the ruling can say.
        relied_on = "case" if label.citation_type == "case" else "provision"
        return {
            "material": None,
            "severity": "low",
            "reasoning": (f"This refers to the {relied_on} the clause relies on. That alone doesn't show the law has "
                          "changed, so a lawyer should read how the court dealt with it."),
            "changed_excerpt": _sentence_citing(change.raw_text, label) or ruling_summary(change) or new[:300],
            "suggested_action": f"Read what the ruling says about the {relied_on}, then decide whether the clause still holds.",
            "proposed_redline": "",
            "method": "diff",
        }

    if not baseline:
        return {
            "material": None,  # uncertain -> route to human (calibration)
            "severity": "low",
            "reasoning": ("The clause cites a provision this change touches, but the wording of the law "
                          "when the clause was drafted wasn't recorded, so a lawyer needs to compare them."),
            "changed_excerpt": (ruling_summary(change) or new[:300]),
            "suggested_action": "Compare the amended provision with the clause.",
            "proposed_redline": "",
            "method": "diff",
        }

    base_nums, new_nums = _numbers(baseline), _numbers(new)
    added, removed = new_nums - base_nums, base_nums - new_nums
    if added or removed:
        # Quote the sentence with the new figure, not one that merely shares a digit with a date or an Act's year.
        diff = (_figures(new) - _figures(baseline)) or added or removed
        pref = sorted(t for t in diff if "%" in t or "$" in t)
        token = (pref or sorted(diff))[0]
        excerpt = _sentence_containing(new, token) or token
        money_or_pct = any(("%" in t or "$" in t) for t in (added | removed))
        return {
            "material": True,
            "severity": "high" if money_or_pct else "medium",
            "reasoning": _figures_reasoning(clause.text if clause else "", baseline, new, added, removed),
            "changed_excerpt": excerpt,
            "suggested_action": "Update the clause to the new figure, then confirm its anchor again.",
            "proposed_redline": "",
            "method": "diff",
        }

    if baseline != new:
        return {
            "material": None,
            "severity": "low",
            "reasoning": ("The wording of the provision changed, but no figure did. A lawyer should "
                          "confirm whether the new wording affects this clause."),
            "changed_excerpt": new[:300],
            "suggested_action": "Read the reworded provision against the clause.",
            "proposed_redline": "",
            "method": "diff",
        }

    return {
        "material": False,
        "severity": "none",
        "reasoning": "The provision reads the same as when the clause was drafted.",
        "changed_excerpt": "",
        "suggested_action": "No action needed.",
        "proposed_redline": "",
        "method": "diff",
    }


def _figures(text: str) -> set[str]:
    """The amounts, rates and counts in a text, leaving out dates, years and section numbers."""
    text = _NOT_A_FIGURE_RE.sub(" ", _CASE_REFERENCE_RE.sub(" ", text or ""))
    return {m.group(0) for m in _FIGURE_RE.finditer(text)}


def _figures_reasoning(clause_text: str, baseline: str, new: str,
                       added: set[str], removed: set[str]) -> str:
    """The figure the clause relies on and the figure the change brings in, in plain words."""
    def pick(tokens: set[str]) -> list[str]:
        money_or_pct = sorted(t for t in tokens if "%" in t or "$" in t)
        return money_or_pct or sorted(tokens)

    def words(tokens: list[str]) -> str:
        return tokens[0] if len(tokens) == 1 else ", ".join(tokens[:-1]) + " and " + tokens[-1]

    base_figs, new_figs = _figures(baseline), _figures(new)
    # What the clause relies on: the baseline's figures that the clause itself states, else all of them.
    relied_on = pick((_figures(clause_text) & base_figs) or base_figs)
    brought_in = pick(new_figs - base_figs)
    if brought_in:
        before = f"The clause relies on {words(relied_on)}" if relied_on else "The clause relies on a figure in this provision"
        return f"{before}; the change brings in {words(brought_in)}."
    gone = pick(base_figs - new_figs)
    if gone:
        return f"The clause relies on {words(gone)}, which no longer appears in the changed provision."
    # Only a date, a year or a section number differs.
    return "A date or reference in the provision changed; compare the new wording with the clause."


# Link types in the knowledge graph, in words.
_RELATION_WORDS = {
    "DEPENDS_ON_DEFINITION": "a definition",
    "CROSS_REFERENCES": "a cross-reference",
    "MODIFIES": "an amending provision",
    "OVERRULED_BY": "an overruling decision",
    "DISTINGUISHED_BY": "a distinguishing decision",
}


def assess_materiality(clause: Clause, label: Label | None, change: RegulatoryChange,
                       match_type: str = "exact_citation", engine: str = "auto") -> dict:
    client = get_client("tool3") if engine in ("auto", "llm") else None
    if client is not None and label is not None:
        citation = f"{label.instrument} {label.provision} {label.neutral_citation}".strip()
        user = tool3_user(
            clause_text=clause.text,
            reliance_note=label.reliance_note,
            baseline_text=label.baseline_text,
            change_text=change.full_text,
            citation=citation,
        )
        try:
            data = client.chat_json(get_system_prompt("tool3"), user)
            return {
                "material": data.get("material"),
                "severity": (data.get("severity") or "").lower() or "low",
                "reasoning": (data.get("reasoning") or "").strip(),
                "changed_excerpt": (data.get("changed_excerpt") or "").strip(),
                "suggested_action": (data.get("suggested_action") or "").strip(),
                "proposed_redline": (data.get("proposed_redline") or "").strip(),
                "method": "llm",
            }
        except LLMError:
            if engine == "llm":
                raise
            # auto -> fall back to deterministic diff
    return _diff_assess(label, change, match_type, clause=clause)


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def generate_redline(clause: Clause, label: Label | None, change: RegulatoryChange,
                     engine: str = "auto") -> str:
    """Draft a proposed redline (never auto-applied). LLM if configured."""
    client = get_client("tool3") if engine in ("auto", "llm") else None
    citation = ""
    if label:
        citation = " ".join(x for x in [label.instrument, label.provision, label.neutral_citation] if x).strip()
    if client is not None:
        try:
            data = client.chat_json(
                get_system_prompt("tool3"),
                redline_user(clause.text, ruling_summary(change) or change.title,
                             change.full_text[:1000], citation or "the cited law"),
            )
            redline = (data.get("proposed_redline") or "").strip()
            if redline:
                return redline
        except LLMError:
            pass
    # No model, no draft: an empty redline rather than a stub or a fabricated edit. The page then says the
    # wording has to be drafted by hand, and doesn't offer to approve a redline that doesn't exist.
    return ""


def scan_change(db: Session, change: RegulatoryChange, engine: str = "auto") -> list[Match]:
    """Run both stages for a change; (re)create Match rows. Idempotent per change.
    
    Includes:
      - Stage 1: Direct citation collision & Act-level overlap
      - Stage 1.5: Multi-hop Knowledge Graph ripple effects (definitions/case law)
      - Stage 2: Grounded materiality assessment
    """
    db.query(Match).filter(Match.change_id == change.id).delete()
    db.flush()

    from ..graph import build_graph, find_ripple_effects
    build_graph(db)

    matches: list[Match] = []
    direct_clause_ids: set[int] = set()

    for clause, label, match_type, key in stage1_candidates(db, change):
        direct_clause_ids.add(clause.id)
        verdict = assess_materiality(clause, label, change, match_type=match_type, engine=engine)
        m = Match(
            clause_id=clause.id,
            label_id=label.id if label else None,
            change_id=change.id,
            stage1_match_type=match_type,
            stage1_key=key,
            stage2_ran=True,
            material=verdict["material"],
            severity=verdict["severity"],
            reasoning=verdict["reasoning"],
            changed_excerpt=verdict["changed_excerpt"],
            suggested_action=verdict["suggested_action"],
            proposed_redline=verdict.get("proposed_redline", ""),
            verdict_method=verdict["method"],
            status="new",
        )
        db.add(m)
        matches.append(m)

    # --- Stage 1.5: Knowledge Graph Multi-Hop Ripple Effects ---
    ripple_effects = find_ripple_effects(change.normalized_keys or [], max_hops=3)
    for effect in ripple_effects:
        if effect.clause_id in direct_clause_ids:
            continue
        path_str = " → ".join(effect.path_rels) if effect.path_rels else "DEPENDENCY"
        m = Match(
            clause_id=effect.clause_id,
            label_id=None,
            change_id=change.id,
            stage1_match_type="graph_ripple",
            stage1_key=f"ripple:{path_str}",
            stage2_ran=False,  # Indirect dependencies always require human review
            material=None,      # Calibration: uncertain -> needs human verification
            severity="low",
            reasoning=(
                f"Affected indirectly: the clause relies on law that is linked to the changed provision through "
                f"{' and then '.join(_RELATION_WORDS.get(r, 'a linked provision') for r in effect.path_rels) or 'a linked provision'}"
                f" ({effect.hops} {'step' if effect.hops == 1 else 'steps'}). A lawyer should check whether the change "
                f"reaches this clause."
            ),
            changed_excerpt=ruling_summary(change) or "",
            suggested_action="Check whether the linked change affects the clause.",
            proposed_redline="",
            verdict_method="graph",
            status="new",
        )
        db.add(m)
        matches.append(m)

    db.commit()
    for m in matches:
        db.refresh(m)
    return matches
