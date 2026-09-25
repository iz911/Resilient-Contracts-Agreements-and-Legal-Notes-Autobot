"""Export/import the knowledge graph as Markdown files with YAML frontmatter.

Enables law-as-code and version-controlled Git workflows.
"""
from __future__ import annotations

from pathlib import Path

from .builder import get_graph


def export_graph_to_md(output_dir: str | Path) -> int:
    """Export graph nodes as individual .md files with YAML frontmatter."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    gm = get_graph()
    count = 0

    for node_id, data in gm.G.nodes(data=True):
        layer = data.get("layer", "unknown")
        safe_name = node_id.replace(":", "_").replace("/", "_").replace("[", "").replace("]", "").replace(" ", "_")
        filepath = output / f"{safe_name}.md"

        lines = ["---"]
        lines.append(f"id: \"{node_id}\"")
        lines.append(f"layer: \"{layer}\"")
        for k, v in data.items():
            if k not in ("layer",):
                lines.append(f"{k}: \"{v}\"")

        successors = list(gm.G.successors(node_id))
        predecessors = list(gm.G.predecessors(node_id))

        if successors:
            lines.append("edges_out:")
            for s in successors:
                edge = gm.G.get_edge_data(node_id, s) or {}
                lines.append(f"  - target: \"{s}\"")
                lines.append(f"    rel: \"{edge.get('rel', 'CONNECTED')}\"")

        if predecessors:
            lines.append("edges_in:")
            for p in predecessors:
                edge = gm.G.get_edge_data(p, node_id) or {}
                lines.append(f"  - source: \"{p}\"")
                lines.append(f"    rel: \"{edge.get('rel', 'CONNECTED')}\"")

        lines.append("---")
        lines.append(f"# {node_id}")
        lines.append("")
        lines.append(f"Node in the Keystone Knowledge Graph ({layer} layer).")

        filepath.write_text("\n".join(lines), encoding="utf-8")
        count += 1

    return count
