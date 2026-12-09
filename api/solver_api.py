"""
Публичный API решателя задач.
Обёртка над request_handler, удобная для интеграции с UI (6 семестр)
и внешними системами.

API спроектирован так, чтобы:
- внешний код не знал о внутренней архитектуре решателя;
- все входные/выходные данные были строго типизированы;
- обработка ошибок была централизованной.
"""
from typing import List, Dict, Any, Optional

from models.graph import Graph
from models.constraints import Constraint, ConstraintType, ConstraintOperator
from models.request_response import (
    SolverRequest, SolverResponse, SolverStatus,
    RouteMetrics, TraceEntry
)
from knowledge_base.kb_interface import KnowledgeBaseInterface
from solver.request_handler import solve


class SolverAPI:
    """
    Публичный API решателя задач.
    Единственная точка входа для внешних систем.
    """

    def __init__(self, kb: KnowledgeBaseInterface):
        """
        :param kb: база знаний (JSON, OWL, Neo4j — любая реализация интерфейса)
        """
        self._kb = kb

    # ---------- основной метод ----------
    def find_route(
        self,
        start_vertex: str,
        target_vertex: str,
        constraints: Optional[List[Dict[str, Any]]] = None,
        objective: str = "distance",
        timeout_sec: float = 2.0
    ) -> Dict[str, Any]:
        """
        Найти кратчайший маршрут с учётом ограничений.

        :param start_vertex: id стартовой вершины
        :param target_vertex: id целевой вершины
        :param constraints: список ограничений в словарном формате
               [{"type": "hard"|"soft", "attribute": "...",
                 "operator": "=="|"!="|">"|"<"|">="|"<="|"in",
                 "value": ..., "priority": 1, "description": "..."}]
        :param objective: целевая функция ("distance" / "time")
        :param timeout_sec: максимальное время поиска
        :return: словарь с результатом (статус, маршрут, метрики, трассировка)
        """
        # 1. Парсим ограничения из словарей в объекты Constraint
        parsed_constraints = self._parse_constraints(constraints or [])

        # 2. Формируем запрос
        request = SolverRequest(
            start_vertex=start_vertex,
            target_vertex=target_vertex,
            constraints=parsed_constraints,
            objective=objective,
            timeout_sec=timeout_sec
        )

        # 3. Вызываем ядро решателя
        response = solve(request, self._kb)

        # 4. Преобразуем в удобный словарь
        return self._response_to_dict(response)

    # ---------- вспомогательные методы ----------
    def get_graph_info(self) -> Dict[str, Any]:
        """Получить информацию о графе (для UI)."""
        graph = self._kb.load_graph()
        return {
            "vertex_count": graph.vertex_count,
            "edge_count": graph.edge_count,
            "vertices": [
                {"id": v.id, "name": v.name, "x": v.x, "y": v.y}
                for v in graph.vertices.values()
            ],
        }

    def get_edge_info(self, edge_id: str) -> Dict[str, Any]:
        """Получить информацию о конкретном ребре."""
        return {
            "id": edge_id,
            "attributes": self._kb.get_edge_attributes(edge_id),
            "description": self._kb.get_edge_description(edge_id),
        }

    # ---------- парсинг ограничений ----------
    def _parse_constraints(self, raw: List[Dict[str, Any]]) -> List[Constraint]:
        """Преобразовать словари ограничений в объекты Constraint."""
        result = []
        op_map = {
            "==": ConstraintOperator.EQ,
            "!=": ConstraintOperator.NEQ,
            ">":  ConstraintOperator.GT,
            "<":  ConstraintOperator.LT,
            ">=": ConstraintOperator.GTE,
            "<=": ConstraintOperator.LTE,
            "in": ConstraintOperator.IN,
        }
        for item in raw:
            c_type = ConstraintType.HARD if item.get("type") == "hard" else ConstraintType.SOFT
            c_op = op_map.get(item.get("operator", "=="), ConstraintOperator.EQ)
            result.append(Constraint(
                constraint_type=c_type,
                attribute=item.get("attribute", ""),
                operator=c_op,
                value=item.get("value"),
                priority=int(item.get("priority", 1)),
                description=item.get("description", "")
            ))
        return result

    # ---------- сериализация ответа ----------
    def _response_to_dict(self, r: SolverResponse) -> Dict[str, Any]:
        """Преобразовать SolverResponse в удобный словарь."""
        return {
            "status": r.status.value,
            "route": r.route,
            "edges": r.edges,
            "metrics": {
                "total_distance": r.metrics.total_distance if r.metrics else 0.0,
                "edge_count": r.metrics.edge_count if r.metrics else 0,
            } if r.metrics else None,
            "trace": [
                {
                    "step": t.step,
                    "action": t.action,
                    "target": t.target,
                    "reason": t.reason,
                    "details": t.details,
                }
                for t in r.trace
            ],
            "recommendations": r.recommendations,
            "error_message": r.error_message,
            "elapsed_ms": round(r.elapsed_ms, 3),
        }