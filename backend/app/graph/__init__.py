"""Knowledge graph package — in-memory legal dependency graph using NetworkX."""
from .builder import build_graph, get_graph, GraphManager
from .traversal import find_ripple_effects, RippleEffect
from .exporter import export_graph_to_md

__all__ = [
    "build_graph",
    "get_graph",
    "GraphManager",
    "find_ripple_effects",
    "RippleEffect",
    "export_graph_to_md",
]
