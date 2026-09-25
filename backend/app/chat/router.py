"""Two-Stage Intent Router & Slot-Filling Parameter Extractor.

Supports 100% offline deterministic regex parsing as well as LLM-assisted
semantic extraction when an LLM is enabled.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Clause, Document, RegulatoryChange
from ..sources.fixtures_source import FixturesSource
from ..llm.client import get_client
from .faq_data import get_guide_content, search_guide_offline
from .schemas import (
    ChatMessage,
    ChatResponse,
    ParamField,
    ParamTableWidget,
)

ROUTER_SYSTEM_PROMPT = """You are Keystone's Conversational Intent Classifier.
Analyze the user's latest message and classify their intent into exactly ONE of the following categories:
1. "anchor_clause": User wants to tag, anchor, or label a contract clause with Singapore law (statute, regulation, or case).
2. "scan_regulatory": User wants to ingest or scan a legal gazette, circular, court judgment, or test fixture.
3. "run_triage": User wants to evaluate drift, check impact, or analyze ripple effects across templates.
4. "faq_guidance": User is asking a question about Keystone, how the system works, how to navigate the UI, or legal concepts.
5. "general_chat": Salutations or unrelated conversational text.

Respond ONLY with a JSON object:
{"intent": "<category>", "confidence": 0.0-1.0}"""

EXTRACTION_SYSTEM_PROMPT = """You are Keystone's Legal Parameter Slot-Filler.
Extract all parameters mentioned in the user's message.
CRITICAL RULES:
- If a parameter is NOT explicitly provided by the user, set it to null. NEVER invent or hallucinate section numbers or acts.
- Identify the target document title if mentioned.
- Identify clause reference (e.g., "5.3", "12.0") if mentioned.
- Identify statutory act or case name if mentioned.
- Identify provision/section (e.g., "s 16", "s 35") if mentioned.

