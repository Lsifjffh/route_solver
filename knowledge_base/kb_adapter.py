"""
Адаптер: превращает OWLKnowledgeBase в интерфейс старого KnowledgeBaseInterface.
Позволяет использовать новый код без переписывания решателя.
"""
from typing import List, Dict, Any

from models.graph import Graph, Vertex, Edge
from models.constraints import Constraint, ConstraintType, ConstraintOperator
from knowledge_base.kb_interface import KnowledgeBaseInterface
from knowledge_base.owl_kb import OWLKnowledgeBase


class OWLtoLegacyAdapter(KnowledgeBaseInterface):
    """Адаптер OWL БЗ к старому интерфейсу."""

    def __init__(self, owl_kb: OWLKnowledgeBase):
        self._owl = owl_kb
        self._graph_cache: Graph = None

    def load_graph(self) -> Graph:
        if self._graph_cache is not None:
            return self._graph_cache

        vertices_dict, edges_list = self._owl.load_graph_topology()
        graph = Graph()

        for vid, vdata in vertices_dict.items():
            graph.add_vertex(Vertex(
                id=vid, name=vdata["name"],
                x=vdata["x"], y=vdata["y"],
                attributes={}
            ))

        for edata in edges_list:
            graph.add_edge(Edge(
                id=edata["id"],
                from_vertex=edata["from"],
                to_vertex=edata["to"],
                base_weight=edata["base_weight"],
                attributes={
                    "surface": edata.get("surface"),
                    "max_weight": edata.get("max_weight"),
                    "is_toll": edata.get("is_toll", False),
                    "pedestrian_zone": edata.get("is_pedestrian_zone", False),
                }
            ))

        self._graph_cache = graph
        return graph

    def get_edge_attributes(self, edge_id: str) -> Dict[str, Any]:
        return self._owl.get_edge_attributes(edge_id)

    def find_edges_violating(self, constraint: Constraint) -> List[str]:
        """Найти рёбра, нарушающие жёсткое ограничение."""
        violating = []
        for eid in self._owl.get_edge_ids():
            attrs = self._owl.get_edge_attributes(eid)
            if constraint.is_violated(attrs):
                violating.append(eid)
        return violating

    def get_penalty(self, edge_id: str, constraint: Constraint) -> float:
        """
        Заглушка для обратной совместимости.
        В лексикографической оптимизации штрафы не используются.
        """
        return 0.0

    def get_edge_description(self, edge_id: str) -> str:
        attrs = self._owl.get_edge_attributes(edge_id)
        parts = [f"ребро {edge_id}: {attrs.get('from')} -> {attrs.get('to')}"]
        parts.append(f"длина={attrs.get('base_weight')}")
        if attrs.get("surface"):
            parts.append(f"покрытие={attrs['surface']}")
        if attrs.get("max_weight"):
            parts.append(f"макс. масса={attrs['max_weight']}т")
        if attrs.get("is_toll"):
            parts.append("платное")
        if attrs.get("pedestrian_zone"):
            parts.append("пешеходная зона")
        return ", ".join(parts)

    def vertex_exists(self, vertex_id: str) -> bool:
        return self._owl.vertex_exists(vertex_id)