"""
Модуль фильтрации графа по жёстким ограничениям пользователя.
Жёсткое ограничение = ребро, нарушающее его, полностью исключается из графа.
"""
from typing import List

from models.graph import Graph
from models.constraints import Constraint, ConstraintType
from knowledge_base.kb_interface import KnowledgeBaseInterface


def filter_graph_by_hard_constraints(
    graph: Graph,
    constraints: List[Constraint],
    kb: KnowledgeBaseInterface
) -> Graph:
    """
    Создаёт копию графа и удаляет из неё все рёбра,
    нарушающие хотя бы одно жёсткое ограничение.

    :param graph: исходный граф (не модифицируется)
    :param constraints: список всех ограничений пользователя
    :param kb: база знаний (используется для получения атрибутов рёбер)
    :return: новая копия графа без нарушающих рёбер
    """
    # берём только жёсткие ограничения
    hard = [c for c in constraints if c.constraint_type == ConstraintType.HARD]

    # глубокая копия — чтобы не испортить исходный граф
    filtered = graph.copy()

    # собираем id рёбер, которые нужно удалить
    edges_to_remove = set()
    for constraint in hard:
        violating = kb.find_edges_violating(constraint)
        edges_to_remove.update(violating)

    # удаляем
    for edge_id in edges_to_remove:
        filtered.remove_edge(edge_id)

    return filtered


def check_reachability(graph: Graph, start: str, target: str) -> bool:
    """
    Быстрая проверка связности: достижима ли target из start
    простым обходом в ширину (BFS).
    Используется до запуска A*, чтобы сразу отсечь заведомо
    неразрешимые случаи.
    """
    if start not in graph.vertices or target not in graph.vertices:
        return False
    if start == target:
        return True

    visited = set()
    queue = [start]
    visited.add(start)

    while queue:
        current = queue.pop(0)
        for edge in graph.get_outgoing_edges(current):
            if edge.to_vertex in visited:
                continue
            if edge.to_vertex == target:
                return True
            visited.add(edge.to_vertex)
            queue.append(edge.to_vertex)

    return False