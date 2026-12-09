"""
Центральный модуль решателя. Связывает все компоненты воедино:
валидация → фильтрация → A* → трассировка → валидация результата.
"""
import time
from typing import List

from models.graph import Graph
from models.constraints import Constraint, ConstraintType
from models.request_response import (
    SolverRequest, SolverResponse, SolverStatus,
    RouteMetrics, TraceEntry
)
from knowledge_base.kb_interface import KnowledgeBaseInterface

from solver.graph_filter import filter_graph_by_hard_constraints, check_reachability
from solver.astar_search import (
    astar_search, euclidean_heuristic, compute_route_metrics
)
from solver.explanation import build_trace
from solver.validator import validate_route, validate_request
from solver.recommendation import generate_recommendations


def solve(
    request: SolverRequest,
    kb: KnowledgeBaseInterface
) -> SolverResponse:
    """
    Главная точка входа в решатель.
    Принимает запрос и БЗ, возвращает полный SolverResponse.
    """
    t_start = time.time()

    # 1. Загружаем граф из БЗ
    full_graph = kb.load_graph()

    # 2. Валидация входных данных
    ok, err_msg = validate_request(full_graph, request.start_vertex, request.target_vertex)
    if not ok:
        return SolverResponse(
            status=SolverStatus.VALIDATION_ERROR,
            error_message=err_msg,
            elapsed_ms=_elapsed(t_start)
        )

    # 3. Особый случай: старт == цель
    if request.start_vertex == request.target_vertex:
        return SolverResponse(
            status=SolverStatus.SUCCESS,
            route=[request.start_vertex],
            edges=[],
            metrics=RouteMetrics(total_distance=0.0, edge_count=0),
            trace=[TraceEntry(
                step=1, action="TRIVIAL",
                target=request.start_vertex,
                reason="Старт совпадает с целью.",
                details={}
            )],
            elapsed_ms=_elapsed(t_start)
        )

    # 4. Разделяем ограничения на жёсткие и мягкие
    hard = [c for c in request.constraints if c.constraint_type == ConstraintType.HARD]
    soft = [c for c in request.constraints if c.constraint_type == ConstraintType.SOFT]

    # 5. Фильтрация графа по жёстким ограничениям
    filtered_graph = filter_graph_by_hard_constraints(full_graph, hard, kb)

    # 6. Быстрая проверка связности
    if not check_reachability(filtered_graph, request.start_vertex, request.target_vertex):
        recs = generate_recommendations(
            filtered_graph, kb,
            request.start_vertex, request.target_vertex, hard
        )
        return SolverResponse(
            status=SolverStatus.NO_PATH,
            recommendations=recs,
            elapsed_ms=_elapsed(t_start)
        )

    # 7. Запуск A*
    route_v, route_e, search_log, search_ms = astar_search(
        graph=filtered_graph,
        start_id=request.start_vertex,
        target_id=request.target_vertex,
        kb=kb,
        soft_constraints=soft,
        heuristic=euclidean_heuristic,
        timeout_sec=request.timeout_sec
    )

    if search_log.get("timeout"):
        return SolverResponse(
            status=SolverStatus.TIMEOUT,
            error_message="Превышено время поиска.",
            elapsed_ms=_elapsed(t_start)
        )

    if route_v is None:
        recs = generate_recommendations(
            filtered_graph, kb,
            request.start_vertex, request.target_vertex, hard
        )
        return SolverResponse(
            status=SolverStatus.NO_PATH,
            recommendations=recs,
            elapsed_ms=_elapsed(t_start)
        )

    # 8. Финальная валидация маршрута
    is_valid, violations = validate_route(
        full_graph, kb, route_e, request.constraints
    )
    if not is_valid:
        return SolverResponse(
            status=SolverStatus.CONSTRAINT_CONFLICT,
            route=route_v,
            edges=route_e,
            error_message="Маршрут нарушает жёсткие ограничения: " + "; ".join(violations),
            elapsed_ms=_elapsed(t_start)
        )

    # 9. Считаем метрики
    metrics_dict = compute_route_metrics(full_graph, route_e)
    metrics = RouteMetrics(
        total_distance=metrics_dict["total_distance"],
        edge_count=metrics_dict["edge_count"]
    )

    # 10. Строим трассировку
    removed_edges = list(set(full_graph.edges.keys()) - set(filtered_graph.edges.keys()))
    trace = build_trace(
        full_graph, kb, hard, removed_edges,
        search_log, route_v, route_e
    )

    return SolverResponse(
        status=SolverStatus.SUCCESS,
        route=route_v,
        edges=route_e,
        metrics=metrics,
        trace=trace,
        elapsed_ms=_elapsed(t_start)
    )


def _elapsed(t0: float) -> float:
    return (time.time() - t0) * 1000