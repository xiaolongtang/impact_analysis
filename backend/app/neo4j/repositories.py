from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from neomodel import db


@dataclass
class DataModelCandidate:
    model_id: str
    field_name: str
    name: str


@dataclass
class GraphNode:
    model_id: str
    field_name: str
    name: str


@dataclass
class GraphEdge:
    source: str
    target: str
    directive: bool
    transformation_id: str


@dataclass
class ImpactGraph:
    start_model_id: str
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class Neo4jRepository:
    def get_candidates_by_field_name(self, field_name: str, limit: int) -> list[DataModelCandidate]:
        query = """
        MATCH (m:DataModel)
        WHERE toLower(m.field_name) = toLower($field_name)
        RETURN m.model_id AS model_id, m.field_name AS field_name, m.name AS name
        ORDER BY m.model_id
        LIMIT $limit
        """
        results, _ = db.cypher_query(query, {"field_name": field_name, "limit": limit})
        candidates: list[DataModelCandidate] = []
        for row in results:
            candidates.append(DataModelCandidate(model_id=row[0], field_name=row[1], name=row[2]))
        return candidates

    def get_downstream_graph(self, model_id: str, max_depth: int) -> ImpactGraph:
        query = """
        MATCH (start:DataModel {model_id: $model_id})
        CALL {
          WITH start
          MATCH p=(start)-[:TRANSFORMS_TO*1..$max_depth]->(n:DataModel)
          RETURN collect(p) AS paths
        }
        WITH start, paths
        UNWIND paths AS p
        UNWIND nodes(p) AS ns
        WITH start, collect(DISTINCT ns) AS nodes, paths
        UNWIND paths AS p
        UNWIND relationships(p) AS rs
        WITH start, nodes, collect(DISTINCT rs) AS rels
        RETURN
          start.model_id AS start_model_id,
          [n IN nodes | {model_id: n.model_id, field_name: n.field_name, name: n.name}] AS nodes,
          [r IN rels | {from: startNode(r).model_id, to: endNode(r).model_id, directive: r.directive, transformation_id: r.transformation_id}] AS edges;
        """
        safe_max_depth = max(1, int(max_depth))
        query = query.replace("$max_depth", str(safe_max_depth))
        results, _ = db.cypher_query(query, {"model_id": model_id})
        if not results:
            return ImpactGraph(start_model_id=model_id, nodes=[], edges=[])
        row = results[0]
        start_model_id = row[0]
        nodes = [GraphNode(**node) for node in row[1]]
        edges = [GraphEdge(source=edge["from"], target=edge["to"], directive=edge["directive"], transformation_id=edge["transformation_id"]) for edge in row[2]]
        if not any(node.model_id == start_model_id for node in nodes):
            start_query = """
            MATCH (m:DataModel {model_id: $model_id})
            RETURN m.model_id AS model_id, m.field_name AS field_name, m.name AS name
            """
            start_result, _ = db.cypher_query(start_query, {"model_id": model_id})
            if start_result:
                nodes.insert(0, GraphNode(model_id=start_result[0][0], field_name=start_result[0][1], name=start_result[0][2]))
        return ImpactGraph(start_model_id=start_model_id, nodes=nodes, edges=edges)

    def get_downstream_graph_json(self, model_id: str, max_depth: int) -> dict[str, Any]:
        impact_graph = self.get_downstream_graph(model_id, max_depth)
        return {
            "start_model_id": impact_graph.start_model_id,
            "nodes": [node.__dict__ for node in impact_graph.nodes],
            "edges": [
                {
                    "from": edge.source,
                    "to": edge.target,
                    "directive": edge.directive,
                    "transformation_id": edge.transformation_id,
                }
                for edge in impact_graph.edges
            ],
        }
