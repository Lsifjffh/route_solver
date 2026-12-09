"""
Абстрактный интерфейс для работы с OWL/RDF базой знаний.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple


class OWLKnowledgeBaseInterface(ABC):
    """Интерфейс для онтологической базы знаний."""

    @abstractmethod
    def load_graph_topology(self) -> Tuple[Dict, List[Dict]]:
        """
        Загрузить топологию из онтологии.
        :return: (vertices_dict, edges_list)
            vertices_dict: {vertex_id: {name, x, y, ...}}
            edges_list: [{id, from, to, base_weight, surface, max_weight, ...}]
        """
        pass

    @abstractmethod
    def get_edge_attributes(self, edge_id: str) -> Dict[str, Any]:
        """Получить атрибуты ребра по его идентификатору."""
        pass

    @abstractmethod
    def get_filtering_rules(self) -> List[Dict[str, Any]]:
        """Получить продукционные правила фильтрации (жёсткие)."""
        pass

    @abstractmethod
    def get_penalty_rules(self) -> List[Dict[str, Any]]:
        """Получить продукционные правила штрафов (мягкие)."""
        pass

    @abstractmethod
    def get_vertex_ids(self) -> List[str]:
        """Получить список всех идентификаторов вершин."""
        pass

    @abstractmethod
    def get_edge_ids(self) -> List[str]:
        """Получить список всех идентификаторов рёбер."""
        pass

    @abstractmethod
    def vertex_exists(self, vertex_id: str) -> bool:
        """Проверить существование вершины."""
        pass

    @abstractmethod
    def get_ontology_stats(self) -> Dict[str, int]:
        """Статистика онтологии: кол-во классов, индивидов, правил."""
        pass