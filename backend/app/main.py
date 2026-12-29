"""Keystone API — FastAPI app entrypoint.

Run from the backend/ directory:
    uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .citator import get_citator
from .config import BACKEND_DIR, get_settings, llm_config_for
from .db import get_db, init_db
from .routers import changes, chat_router, graph_router, library, matches

settings = get_settings()
app = FastAPI(title=f"{settings.app_name} API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app_base_url, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(library.router)
app.include_router(changes.router)
app.include_router(matches.router)
app.include_router(graph_router.router)
app.include_router(chat_router.router)


def _llm_status(role: str) -> dict:
    cfg = llm_config_for(role)
    return {"enabled": cfg.enabled, "model": cfg.model or None, "base_url": cfg.base_url}


@app.get("/api/status")
def status():
    from sqlalchemy import func

    from .models import Clause, Document, Label, Match, RegulatoryChange

    db = next(get_db())
    try:
        counts = {
            "documents": db.query(func.count(Document.id)).scalar(),
            "clauses": db.query(func.count(Clause.id)).scalar(),
            "labels": db.query(func.count(Label.id)).scalar(),
            "changes": db.query(func.count(RegulatoryChange.id)).scalar(),
            "matches": db.query(func.count(Match.id)).scalar(),
        }
    finally:
        db.close()

    t1_status = _llm_status("tool1")
    t2_status = _llm_status("tool2")
    t3_status = _llm_status("tool3")

    has_external_llm = any(
        st["enabled"] and "localhost" not in (st["base_url"] or "") and "127.0.0.1" not in (st["base_url"] or "")
        for st in [t1_status, t2_status, t3_status]
    )

    # The citator actually in use: OpenCourt without a key falls back to the offline one.
    citator = get_citator()

    return {
        "app": settings.app_name,
        "mode": settings.app_mode,
        "llm": {
            "tool1": t1_status,
            "tool2": t2_status,
            "tool3": t3_status,
        },
        "citator": {"provider": citator.name, "error": getattr(citator, "last_error", "") or None},
        "data_sovereignty": {
            "external_calls": has_external_llm or citator.name != "mock",
            "local_only": not has_external_llm and citator.name == "mock",
        },
        "email_mode": settings.email_mode,
        "counts": counts,
    }


@app.get("/api/mode")
def get_mode():
    """Return current application mode and tutorial state."""
    from .tutorial import get_tutorial_state
    return {
        "mode": settings.app_mode,
        "tutorial": get_tutorial_state() if settings.app_mode == "tutorial" else None,
    }


@app.post("/api/mode")
def set_mode(body: dict):
    """Switch between tutorial and workspace mode."""
    from fastapi import HTTPException
    new_mode = body.get("mode", "tutorial")
    if new_mode not in ("tutorial", "workspace"):
        raise HTTPException(400, "Mode must be 'tutorial' or 'workspace'.")
    settings.app_mode = new_mode
    if new_mode == "tutorial":
        from .seed import seed_if_empty
        seed_if_empty()
    from .tutorial import get_tutorial_state
    return {
        "mode": new_mode,
        "tutorial": get_tutorial_state() if new_mode == "tutorial" else None,
    }


@app.on_event("startup")
def _startup():
    init_db()
    if settings.app_mode == "tutorial":
        from .seed import seed_if_empty
        seed_if_empty()


# --- Serve the built frontend (frontend/dist) if present -------------------- #
_DIST = BACKEND_DIR.parent / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/")
    def _index():
        return FileResponse(_DIST / "index.html")
