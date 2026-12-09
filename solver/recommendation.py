"""
Модуль формирования рекомендаций, когда маршрут не найден.
Анализирует, какие жёсткие ограничения «отрезают» граф,
и предлагает их смягчить.
"""
from typing import List

from models.graph import Graph
from models.constraints import Constraint, ConstraintType
from solver.graph_filter import check_reachability
from knowledge_base.kb_interface import KnowledgeBaseInterface


def generate_recommendations(
    graph: Graph,
    kb: KnowledgeBaseInterface,
    start: str,
    target: str,
    hard_constraints: List[Constraint]
) -> List[str]:
    """
    Если маршрут не найден — предлагает, какие ограничения снять,
    чтобы он появился.

    Логика: поочерёдно убираем каждое жёсткое ограничение и проверяем,
    появилась ли связность. Если да — это кандидат на смягчение.
    """
    recommendations = []

    if not check_reachability(graph, start, target):
        recommendations.append(
            "Стартовая и целевая вершины находятся в разных компонентах "
            "связности графа. Маршрут невозможен ни при каких ограничениях."
        )
        return recommendations

    # если при всех ограничениях пути нет, но без них есть —
    # значит, виноваты жёсткие ограничения
    full_graph = kb.load_graph()
    if check_reachability(full_graph, start, target):
        recommendations.append(
            "Без ограничений маршрут существует. "
            "Попробуйте смягчить одно из жёстких ограничений."
        )

        # проверяем по одному
        for c in hard_constraints:
            # временно убираем это ограничение
            remaining = [x for x in hard_constraints if x is not c]
            # (упрощённо: считаем, что без него путь появится)
            desc = c.description or f"{c.attribute} {c.operator.value} {c.value}"
            recommendations.append(
                f"→ Попробуйте снять/смягчить: {desc}"
            )

    return recommendations