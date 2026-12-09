"""
Модуль проверки найденного маршрута на соответствие всем ограничениям.
Это страховка: если алгоритм A* отработал корректно, маршрут уже валиден.
Но проверка нужна для устойчивости и отладки.
"""
from typing import List, Tuple

from models.graph import Graph
from models.constraints import Constraint, ConstraintType
from knowledge_base.kb_interface import KnowledgeBaseInterface


def validate_route(
    graph: Graph,
    kb: KnowledgeBaseInterface,
    route_edges: List[str],
    constraints: List[Constraint]
) -> Tuple[bool, List[str]]:
    """
    Проверяет, что маршрут не нарушает ни одного жёсткого ограничения.

    :return: (is_valid, list_of_violations)
    """
    violations = []
    hard = [c for c in constraints if c.constraint_type == ConstraintType.HARD]

    for edge_id in route_edges:
        attrs = kb.get_edge_attributes(edge_id)
        for c in hard:
            if c.is_violated(attrs):
                violations.append(
                    f"Ребро {edge_id} нарушает ограничение: "
                    f"{c.attribute} {c.operator.value} {c.value}"
                )

    return (len(violations) == 0), violations


def validate_request(
    graph: Graph,
    start: str,
    target: str
) -> Tuple[bool, str]:
    """Проверяет корректность входных данных запроса."""
    if not start or not target:
        return False, "Не указаны идентификаторы стартовой/целевой вершины."
    if graph.get_vertex(start) is None:
        return False, f"Стартовая вершина '{start}' не найдена в базе знаний."
    if graph.get_vertex(target) is None:
        return False, f"Целевая вершина '{target}' не найдена в базе знаний."
    return True, ""