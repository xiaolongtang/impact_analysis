from __future__ import annotations

from graphviz import Digraph

from app.neo4j.repositories import ImpactGraph
from app.i18n import t


def _fallback_svg(message: str) -> str:
    escaped = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="120">
  <rect width="100%" height="100%" fill="#f8f8f8" stroke="#ddd" />
  <text x="20" y="60" font-family="Arial" font-size="14" fill="#333">{escaped}</text>
</svg>"""


def render_svg(graph: ImpactGraph, lang: str | None = None) -> str:
    try:
        dot = Digraph("impact", format="svg")
        dot.attr(rankdir="LR", fontsize="10")

        start_id = graph.start_model_id
        for node in graph.nodes:
            attrs = {"shape": "box", "style": "rounded,filled", "fillcolor": "#ffffff"}
            if node.model_id == start_id:
                attrs["fillcolor"] = "#d6f5d6"
                attrs["penwidth"] = "2"
            label = f"{node.model_id}\n{node.name}"
            dot.node(node.model_id, label=label, **attrs)

        for edge in graph.edges:
            label = "directive" if edge.directive else ""
            color = "#d46b08" if edge.directive else "#666"
            dot.edge(edge.source, edge.target, label=label, color=color)

        svg_bytes = dot.pipe()
        return svg_bytes.decode("utf-8")
    except Exception as exc:  # pragma: no cover - depends on external graphviz binary
        return _fallback_svg(t(lang, "graphviz.failed", error=exc))
