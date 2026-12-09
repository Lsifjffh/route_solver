"""
Абстрактный интерфейс базы знаний для решателя задач.
Определяет контракт, который должна реализовывать любая база знаний.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class KnowledgeBaseInterface(ABC):
    """Интерфейс взаимодействия решателя с базой знаний."""

    @abstractmethod
    def load_graph(self) -> 'Graph':
        """Загрузить полную топологию сети из БЗ."""
        pass

    @abstractmethod
    def get_edge_attributes(self, edge_id: str) -> Dict[str, Any]:
        """Получить атрибуты конкретного ребра."""
        pass

    @abstractmethod
    def find_edges_violating(self, constraint: 'Constraint') -> List[str]:
        """Найти id рёбер, нарушающих жёсткое ограничение."""
        pass

    @abstractmethod
    def get_penalty(self, edge_id: str, constraint: 'Constraint') -> float:
        """Получить штрафной коэффициент для ребра по мягкому ограничению."""
        pass

    @abstractmethod
    def get_edge_description(self, edge_id: str) -> str:
        """Человекочитаемое описание ребра."""
        pass

    @abstractmethod
    def vertex_exists(self, vertex_id: str) -> bool:
        """Проверить существование вершины."""
        pass