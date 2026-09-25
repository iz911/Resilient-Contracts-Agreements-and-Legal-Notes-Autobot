"""Pydantic schemas for Keystone Conversational Assistant."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    widget: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    action_context: Optional[str] = None  # e.g., "anchor_clause", "scan_regulatory", "run_triage", "faq"
    engine: Optional[str] = "auto"


class ParamField(BaseModel):
    key: str
    label: str
    value: Any = None
    type: Literal["text", "select", "textarea", "number", "boolean"] = "text"
    options: Optional[List[Dict[str, Any]]] = None  # [{"value": "statute", "label": "Statute"}, ...]
    required: bool = False
    placeholder: Optional[str] = None
    help_text: Optional[str] = None


class ParamTableWidget(BaseModel):
    type: Literal["param_table"] = "param_table"
    tool: str  # "anchor_clause" | "scan_regulatory" | "run_triage"
    title: str
    description: str
    fields: List[ParamField]
    submit_label: str = "Confirm & Execute"


class HandoffWidget(BaseModel):
    type: Literal["handoff"] = "handoff"
    doc_id: int
    doc_title: str
    clause_id: Optional[int] = None
    clause_ref: Optional[str] = None
    button_label: str = "Review in Workbench to Verify & Confirm 🔒"
    message: str = "Candidate labels created in unconfirmed state. Review and confirm in the Workbench."


class MatchAlertItem(BaseModel):
    id: int
    clause_ref: Optional[str] = None
    document_title: Optional[str] = None
    severity: str
    stage1_key: Optional[str] = None
    changed_excerpt: Optional[str] = None
    reasoning: Optional[str] = None


class MatchAlertsWidget(BaseModel):
    type: Literal["match_alerts"] = "match_alerts"
    change_title: str
    total_matches: int
    material_count: int
    alerts: List[MatchAlertItem]
    change_id: Optional[int] = None
    scan_result: Optional[Dict[str, Any]] = None
    # True when the change is a demo change, whose wording is written for the demo, not quoted from the gazette.
    illustrative: bool = False


class ChatResponse(BaseModel):
    reply: str
    intent: str
    widget: Optional[Dict[str, Any]] = None
    suggested_action: Optional[str] = None


class ExecuteActionRequest(BaseModel):
    tool: str
    parameters: Dict[str, Any]
