"""
Алгоритм A* с лексикографической оптимизацией.
Сначала минимизирует длину маршрута, затем — количество нарушений мягких ограничений.
"""
import heapq
import math
import time
from typing import List, Tuple, Dict, Optional, Callable

from models.graph import Graph, Vertex, Edge
from models.constraints import Constraint, ConstraintType
from knowledge_base.kb_interface import KnowledgeBaseInterface


# ---------- эвристика ----------
def euclidean_heuristic(v1: Vertex, v2: Vertex) -> float:
    """Евклидово расстояние между двумя вершинами."""
    return math.hypot(v1.x - v2.x, v1.y - v2.y)


def zero_heuristic(v1: Vertex, v2: Vertex) -> float:
    """Нулевая эвристика — вырождает A* в Дейкстру."""
    return 0.0


# ---------- основная функция ----------
def astar_search(
    graph: Graph,
    start_id: str,
    target_id: str,
    kb: KnowledgeBaseInterface,
    soft_constraints: List[Constraint],
    heuristic: Callable[[Vertex, Vertex], float] = euclidean_heuristic,
    timeout_sec: float = 2.0
) -> Tuple[Optional[List[str]], Optional[List[str]], Dict, float]:
    """
    Запуск A* с лексикографической оптимизацией.
    
    Критерий оптимальности (лексикографический):
    1. Минимизировать суммарную длину маршрута
    2. Среди маршрутов одинаковой длины — минимизировать количество нарушений мягких ограничений
    
    :return: (route_vertices, route_edges, search_log, elapsed_ms)
    """
    t0 = time.time()

    target_v = graph.get_vertex(target_id)
    if target_v is None:
        return None, None, {"error": "target vertex not found"}, 0.0

    # g_score[v] = (длина пути, количество нарушений)
    g_score: Dict[str, Tuple[float, int]] = {start_id: (0.0, 0)}
    # came_from[v] = (предыдущая вершина, id ребра)
    came_from: Dict[str, Tuple[str, str]] = {}
    # закрытые вершины
    closed: set = set()

    # очередь приоритетов: ((длина, нарушения), vertex_id)
    open_heap: List[Tuple[Tuple[float, int], str]] = []
    start_v = graph.get_vertex(start_id)
    h_start = heuristic(start_v, target_v)
    heapq.heappush(open_heap, ((h_start, 0), start_id))

    # лог для трассировки
    log = {
        "expanded": [],
        "violations_count": [],
        "edges_relaxed": [],
        "timeout": False,
    }

    while open_heap:
        # проверка таймаута
        elapsed = (time.time() - t0) * 1000
        if elapsed > timeout_sec * 1000:
            log["timeout"] = True
            return None, None, log, elapsed

        (current_g, current_violations), current_id = heapq.heappop(open_heap)

        if current_id in closed:
            continue
        closed.add(current_id)
        log["expanded"].append(current_id)

        # достигли цели
        if current_id == target_id:
            route_v, route_e = _reconstruct_path(came_from, start_id, target_id)
            elapsed = (time.time() - t0) * 1000
            return route_v, route_e, log, elapsed

        current_v = graph.get_vertex(current_id)

        # рассматриваем всех соседей
        for edge in graph.get_outgoing_edges(current_id):
            neighbor_id = edge.to_vertex
            if neighbor_id in closed:
                continue

            neighbor_v = graph.get_vertex(neighbor_id)
            if neighbor_v is None:
                continue

            # базовый вес ребра
            base_weight = edge.base_weight

            # считаем количество нарушений мягких ограничений
            violations = 0
            violated_constraints = []
            for c in soft_constraints:
                if c.is_violated(edge.attributes):
                    violations += 1
                    violated_constraints.append(c.attribute)

            # лексикографическое сравнение: (длина, нарушения)
            tentative_g = current_g + base_weight
            tentative_violations = current_violations + violations

            current_best = g_score.get(neighbor_id, (float('inf'), float('inf')))
            
            # Сравниваем лексикографически: сначала длина, потом нарушения
            if (tentative_g, tentative_violations) < current_best:
                came_from[neighbor_id] = (current_id, edge.id)
                g_score[neighbor_id] = (tentative_g, tentative_violations)
                f_score = (tentative_g + heuristic(neighbor_v, target_v), tentative_violations)
                heapq.heappush(open_heap, (f_score, neighbor_id))
                
                if violations > 0:
                    log["violations_count"].append({
                        "edge": edge.id,
                        "violations": violations,
                        "constraints": violated_constraints,
                    })
                
                log["edges_relaxed"].append({
                    "edge": edge.id,
                    "from": current_id,
                    "to": neighbor_id,
                    "g": tentative_g,
                    "violations": tentative_violations,
                })

    # путь не найден
    elapsed = (time.time() - t0) * 1000
    return None, None, log, elapsed


# ---------- восстановление пути ----------
def _reconstruct_path(
    came_from: Dict[str, Tuple[str, str]],
    start_id: str,
    target_id: str
) -> Tuple[List[str], List[str]]:
    """Восстанавливает маршрут от цели к старту и разворачивает."""
    route_v = [target_id]
    route_e = []
    current = target_id

    while current in came_from:
        prev_v, edge_id = came_from[current]
        route_v.append(prev_v)
        route_e.append(edge_id)
        current = prev_v

    route_v.reverse()
    route_e.reverse()
    return route_v, route_e


# ---------- расчёт метрик маршрута ----------
def compute_route_metrics(
    graph: Graph,
    route_edges: List[str]
) -> Dict[str, float]:
    """Считает суммарную длину и количество рёбер в маршруте."""
    total_distance = 0.0
    for eid in route_edges:
        edge = graph.get_edge(eid)
        if edge is not None:
            total_distance += edge.base_weight
    return {
        "total_distance": total_distance,
        "edge_count": len(route_edges),
    }