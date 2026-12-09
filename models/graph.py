"""
Модели данных для представления транспортной сети.
Граф, вершины, рёбра.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class Vertex:
    """Вершина графа (перекрёсток, развязка, POI)."""
    id: str
    name: str
    x: float = 0.0  # координата для эвристики
    y: float = 0.0
    attributes: Dict[str, any] = field(default_factory=dict)


@dataclass
class Edge:
    """Ребро графа (участок дороги)."""
    id: str
    from_vertex: str
    to_vertex: str
    base_weight: float  # базовая длина/время
    attributes: Dict[str, any] = field(default_factory=dict)
    # Примеры атрибутов: surface, max_weight, is_toll, pedestrian_zone и т.д.


@dataclass
class Graph:
    """Взвешенный ориентированный граф транспортной сети."""
    vertices: Dict[str, Vertex] = field(default_factory=dict)
    edges: Dict[str, Edge] = field(default_factory=dict)
    # adjacency: vertex_id -> список id рёбер, исходящих из этой вершины
    adjacency: Dict[str, List[str]] = field(default_factory=dict)

    def add_vertex(self, vertex: Vertex) -> None:
        self.vertices[vertex.id] = vertex
        if vertex.id not in self.adjacency:
            self.adjacency[vertex.id] = []

    def add_edge(self, edge: Edge) -> None:
        self.edges[edge.id] = edge
        if edge.from_vertex not in self.adjacency:
            self.adjacency[edge.from_vertex] = []
        self.adjacency[edge.from_vertex].append(edge.id)
        # гарантируем наличие обеих вершин
        if edge.to_vertex not in self.vertices:
            pass  # вершина должна быть добавлена отдельно

    def get_outgoing_edges(self, vertex_id: str) -> List[Edge]:
        """Получить все исходящие рёбра из вершины."""
        return [self.edges[eid] for eid in self.adjacency.get(vertex_id, [])
                if eid in self.edges]

    def get_vertex(self, vertex_id: str) -> Optional[Vertex]:
        return self.vertices.get(vertex_id)

    def get_edge(self, edge_id: str) -> Optional[Edge]:
        return self.edges.get(edge_id)

    def remove_edge(self, edge_id: str) -> None:
        """Удалить ребро из графа (используется при фильтрации)."""
        if edge_id in self.edges:
            edge = self.edges[edge_id]
            if edge.from_vertex in self.adjacency:
                if edge_id in self.adjacency[edge.from_vertex]:
                    self.adjacency[edge.from_vertex].remove(edge_id)
            del self.edges[edge_id]

    def copy(self) -> 'Graph':
        """Создать глубокую копию графа (чтобы не портить исходный при фильтрации)."""
        import copy
        return copy.deepcopy(self)

    @property
    def vertex_count(self) -> int:
        return len(self.vertices)

    @property
    def edge_count(self) -> int:
        return len(self.edges)