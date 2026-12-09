"""
Модуль формирования человекочитаемой трассировки решения.
"""
from typing import List, Dict

from models.graph import Graph
from models.constraints import Constraint, ConstraintType
from models.request_response import TraceEntry
from knowledge_base.kb_interface import KnowledgeBaseInterface


def build_trace(
    graph: Graph,
    kb: KnowledgeBaseInterface,
    hard_constraints: List[Constraint],
    removed_edges: List[str],
    search_log: Dict,
    route_vertices: List[str],
    route_edges: List[str],
) -> List[TraceEntry]:
    """
    Собирает пошаговую трассировку работы решателя.
    """
    trace: List[TraceEntry] = []
    step = 1

    # --- этап 1: фильтрация ---
    for c in hard_constraints:
        desc = c.description or f"{c.attribute} {c.operator.value} {c.value}"
        violating = kb.find_edges_violating(c)
        trace.append(TraceEntry(
            step=step,
            action="FILTER",
            target=f"constraint:{c.attribute}",
            reason=f"Жёсткое ограничение: {desc}. Исключено рёбер: {len(violating)}.",
            details={"removed": violating[:20]}  # первые 20 для читаемости
        ))
        step += 1

    # --- этап 2: расширение вершин ---
    for v_id in search_log.get("expanded", []):
        trace.append(TraceEntry(
            step=step,
            action="EXPAND",
            target=v_id,
            reason=f"Вершина {v_id} раскрыта алгоритмом A*.",
            details={}
        ))
        step += 1

    # --- этап 3: применённые штрафы ---
    for p in search_log.get("penalties_applied", []):
        trace.append(TraceEntry(
            step=step,
            action="PENALTY",
            target=p["edge"],
            reason=f"Мягкое ограничение '{p['constraint']}' → штраф +{p['penalty']}.",
            details=p
        ))
        step += 1

    # --- этап 4: итоговый маршрут ---
    if route_edges:
        edge_descriptions = []
        for eid in route_edges:
            edge_descriptions.append(kb.get_edge_description(eid))
        trace.append(TraceEntry(
            step=step,
            action="ROUTE_FOUND",
            target="->".join(route_vertices),
            reason=f"Найден маршрут из {len(route_edges)} рёбер.",
            details={"edges": edge_descriptions}
        ))

    return trace