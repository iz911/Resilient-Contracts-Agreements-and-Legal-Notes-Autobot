"""Execution engine for confirmed actions from the interactive chat parameter table."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from ..citations import make_key
from ..models import Clause, Document, Label, Match, RegulatoryChange
from ..schemas import change_dict, clause_dict, match_dict
from ..sources.base import RawChange
from ..sources.fixtures_source import FixturesSource
from ..tools.tool1_labeler import propose_labels
from ..tools.tool2_scanner import ingest_change
from ..tools.tool2_judicial_watch import ingest_judgment
from ..tools.tool3_comparator import scan_change
from .schemas import HandoffWidget, MatchAlertItem, MatchAlertsWidget


def execute_chat_action(tool: str, params: Dict[str, Any], db: Session) -> Dict[str, Any]:
    """Dispatch action confirmed in chat form table."""
    if tool == "anchor_clause":
        return _execute_anchor_clause(params, db)
    elif tool in ("scan_regulatory", "run_triage"):
        return _execute_scan_or_triage(params, db)
    else:
        return {
            "reply": f"Unknown tool action '{tool}'.",
            "widget": None,
        }


def _execute_anchor_clause(params: Dict[str, Any], db: Session) -> Dict[str, Any]:
    """Execute Tool 1 Clause-to-Law Anchor with unconfirmed status & Workbench handoff."""
    doc_id = int(params.get("document_id") or 2)
    doc = db.get(Document, doc_id)
    if not doc:
        return {"reply": f"Error: Document ID {doc_id} not found in library.", "widget": None}

    clause_ref = str(params.get("clause_ref") or "").strip()
    target_clause = None

    # Find clause matching clause_ref in this document
    if clause_ref:
        for c in doc.clauses:
            if c.clause_ref.lower() == clause_ref.lower() or clause_ref.lower() in c.clause_ref.lower():
                target_clause = c
                break

    # Fallback to first clause if not matched
    if not target_clause:
        target_clause = doc.clauses[0] if doc.clauses else None

    if not target_clause:
        return {"reply": f"Error: No clauses found in '{doc.title}'.", "widget": None}

    auto_gen = bool(params.get("auto_generate", False))

    if auto_gen:
        result = propose_labels(target_clause.text, target_clause.heading, engine="auto")
        proposals = result.get("proposals", [])
        if not proposals:
            return {
                "reply": f"Tool 1 inspected Clause {target_clause.clause_ref} of **{doc.title}** but did not find clear statutory citations to auto-generate. You can add one manually.",
                "widget": None,
            }

        created = []
        for p in proposals:
            lbl = Label(
                clause_id=target_clause.id,
                citation_type=p["citation_type"],
                instrument=p["instrument"],
                provision=p["provision"],
                neutral_citation=p["neutral_citation"],
                normalized_key=p["normalized_key"],
                reliance_note=p["reliance_note"],
                catchwords=p["catchwords"],
                method=p["method"],
                confidence=p["confidence"],
                confirmed=False,  # Principle A: Always unconfirmed for human review
            )
            db.add(lbl)
            created.append(lbl)
        db.commit()

        handoff = HandoffWidget(
            doc_id=doc.id,
            doc_title=doc.title,
            clause_id=target_clause.id,
            clause_ref=target_clause.clause_ref,
            button_label="Review in Workbench to Verify & Confirm 🔒",
            message=f"Generated {len(created)} candidate label(s) for Clause {target_clause.clause_ref}. In accordance with professional standards, they are in unconfirmed state.",
        )

        return {
            "reply": (
                f"✅ **Auto-Generated {len(created)} Candidate Label(s)** for Clause {target_clause.clause_ref} ({target_clause.heading or 'General'}).\n\n"
                f"- **Instrument:** {created[0].instrument}\n"
                f"- **Provision:** {created[0].provision}\n"
                f"- **Key:** `{created[0].normalized_key}`\n\n"
                "**Action Required:** Per professional ethics, automatic labels are saved as unconfirmed (`confirmed = False`). Please review and verify them in the Workbench."
            ),
            "widget": handoff.model_dump(),
        }

    else:
        # Manual label creation
        citation_type = params.get("citation_type") or "statute"
        instrument = params.get("instrument") or "Singapore Act"
        provision = params.get("provision") or "s 1"
        reliance_note = params.get("reliance_note") or ""
        norm_key = make_key(citation_type, instrument, provision)

        lbl = Label(
            clause_id=target_clause.id,
            citation_type=citation_type,
            instrument=instrument,
            provision=provision,
            normalized_key=norm_key,
            reliance_note=reliance_note,
            # The law's wording isn't known here. Recording the clause's own text as the baseline would make a
            # later check compare the change against the clause rather than the law, so leave it empty: the
            # comparator then asks a lawyer to compare the amended provision with the clause.
            baseline_text=str(params.get("baseline_text") or "").strip(),
            method="chat_assisted",
            confidence=1.0,
            confirmed=False,  # Unconfirmed until partner reviews in workbench
        )
        db.add(lbl)
        db.commit()

        handoff = HandoffWidget(
            doc_id=doc.id,
            doc_title=doc.title,
            clause_id=target_clause.id,
            clause_ref=target_clause.clause_ref,
            button_label="Review in Workbench to Verify & Confirm 🔒",
            message=f"Anchored Clause {target_clause.clause_ref} to {instrument} ({provision}).",
        )

        return {
            "reply": (
                f"✅ **Successfully Anchored Clause {target_clause.clause_ref}** to **{instrument}** (`{provision}`).\n\n"
                f"- **Deterministic Key:** `{norm_key}`\n"
                f"- **Status:** `unconfirmed` (Human sign-off required)\n\n"
                "Use the button below to inspect and confirm in the Workbench:"
            ),
            "widget": handoff.model_dump(),
        }


def _execute_scan_or_triage(params: Dict[str, Any], db: Session) -> Dict[str, Any]:
    """Execute Tool 2 Gazette Ingestion + Tool 3 Triage Scan."""
    source = params.get("source") or "fixture"
    fixture_id = params.get("fixture_id") or "gst-2024"
    title = params.get("title") or "Regulatory Notice"
    text = params.get("text") or ""
    engine = params.get("engine") or "auto"

    raw: Optional[RawChange] = None
    if source == "fixture" or (not text and fixture_id):
        raws = FixturesSource().fetch(fixture_id=fixture_id)
        if raws:
            raw = raws[0]
        else:
            return {"reply": f"Error: Test fixture '{fixture_id}' not found.", "widget": None}
    elif source == "judgment":
        raw = RawChange(
            source="judgment",
            source_ref=title,
            title=title,
            raw_text=text or "Judicial Ruling",
        )
    else:  # paste
        raw = RawChange(
            source="paste",
            source_ref="(pasted via chat)",
            title=title,
            raw_text=text or "Statutory Notice",
        )

    # Ingest change
    if raw.source == "judgment":
        change = ingest_judgment(db, raw)
    else:
        change = ingest_change(db, raw, engine=engine)

    # Run scan
    matches = scan_change(db, change, engine=engine)
    material_matches = [m for m in matches if m.material is not False]

    alert_items = []
    for m in matches:
        clause = db.get(Clause, m.clause_id)
        doc = db.get(Document, clause.document_id) if clause else None
        alert_items.append(
            MatchAlertItem(
                id=m.id,
                clause_ref=clause.clause_ref if clause else "Unknown",
                document_title=doc.title if doc else "Document",
                severity=m.severity,
                stage1_key=m.stage1_key,
                changed_excerpt=m.changed_excerpt,
                reasoning=m.reasoning,
            )
        )

    scan_res_dict = {
        "change": change_dict(change),
        "matches": [match_dict(m) for m in matches],
        "affected_clause_ids": sorted({m.clause_id for m in matches if m.material is not False}),
        "matched_clause_ids": sorted({m.clause_id for m in matches}),
    }

    widget = MatchAlertsWidget(
        change_title=change.title,
        total_matches=len(matches),
        material_count=len(material_matches),
        alerts=alert_items,
        change_id=change.id,
        scan_result=scan_res_dict,
        illustrative=change.source == "fixture",
    )

    quoted = ("the illustrative wording of the demo change" if change.source == "fixture"
              else "the wording of the change")

    if matches:
        highest_severity = "high" if any(m.severity == "high" for m in matches) else "medium"
        reply = (
            f"⚡ **Regulatory Radar Ingestion Complete:** `{change.title}`\n\n"
            f"- **Collisions Detected:** {len(matches)} clause(s) impacted ({len(material_matches)} material)\n"
            f"- **Highest Severity:** `{highest_severity.upper()}`\n\n"
            f"Below are the grounded alerts. Each alert quotes {quoted} that triggered it."
        )
    else:
        reply = (
            f"✅ **Regulatory Radar Scan Complete:** `{change.title}`\n\n"
            "Zero collisions detected across your firm's confirmed contract library. No templates are impacted."
        )

    return {
        "reply": reply,
        "widget": widget.model_dump(),
    }
