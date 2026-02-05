from __future__ import annotations

import json
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

from app.llm.ollama_client import OllamaClient
from app.i18n import t
from app.llm.prompts import get_summary_prompt
from app.neo4j.repositories import ImpactGraph


@dataclass
class SummaryResult:
    markdown: str
    stats: dict[str, Any]


def _build_hops(graph: ImpactGraph) -> dict[int, list[str]]:
    adjacency: dict[str, list[str]] = defaultdict(list)
    for edge in graph.edges:
        adjacency[edge.source].append(edge.target)

    visited = {graph.start_model_id}
    queue = deque([(graph.start_model_id, 0)])
    hops: dict[int, list[str]] = defaultdict(list)

    while queue:
        node, depth = queue.popleft()
        for neighbor in adjacency.get(node, []):
            if neighbor in visited:
                continue
            visited.add(neighbor)
            hops[depth + 1].append(neighbor)
            queue.append((neighbor, depth + 1))

    return hops


def build_summary_payload(graph: ImpactGraph) -> dict[str, Any]:
    hops = _build_hops(graph)
    directive_true = sum(1 for edge in graph.edges if edge.directive)
    directive_false = len(graph.edges) - directive_true

    return {
        "root_model_id": graph.start_model_id,
        "nodes": [node.__dict__ for node in graph.nodes],
        "edges": [
            {
                "from": edge.source,
                "to": edge.target,
                "directive": edge.directive,
                "transformation_id": edge.transformation_id,
            }
            for edge in graph.edges
        ],
        "stats": {
            "node_count": len(graph.nodes),
            "edge_count": len(graph.edges),
            "directive_true": directive_true,
            "directive_false": directive_false,
            "max_hop": max(hops.keys()) if hops else 0,
        },
        "downstream_by_hop": {str(k): v for k, v in hops.items()},
    }


def summarize_graph(graph: ImpactGraph, llm: OllamaClient | None, lang: str | None = None) -> SummaryResult:
    payload = build_summary_payload(graph)

    if llm is None:
        return SummaryResult(
            markdown=t(lang, "summary.no_llm"),
            stats=payload["stats"],
        )

    messages = [
        {"role": "system", "content": get_summary_prompt(lang)},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]

    try:
        response = llm.chat(messages)
        return SummaryResult(markdown=response.content.strip(), stats=payload["stats"])
    except Exception as exc:
        return SummaryResult(
            markdown=t(lang, "summary.llm_failed", error=exc),
            stats=payload["stats"],
        )
