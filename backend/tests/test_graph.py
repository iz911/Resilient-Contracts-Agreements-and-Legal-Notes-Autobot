import pytest
from app.db import SessionLocal, init_db
from app.seed import reset_and_seed
from app.models import GraphEdge
from app.graph import build_graph, find_ripple_effects, export_graph_to_md


def test_knowledge_graph_build():
    reset_and_seed()
    db = SessionLocal()
    try:
        gm = build_graph(db)
        stats = gm.get_stats()
        assert stats["nodes"] >= 20
        assert stats["clauses"] == 11
        assert stats["cases"] >= 1
    finally:
        db.close()


def test_multi_hop_ripple_effects():
    reset_and_seed()
    db = SessionLocal()
    try:
        # Add definitional link: s 35 depends on s 2
        db.add(
            GraphEdge(
                source_key="statute:employment-act:s35",
                target_key="statute:employment-act:s2",
                relation="DEPENDS_ON_DEFINITION",
                description="s 35 relies on definitions in s 2",
                confirmed=True,
            )
        )
        db.commit()

        # Rebuild graph
        build_graph(db)

        # When s 2 changes, traverse graph to find clauses
        effects = find_ripple_effects(["statute:employment-act:s2"], max_hops=3)
        assert len(effects) >= 1
        clause_refs = [e.clause_ref for e in effects]
        assert "3.1" in clause_refs  # Emp Agmt Clause 3.1 relies on s 35
    finally:
        db.close()
