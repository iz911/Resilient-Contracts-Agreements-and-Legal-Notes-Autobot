"""FastAPI endpoints for Keystone Conversational Assistant."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..chat.executor import execute_chat_action
from ..chat.faq_data import get_guide_content, parse_guide_sections
from ..chat.router import process_chat_message
from ..chat.schemas import (
    ChatRequest,
    ChatResponse,
    ExecuteActionRequest,
)
from ..db import get_db

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/message", response_model=ChatResponse)
def handle_message(req: ChatRequest, db: Session = Depends(get_db)):
    """Process a conversational message from the user, routing intent and slot-filling."""
    try:
        return process_chat_message(
            messages=req.messages,
            action_context=req.action_context,
            engine=req.engine or "auto",
            db=db,
        )
    except Exception as e:
        raise HTTPException(500, f"Error processing chat message: {e}") from e


@router.post("/execute-action")
def execute_action(req: ExecuteActionRequest, db: Session = Depends(get_db)):
    """Execute a tool action confirmed via the interactive in-chat parameter table."""
    try:
        return execute_chat_action(req.tool, req.parameters, db)
    except Exception as e:
        raise HTTPException(500, f"Error executing chat action '{req.tool}': {e}") from e


@router.get("/faq")
def get_faq():
    """Return raw user guide content and parsed topic sections."""
    return {
        "raw_guide": get_guide_content(),
        "sections": parse_guide_sections(),
    }
