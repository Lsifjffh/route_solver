"""
Реализация базы знаний на основе OWL онтологии через RDFLib.
"""
import os
from typing import List, Dict, Any, Tuple

from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, OWL, XSD

from knowledge_base.owl_kb_interface import OWLKnowledgeBaseInterface

TS = Namespace("http://route-solver.org/transport#")
RULE = Namespace("http://route-solver.org/rules#")


class OWLKnowledgeBase(OWLKnowledgeBaseInterface):
    """База знаний на основе OWL онтологии."""

    def __init__(self, ontology_path: str):
        if not os.path.exists(ontology_path):
            raise FileNotFoundError(f"Онтология не найдена: {ontology_path}")

        self._graph = Graph()
        self._graph.parse(ontology_path, format="turtle")
        self._graph.bind("ts", TS)
        self._graph.bind("rule", RULE)

        # Кэши для быстрого доступа
        self._vertices_cache: Dict[str, Dict] = {}
        self._edges_cache: Dict[str, Dict] = {}
        self._filtering_rules_cache: List[Dict] = []
        self._penalty_rules_cache: List[Dict] = []
        self._loaded = False

    def _ensure_loaded(self):
        if not self._loaded:
            self._load_topology()
            self._load_rules()
            self._loaded = True

    def _load_topology(self):
        """Загрузить вершины и рёбра из онтологии в кэш."""
        # Вершины
        for v in self._graph.subjects(RDF.type, TS.Vertex):
            vid = self._short_id(v)
            self._vertices_cache[vid] = {
                "id": vid,
                "name": self._get_literal(v, TS.hasName),
                "x": float(self._get_literal(v, TS.hasX) or 0),
                "y": float(self._get_literal(v, TS.hasY) or 0),
            }

        # Рёбра
        for e in self._graph.subjects(RDF.type, TS.Edge):
            eid = self._short_id(e)
            from_v = self._get_literal(e, TS.fromVertex)
            to_v = self._get_literal(e, TS.toVertex)
            surface = self._get_literal(e, TS.surface)

            self._edges_cache[eid] = {
                "id": eid,
                "from": self._short_id(from_v) if from_v else None,
                "to": self._short_id(to_v) if to_v else None,
                "base_weight": float(self._get_literal(e, TS.baseWeight) or 0),
                "surface": self._short_id(surface) if surface else None,
                "max_weight": float(self._get_literal(e, TS.maxWeight) or 0),
                "is_toll": self._get_literal_bool(e, TS.isToll),
                "is_pedestrian_zone": self._get_literal_bool(e, TS.isPedestrianZone),
            }

    def _load_rules(self):
        """Загрузить продукционные правила."""
        # Правила фильтрации
        for r in self._graph.subjects(RDF.type, RULE.FilteringRule):
            self._filtering_rules_cache.append({
                "id": self._short_id(r),
                "type": "hard",
                "attribute": self._get_literal(r, RULE.conditionAttribute),
                "operator": self._get_literal(r, RULE.conditionOperator),
                "value": self._get_literal(r, RULE.conditionValue),
                "action": self._get_literal(r, RULE.action),
                "comment": self._get_literal(r, RDFS.comment),
            })

        # Правила штрафов
        for r in self._graph.subjects(RDF.type, RULE.PenaltyRule):
            self._penalty_rules_cache.append({
                "id": self._short_id(r),
                "type": "soft",
                "attribute": self._get_literal(r, RULE.conditionAttribute),
                "operator": self._get_literal(r, RULE.conditionOperator),
                "value": self._get_literal(r, RULE.conditionValue),
                "penalty": float(self._get_literal(r, RULE.penaltyValue) or 0),
                "comment": self._get_literal(r, RDFS.comment),
            })

    # ---------- публичные методы ----------

    def load_graph_topology(self) -> Tuple[Dict, List[Dict]]:
        self._ensure_loaded()
        return dict(self._vertices_cache), list(self._edges_cache.values())

    def get_edge_attributes(self, edge_id: str) -> Dict[str, Any]:
        self._ensure_loaded()
        return dict(self._edges_cache.get(edge_id, {}))

    def get_filtering_rules(self) -> List[Dict[str, Any]]:
        self._ensure_loaded()
        return list(self._filtering_rules_cache)

    def get_penalty_rules(self) -> List[Dict[str, Any]]:
        self._ensure_loaded()
        return list(self._penalty_rules_cache)

    def get_vertex_ids(self) -> List[str]:
        self._ensure_loaded()
        return list(self._vertices_cache.keys())

    def get_edge_ids(self) -> List[str]:
        self._ensure_loaded()
        return list(self._edges_cache.keys())

    def vertex_exists(self, vertex_id: str) -> bool:
        self._ensure_loaded()
        return vertex_id in self._vertices_cache

    def get_ontology_stats(self) -> Dict[str, int]:
        return {
            "triples": len(self._graph),
            "vertices": len(self._vertices_cache),
            "edges": len(self._edges_cache),
            "filtering_rules": len(self._filtering_rules_cache),
            "penalty_rules": len(self._penalty_rules_cache),
        }

    # ---------- вспомогательные ----------

    def _short_id(self, uri) -> str:
        """Извлечь короткий идентификатор из URI."""
        if uri is None:
            return None
        s = str(uri)
        if "#" in s:
            return s.split("#")[-1]
        if "/" in s:
            return s.split("/")[-1]
        return s

    def _get_literal(self, subject, predicate) -> Any:
        """Получить значение литерала или URI."""
        for obj in self._graph.objects(subject, predicate):
            if isinstance(obj, Literal):
                return str(obj)
            return obj
        return None

    def _get_literal_bool(self, subject, predicate) -> bool:
        """Получить булево значение."""
        val = self._get_literal(subject, predicate)
        if val is None:
            return False
        if isinstance(val, bool):
            return val
        return str(val).lower() in ("true", "1", "yes")