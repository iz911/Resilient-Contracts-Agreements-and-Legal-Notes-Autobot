"""Multi-hop traversal to find indirect ('ripple effect') impacts.

Traverses the graph starting from changed normalized keys up to `max_hops`
edges to identify clauses with indirect statutory or judicial dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass

from .builder import get_graph


@dataclass
class RippleEffect:
    """A clause identified via multi-hop graph traversal."""
    clause_id: int
    clause_ref: str
    document_id: int
    path: list[str]        # Node IDs along traversal path
    hops: int              # Number of hops
    path_rels: list[str]   # Edge relationship types traversed
    confidence: float      # Decays per hop (1.0 * 0.7^hops)


def find_ripple_effects(
    changed_keys: list[str],
    max_hops: int = 3,
    decay_factor: float = 0.7,
) -> list[RippleEffect]:
    """Find clauses indirectly affected by the changed provisions."""
    gm = get_graph()
    G = gm.G
    if G.number_of_nodes() == 0:
        return []

    effects: dict[int, RippleEffect] = {}

    for start_key in changed_keys:
        if start_key not in G:
            continue

        visited: set[str] = {start_key}
        frontier: list[tuple[str, list[str], list[str], int]] = [
            (start_key, [start_key], [], 0)
        ]

        while frontier:
            current, path, rels, hops = frontier.pop(0)
            if hops >= max_hops:
                continue

            # Bidirectional neighbor lookup
            neighbors = set(G.successors(current)) | set(G.predecessors(current))
            for neighbor in neighbors:
                if neighbor in visited:
                    continue

                edge_data = G.get_edge_data(current, neighbor) or G.get_edge_data(neighbor, current) or {}
                rel = edge_data.get("rel", "CONNECTED_TO")
                if rel == "REFERRED_BY":
                    # Being cited is not an effect on the law: two cases cited in one judgment are not linked.
                    continue
                visited.add(neighbor)

                new_path = path + [neighbor]
                new_rels = rels + [rel]
                new_hops = hops + 1

                node_data = G.nodes.get(neighbor, {})

                if node_data.get("layer") == "clause":
                    clause_id = node_data.get("clause_id")
                    if clause_id:
                        conf = decay_factor ** new_hops
                        if clause_id not in effects or conf > effects[clause_id].confidence:
                            effects[clause_id] = RippleEffect(
                                clause_id=clause_id,
                                clause_ref=node_data.get("clause_ref", ""),
                                document_id=node_data.get("document_id", 0),
                                path=new_path,
                                hops=new_hops,
                                path_rels=new_rels,
                                confidence=conf,
                            )

                if node_data.get("layer") != "clause":
                    frontier.append((neighbor, new_path, new_rels, new_hops))

    return sorted(effects.values(), key=lambda e: -e.confidence)
