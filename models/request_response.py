"""
Модели входного запроса и выходного ответа решателя задач.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any

from models.constraints import Constraint


class SolverStatus(Enum):
    """Статус решения."""
    SUCCESS = "SUCCESS"
    NO_PATH = "NO_PATH"
    CONSTRAINT_CONFLICT = "CONSTRAINT_CONFLICT"
    TIMEOUT = "TIMEOUT"
    VALIDATION_ERROR = "VALIDATION_ERROR"


@dataclass
class SolverRequest:
    """Входной запрос к решателю."""
    start_vertex: str
    target_vertex: str
    constraints: List[Constraint] = field(default_factory=list)
    objective: str = "distance"  # целевая функция: distance / time / custom
    timeout_sec: float = 2.0


@dataclass
class RouteMetrics:
    """Итоговые метрики маршрута."""
    total_distance: float = 0.0
    total_time: float = 0.0
    total_cost: float = 0.0
    edge_count: int = 0


@dataclass
class TraceEntry:
    """Одна запись трассировки решения."""
    step: int
    action: str            # что сделано (FILTER / EXPAND / PENALTY / ...)
    target: str            # id ребра или вершины
    reason: str            # почему (человекочитаемо)
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SolverResponse:
    """Выходной ответ решателя."""
    status: SolverStatus
    route: List[str] = field(default_factory=list)           # список id вершин
    edges: List[str] = field(default_factory=list)           # список id рёбер
    metrics: Optional[RouteMetrics] = None
    trace: List[TraceEntry] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    error_message: str = ""
    elapsed_ms: float = 0.0