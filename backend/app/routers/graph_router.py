"""Knowledge graph endpoints — inspection, manual edge annotations, LLM assists, export."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..graph import build_graph, export_graph_to_md, get_graph
from ..models import GraphEdge

router = APIRouter(prefix="/api/graph", tags=["graph"])


class EdgeCreate(BaseModel):
    source_key: str
    target_key: str
    relation: str = "DEPENDS_ON_DEFINITION"
    description: str = ""
    confirmed: bool = True


class EdgeSuggestRequest(BaseModel):
    instrument: str
    provisions: list[str] = []


@router.get("/stats")
def graph_stats(db: Session = Depends(get_db)):
    """Return live node and edge counts in the knowledge graph."""
    gm = build_graph(db)
    return gm.get_stats()


@router.get("/neighbors/{node_id:path}")
def graph_neighbors(node_id: str, db: Session = Depends(get_db)):
    """Get all outgoing and incoming connections for a specific node."""
    gm = build_graph(db)
    G = gm.G
    if node_id not in G:
        raise HTTPException(404, f"Node '{node_id}' not found in graph.")

    neighbors = []
    for n in set(G.successors(node_id)) | set(G.predecessors(node_id)):
        edge_out = G.get_edge_data(node_id, n) or {}
        edge_in = G.get_edge_data(n, node_id) or {}
        neighbors.append({
            "id": n,
            "data": dict(G.nodes[n]),
            "rel_out": edge_out.get("rel"),
            "rel_in": edge_in.get("rel"),
            "description": edge_out.get("description") or edge_in.get("description", ""),
        })
    return {
        "node": node_id,
        "data": dict(G.nodes[node_id]),
        "neighbors": neighbors,
    }


@router.get("/edges")
def list_edges(db: Session = Depends(get_db)):
    """List all manually or LLM-annotated dependency edges."""
    edges = db.query(GraphEdge).order_by(GraphEdge.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "source_key": e.source_key,
            "target_key": e.target_key,
            "relation": e.relation,
            "description": e.description,
            "created_by": e.created_by,
            "confirmed": e.confirmed,
            "created_at": e.created_at.isoformat() if e.created_at else "",
        }
        for e in edges
    ]


@router.post("/edges")
def add_edge(body: EdgeCreate, db: Session = Depends(get_db)):
    """Add a manual dependency edge (Priority: lawyer annotation)."""
    edge = GraphEdge(
        source_key=body.source_key,
        target_key=body.target_key,
        relation=body.relation,
        description=body.description,
        created_by="manual",
        confidence=1.0,
        confirmed=body.confirmed,
    )
    db.add(edge)
    db.commit()
    db.refresh(edge)
    build_graph(db)
    return {
        "id": edge.id,
        "source_key": edge.source_key,
        "target_key": edge.target_key,
        "relation": edge.relation,
        "description": edge.description,
        "confirmed": edge.confirmed,
    }


@router.delete("/edges/{edge_id}")
def delete_edge(edge_id: int, db: Session = Depends(get_db)):
    """Delete an annotated edge."""
    edge = db.get(GraphEdge, edge_id)
    if not edge:
        raise HTTPException(404, "Edge not found")
    db.delete(edge)
    db.commit()
    build_graph(db)
    return {"ok": True}


@router.post("/edges/{edge_id}/confirm")
def confirm_edge(edge_id: int, db: Session = Depends(get_db)):
    """Confirm an LLM-suggested dependency edge."""
    edge = db.get(GraphEdge, edge_id)
    if not edge:
        raise HTTPException(404, "Edge not found")
    edge.confirmed = True
    db.commit()
    build_graph(db)
    return {"ok": True, "id": edge.id}


@router.post("/edges/suggest")
def suggest_edges(body: EdgeSuggestRequest, db: Session = Depends(get_db)):
    """On-demand LLM assist button to suggest definitional dependencies.
    
    Proposals remain UNCONFIRMED until explicitly accepted by the user.
    """
    from ..llm.client import get_client
    client = get_client("tool1")
    if not client:
        # Deterministic fallback: suggest common section 2 / interpretation linkages
        suggestions = []
        inst = body.instrument.lower().replace(" ", "-")
        for prov in body.provisions:
            if "s 2" not in prov.lower() and "definition" not in prov.lower():
                suggestions.append({
                    "source_key": f"statute:{inst}:{prov.strip().replace(' ', '')}",
                    "target_key": f"statute:{inst}:s2",
                    "relation": "DEPENDS_ON_DEFINITION",
                    "description": f"{prov} depends on definitions in Section 2 of {body.instrument}",
                    "confidence": 0.75,
                })
        return {"suggestions": suggestions, "engine": "deterministic"}

    system = (
        "You are an expert Singapore statutory drafting analyst. Given an Act and provisions, "
        "identify which provisions depend on definitional terms or cross-referenced sections. "
        "Return JSON with a list of suggestions."
    )
    user_prompt = (
        f"Act: {body.instrument}\n"
        f"Provisions: {', '.join(body.provisions)}\n\n"
        "Return format:\n"
        '{"suggestions": [{"source_key": "statute:act:sX", "target_key": "statute:act:sY", '
        '"relation": "DEPENDS_ON_DEFINITION", "description": "reason", "confidence": 0.8}]}'
    )
    try:
        data = client.chat_json(system, user_prompt)
        return {"suggestions": data.get("suggestions", []), "engine": "llm"}
    except Exception as e:
        return {"suggestions": [], "error": str(e), "engine": "error"}


@router.post("/export")
def export_graph(db: Session = Depends(get_db)):
    """Export the graph as Markdown law-as-code files."""
    build_graph(db)
    from pathlib import Path
    from ..config import BACKEND_DIR
    export_dir = BACKEND_DIR / "data" / "graph_export"
    count = export_graph_to_md(export_dir)
    return {"exported_files": count, "directory": str(export_dir)}
