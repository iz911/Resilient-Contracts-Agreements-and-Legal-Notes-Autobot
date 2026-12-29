"""Build the three-layer knowledge graph from the relational database.

Three layers:
  1. Statutory Layer (instruments, provisions)
  2. Judicial Layer (cases, treatments from citator)
  3. Firm Template Layer (clauses, labels)

Intra-statutory dependencies (e.g. s 35 depends on s 2 definitions):
  - Prioritizes manual annotations in `GraphEdge` table.
  - Enriches with citator treatments (e.g., OVERRULED_BY, DISTINGUISHED_BY).
  - Optional LLM-assisted suggestions when called on demand.
"""
from __future__ import annotations

from contextvars import ContextVar

import networkx as nx
from sqlalchemy.orm import Session

from ..citations import act_level_key, make_key
from ..citator import get_citator
from ..models import Clause, GraphEdge, Label


class GraphManager:
    """Holds the in-memory NetworkX graph and provides query methods."""

    def __init__(self):
        self.G: nx.DiGraph = nx.DiGraph()

    def build_from_db(self, db: Session) -> None:
        """Rebuild the graph from current database state."""
        self.G.clear()
        labels = db.query(Label).filter(Label.confirmed.is_(True)).all()

        for label in labels:
            clause = label.clause
            if not clause:
                continue

            # --- Layer 1 & 2: Create provision or case nodes ---
            prov_node_id = label.normalized_key
            is_case = (label.citation_type == "case")
            layer_name = "case" if is_case else "provision"

            self.G.add_node(
                prov_node_id,
                layer=layer_name,
                citation_type=label.citation_type,
                instrument=label.instrument,
                provision=label.provision,
                neutral_citation=label.neutral_citation,
            )

            # Add Act-level grouping node
            act_node_id = act_level_key(prov_node_id)
            if act_node_id != prov_node_id:
                self.G.add_node(act_node_id, layer="instrument", instrument=label.instrument)
                self.G.add_edge(prov_node_id, act_node_id, rel="PART_OF")

            # --- Layer 3: Create clause nodes ---
            clause_node_id = f"clause:{clause.id}"
            self.G.add_node(
                clause_node_id,
                layer="clause",
                clause_id=clause.id,
                clause_ref=clause.clause_ref,
                document_id=clause.document_id,
                heading=clause.heading,
            )

            edge_type = "INTERPRETED_BY" if is_case else "CONSTRAINED_BY"
            self.G.add_edge(
                clause_node_id,
                prov_node_id,
                rel=edge_type,
                label_id=label.id,
                reliance_note=label.reliance_note,
            )

        # --- Load manual & confirmed GraphEdge entries ---
        edges = db.query(GraphEdge).filter(GraphEdge.confirmed.is_(True)).all()
        for e in edges:
            if e.source_key not in self.G:
                self.G.add_node(e.source_key, layer="provision", key=e.source_key)
            if e.target_key not in self.G:
                self.G.add_node(e.target_key, layer="provision", key=e.target_key)
            self.G.add_edge(
                e.source_key,
                e.target_key,
                rel=e.relation,
                description=e.description,
                confidence=e.confidence,
                edge_id=e.id,
            )

        # --- Intra-instrument fallback edges ---
        self._add_intra_instrument_edges()

        # --- Enrich with case citator treatments ---
        self.enrich_with_citator()

    def _add_intra_instrument_edges(self) -> None:
        """Add weak SAME_INSTRUMENT edges between provisions of the same Act."""
        instrument_groups: dict[str, list[str]] = {}
        for node_id, data in self.G.nodes(data=True):
            if data.get("layer") == "provision":
                inst = data.get("instrument", "")
                if inst:
                    instrument_groups.setdefault(inst, []).append(node_id)

        for inst, nodes in instrument_groups.items():
            for i, n1 in enumerate(nodes):
                for n2 in nodes[i + 1:]:
                    if not self.G.has_edge(n1, n2):
                        self.G.add_edge(n1, n2, rel="SAME_INSTRUMENT", weight=0.3)
                    if not self.G.has_edge(n2, n1):
                        self.G.add_edge(n2, n1, rel="SAME_INSTRUMENT", weight=0.3)

    def enrich_with_citator(self) -> int:
        """Query case law citator for treatments of case nodes."""
        citator = get_citator()
        added = 0

        case_nodes = [
            (nid, data) for nid, data in self.G.nodes(data=True)
            if data.get("layer") == "case"
        ]

        for node_id, data in case_nodes:
            nc = data.get("neutral_citation", "")
            if not nc:
                continue
            try:
                treatments = citator.get_treatments(nc)
                for t in treatments:
                    citing_key = make_key("case", t.citing_case, neutral_citation=t.citing_case)
                    if citing_key not in self.G:
                        self.G.add_node(
                            citing_key,
                            layer="case",
                            neutral_citation=t.citing_case,
                        )
                    edge_rel = {
                        "followed": "FOLLOWED_BY",
                        "overruled": "OVERRULED_BY",
                        "distinguished": "DISTINGUISHED_BY",
                        "not_followed": "NOT_FOLLOWED_BY",
                        "referred": "REFERRED_BY",
                        "explained": "EXPLAINED_BY",
                    }.get(t.treatment.value, "REFERRED_BY")
                    if self.G.has_edge(citing_key, node_id):
                        continue  # a link a lawyer recorded says more than the citator's
                    self.G.add_edge(
                        citing_key,
                        node_id,
                        rel=edge_rel,
                        summary=t.summary,
                        date=t.date,
                    )
                    added += 1
            except Exception:
                continue
        return added

    def get_stats(self) -> dict:
        return {
            "nodes": self.G.number_of_nodes(),
            "edges": self.G.number_of_edges(),
            "clauses": len([n for n, d in self.G.nodes(data=True) if d.get("layer") == "clause"]),
            "provisions": len([n for n, d in self.G.nodes(data=True) if d.get("layer") == "provision"]),
            "cases": len([n for n, d in self.G.nodes(data=True) if d.get("layer") == "case"]),
        }


# One graph per request, never shared. A single module-level graph rebuilt on every request let two
# requests running at once (FastAPI runs these endpoints on a thread pool) read each other's half-built
# graph, and on a shared server one user's clauses could appear in another's results.
_current: ContextVar[GraphManager | None] = ContextVar("keystone_graph", default=None)


def build_graph(db: Session) -> GraphManager:
    """Build a fresh graph from the database and make it this request's current graph."""
    manager = GraphManager()
    manager.build_from_db(db)
    _current.set(manager)
    return manager


def get_graph() -> GraphManager:
    """The graph built earlier in this request (an empty one if none was built)."""
    manager = _current.get()
    if manager is None:
        manager = GraphManager()
        _current.set(manager)
    return manager