Respond ONLY with a JSON object containing the extracted fields."""


def route_intent(
    message: str,
    action_context: Optional[str] = None,
    engine: str = "auto",
) -> Tuple[str, float]:
    """Classify the user intent using action_context, deterministic rules, or LLM."""
    # 1. Action context pill was clicked
    if action_context in ("anchor_clause", "scan_regulatory", "run_triage", "faq"):
        return ("faq_guidance" if action_context == "faq" else action_context), 1.0

    msg_lower = message.lower().strip()

    # 2. Deterministic keyword routing (100% offline fallback)
    if any(q in msg_lower for q in ["how do i", "what is", "where can i", "explain", "help", "guide", "who is", "faq", "why is", "tell me about"]):
        return "faq_guidance", 0.95

    if any(k in msg_lower for k in ["anchor", "label clause", "tag law", "contingency", "add label", "link contract"]):
        return "anchor_clause", 0.90

    if any(k in msg_lower for k in ["scan", "gazette", "circular", "mas circular", "mom circular", "court judgment", "judicial ruling", "fixture", "gst-2024", "pdpa"]):
        return "scan_regulatory", 0.90

    if any(k in msg_lower for k in ["triage", "ripple", "drift", "audit template", "check impact"]):
        return "run_triage", 0.90

    # 3. LLM semantic classification if enabled
    client = get_client("tool1") if engine != "deterministic" else None
    if client:
        try:
            data = client.chat_json(ROUTER_SYSTEM_PROMPT, message)
            intent = data.get("intent")
            if intent in ("anchor_clause", "scan_regulatory", "run_triage", "faq_guidance", "general_chat"):
                return intent, float(data.get("confidence", 0.8))
        except Exception:
            pass

    return "general_chat", 0.5


def extract_parameters_offline(intent: str, message: str, db: Session) -> Dict[str, Any]:
    """Regex & database dictionary matching for offline parameter slot-filling."""
    extracted: Dict[str, Any] = {}
    docs = db.query(Document).all()
    doc_titles = {d.id: d.title.lower() for d in docs}

    msg_lower = message.lower()

    # Match document title
    matched_doc_id = None
    for d_id, d_title in doc_titles.items():
        clean_title = re.sub(r"\(.*?\)", "", d_title).strip()
        if clean_title and clean_title in msg_lower:
            matched_doc_id = d_id
            break
        if d_title in msg_lower:
            matched_doc_id = d_id
            break
        # Match common abbreviations
        if "msa" in msg_lower and "master services" in d_title:
            matched_doc_id = d_id
            break
        if "employment" in msg_lower and "employment" in d_title:
            matched_doc_id = d_id
            break
    if matched_doc_id:
        extracted["document_id"] = matched_doc_id

    # Match clause reference (e.g. "clause 5.3", "5.3", "cl 12.0")
    clause_match = re.search(r"(?:clause|cl\.?|section|sec\.?)\s*([0-9]+(?:\.[0-9]+)?)", message, re.IGNORECASE)
    if clause_match:
        extracted["clause_ref"] = clause_match.group(1)

    # Match provision (e.g. "s 16", "section 35", "rule 4")
    prov_match = re.search(r"\b(?:s|sec|section|regulation|r)\.?\s*([0-9]+[a-zA-Z]*)", message, re.IGNORECASE)
    if prov_match:
        extracted["provision"] = f"s {prov_match.group(1)}"

    # Match common Singapore Acts
    acts = [
        ("goods and services tax act", "Goods and Services Tax Act 1993"),
        ("gst act", "Goods and Services Tax Act 1993"),
        ("employment act", "Employment Act 1968"),
        ("personal data protection act", "Personal Data Protection Act 2012"),
        ("pdpa", "Personal Data Protection Act 2012"),
        ("moneylenders act", "Moneylenders Act 2008"),
        ("retirement and re-employment act", "Retirement and Re-employment Act 1992"),
    ]
    for pattern, official_name in acts:
        if pattern in msg_lower:
            extracted["instrument"] = official_name
            extracted["citation_type"] = "statute"
            break

    # Match fixtures
    fixtures = ["gst-2024", "pdpa-penalties", "retirement-2026", "employment-partiv-2025", "moneylenders-unrelated"]
    for f in fixtures:
        if f in msg_lower or f.replace("-", " ") in msg_lower:
            extracted["fixture_id"] = f
            extracted["source"] = "fixture"
            break

    return extracted


def build_param_table(intent: str, extracted: Dict[str, Any], db: Session) -> ParamTableWidget:
    """Build the interactive slot-filling form table widget."""
    docs = db.query(Document).all()
    doc_options = [{"value": d.id, "label": d.title} for d in docs]
    fixture_list = FixturesSource().list()
    fixture_options = [
        {"value": f.get("fixture_id") or f.get("id"), "label": f"{f.get('fixture_id') or f.get('id')} — {f.get('title', '')}"}
        for f in fixture_list
    ]

    if intent == "anchor_clause":
        return ParamTableWidget(
            tool="anchor_clause",
            title="Anchor Contract to Singapore Law",
            description="Review the extracted parameters below. Fill in any missing fields before confirming.",
            fields=[
                ParamField(
                    key="document_id",
                    label="Contract Template",
                    value=extracted.get("document_id") or (docs[0].id if docs else None),
                    type="select",
                    options=doc_options,
                    required=True,
                    help_text="The contract template in your Library to link.",
                ),
                ParamField(
                    key="clause_ref",
                    label="Clause Reference",
                    value=extracted.get("clause_ref") or "",
                    type="text",
                    placeholder="e.g. 5.3 or 12.0",
                    required=True,
                    help_text="Exact clause reference in the agreement.",
                ),
                ParamField(
                    key="citation_type",
                    label="Citation Type",
                    value=extracted.get("citation_type") or "statute",
                    type="select",
                    options=[
                        {"value": "statute", "label": "Statute (Act of Parliament)"},
                        {"value": "subsidiary_legislation", "label": "Subsidiary Legislation (Regulations)"},
                        {"value": "case", "label": "Judicial Precedent (Case Law)"},
                    ],
                    required=True,
                ),
                ParamField(
                    key="instrument",
                    label="Legal Instrument / Act",
                    value=extracted.get("instrument") or "",
                    type="text",
                    placeholder="e.g. Goods and Services Tax Act 1993",
                    required=True,
                ),
                ParamField(
                    key="provision",
                    label="Provision / Section",
                    value=extracted.get("provision") or "",
                    type="text",
                    placeholder="e.g. s 16",
                    required=True,
                ),
                ParamField(
                    key="reliance_note",
                    label="Reliance Rationale",
                    value=extracted.get("reliance_note") or "",
                    type="textarea",
                    placeholder="Explain how and why this clause relies on the statutory provision...",
                    required=False,
                ),
                ParamField(
                    key="auto_generate",
                    label="Auto-Extract Candidates (Tool 1)",
                    value=False,
                    type="boolean",
                    help_text="Let Tool 1 inspect clause text to propose labels for review.",
                ),
            ],
            submit_label="Confirm & Link Law",
        )

    elif intent == "scan_regulatory":
        source_val = extracted.get("source") or ("fixture" if extracted.get("fixture_id") else "paste")
        return ParamTableWidget(
            tool="scan_regulatory",
            title="Scan Regulatory Radar",
            description="Configure the regulatory change source to ingest and evaluate.",
            fields=[
                ParamField(
                    key="source",
                    label="Change Source",
                    value=source_val,
                    type="select",
                    options=[
                        {"value": "fixture", "label": "Singapore Test Fixture"},
                        {"value": "paste", "label": "Pasted Gazette / Circular Text"},
                        {"value": "judgment", "label": "Judicial Ruling (Court Treatment)"},
                    ],
                    required=True,
                ),
                ParamField(
                    key="fixture_id",
                    label="Select Test Fixture",
                    value=extracted.get("fixture_id") or "gst-2024",
                    type="select",
                    options=fixture_options,
                    help_text="Pre-packaged Singapore gazette notifications.",
                ),
                ParamField(
                    key="title",
                    label="Notice Title",
                    value=extracted.get("title") or "Regulatory Update Notice",
                    type="text",
                    placeholder="e.g. Goods and Services Tax (Amendment) Act 2024",
                    required=True,
                ),
                ParamField(
                    key="text",
                    label="Gazette / Ruling Excerpt",
                    value=extracted.get("text") or "",
                    type="textarea",
                    placeholder="Paste the verbatim gazette notification sentence or court holding...",
                ),
                ParamField(
                    key="scan",
                    label="Run Impact Scan Immediately",
                    value=True,
                    type="boolean",
                    help_text="Automatically run 2-stage match and graph ripple traversal.",
                ),
            ],
            submit_label="Confirm & Ingest Notice",
        )

    else:  # run_triage
        return ParamTableWidget(
            tool="run_triage",
            title="Run Impact & Ripple Triage",
            description="Audit template drift and indirect graph ripples across your contract library.",
            fields=[
                ParamField(
                    key="fixture_id",
                    label="Regulatory Notice",
                    value=extracted.get("fixture_id") or "gst-2024",
                    type="select",
                    options=fixture_options,
                    required=True,
                ),
                ParamField(
                    key="engine",
                    label="Matching Engine",
                    value="auto",
                    type="select",
                    options=[
                        {"value": "auto", "label": "Auto (Deterministic Collision + Materiality Diff)"},
                        {"value": "deterministic", "label": "100% Offline Deterministic Rules"},
                    ],
                    required=True,
                ),
            ],
            submit_label="Execute Impact Audit",
        )


def process_chat_message(
    messages: List[ChatMessage],
    action_context: Optional[str] = None,
    engine: str = "auto",
    db: Session = None,
) -> ChatResponse:
    """Main dispatch for incoming chat messages."""
    latest_msg = messages[-1].content if messages else ""
    intent, confidence = route_intent(latest_msg, action_context, engine=engine)

    # 1. FAQ / Guidance Intent
    if intent == "faq_guidance":
        client = get_client("tool1") if engine != "deterministic" else None
        if client:
            guide_full = get_guide_content()
            faq_system = (
                "You are Keystone's Guide & Navigation Assistant.\n"
                "Answer the lawyer's question using ONLY the provided Keystone User Guide below.\n"
                "Keep responses concise, actionable, and cite UI tab names (💬 Assistant vs 🏛️ Workbench).\n\n"
                f"--- KEYSTONE_GUIDE.md ---\n{guide_full}"
            )
            try:
                reply = client.chat(faq_system, latest_msg)
                return ChatResponse(reply=reply, intent=intent)
            except Exception:
                pass
        # Offline FAQ fallback
        reply = search_guide_offline(latest_msg)
        return ChatResponse(reply=reply, intent=intent)

    # 2. Action Intents (Anchor, Scan, Triage)
    if intent in ("anchor_clause", "scan_regulatory", "run_triage"):
        extracted = extract_parameters_offline(intent, latest_msg, db)
        table_widget = build_param_table(intent, extracted, db)

        action_names = {
            "anchor_clause": "anchor a contract clause to Singapore law",
            "scan_regulatory": "scan an incoming legal gazette or judicial ruling",
            "run_triage": "audit regulatory drift and ripple effects across your contracts",
        }
        reply = (
            f"I have prepared the parameter form to **{action_names[intent]}**.\n\n"
            "Please review the extracted values below, fill in any blank fields, and click **Confirm & Execute**."
        )
        return ChatResponse(
            reply=reply,
            intent=intent,
            widget=table_widget.model_dump(),
        )

    # 3. General conversational chat
    return ChatResponse(
        reply=(
            "Hello! I am your Keystone Assistant.\n\n"
            "You can use the shortcut buttons above the input bar to:\n"
            "- 🏷️ **Anchor Contract to Law:** Link provisions to Singapore statutes and regulations.\n"
            "- 📡 **Scan Regulatory Radar:** Ingest gazettes, circulars, or court rulings.\n"
            "- ⚡ **Run Impact Triage:** Audit drift and detect graph ripples.\n"
            "- ❓ **Ask Keystone / Help:** Learn how the system works or where to find features in the Workbench.\n\n"
            "How can I assist you today?"
        ),
        intent="general_chat",
    )
