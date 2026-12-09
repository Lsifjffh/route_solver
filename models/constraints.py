"""
Модели пользовательских ограничений.
Жёсткие (фильтрация графа) и мягкие (лексикографическая оптимизация).
"""
from dataclasses import dataclass
from enum import Enum
from typing import Any


class ConstraintType(Enum):
    """Тип ограничения: жёсткое или мягкое."""
    HARD = "hard"     # нарушение = маршрут недопустим
    SOFT = "soft"     # нарушение = нежелательно, но допустимо


class ConstraintOperator(Enum):
    """Оператор сравнения в ограничении."""
    EQ = "=="
    NEQ = "!="
    GT = ">"
    LT = "<"
    GTE = ">="
    LTE = "<="
    IN = "in"


@dataclass
class Constraint:
    """
    Пользовательское ограничение.
    Примеры:
      - Constraint(type=HARD, attribute="max_weight", op=GTE, value=10)
        "максимальная масса ТС >= 10 т" -> рёбра с max_weight < 10 исключаем
      - Constraint(type=SOFT, attribute="is_toll", op=EQ, value=True)
        "избегать платных дорог" -> алгоритм предпочтёт маршруты без платных
    """
    constraint_type: ConstraintType
    attribute: str          # какой атрибут ребра проверяем
    operator: ConstraintOperator
    value: Any              # пороговое значение
    priority: int = 1       # приоритет мягкого ограничения (1 = самый важный)
    description: str = ""   # человекочитаемое описание

    def check_edge(self, edge_attributes: dict) -> bool:
        """
        Проверить, удовлетворяет ли ребро ограничению.
        Возвращает True, если ребро ДОПУСТИМО (не нарушает ограничение).
        """
        attr_value = edge_attributes.get(self.attribute)
        if attr_value is None:
            # если атрибута нет — считаем, что ограничение не нарушено
            return True

        op = self.operator
        v = self.value

        if op == ConstraintOperator.EQ:
            return attr_value == v
        if op == ConstraintOperator.NEQ:
            return attr_value != v
        if op == ConstraintOperator.GT:
            return attr_value > v
        if op == ConstraintOperator.LT:
            return attr_value < v
        if op == ConstraintOperator.GTE:
            return attr_value >= v
        if op == ConstraintOperator.LTE:
            return attr_value <= v
        if op == ConstraintOperator.IN:
            return attr_value in v
        return True

    def is_violated(self, edge_attributes: dict) -> bool:
        """Нарушено ли ограничение данным ребром."""
        return not self.check_edge(edge_attributes)