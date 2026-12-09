"""
Точка входа в решатель задач.
Демонстрирует работу системы на основе OWL онтологии (RDFLib),
прогоняет все 7 сценариев и генерирует HTML-визуализацию для каждого.

Запуск:
    python main.py
"""
import os
import sys
import webbrowser

# Добавляем корень проекта в пути поиска модулей
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from knowledge_base.ontology_builder import build_transport_ontology, save_ontology
from knowledge_base.owl_kb import OWLKnowledgeBase
from knowledge_base.kb_adapter import OWLtoLegacyAdapter
from api.solver_api import SolverAPI
from visualization.graph_visualizer import generate_graph_visualization


# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========

def print_header(title: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_result(result: dict) -> None:
    print(f"Статус:        {result['status']}")
    print(f"Время работы:  {result['elapsed_ms']:.3f} мс")
    if result["route"]:
        print(f"Маршрут:       {' -> '.join(result['route'])}")
    if result["metrics"]:
        print(f"Длина пути:    {result['metrics']['total_distance']}")
        print(f"Кол-во рёбер:  {result['metrics']['edge_count']}")
    if result["error_message"]:
        print(f"Ошибка:        {result['error_message']}")
    if result["recommendations"]:
        print("Рекомендации:")
        for r in result["recommendations"]:
            print(f"   • {r}")
    if result["trace"]:
        print(f"Трассировка:   {len(result['trace'])} записей")
        for t in result["trace"][:5]:
            print(f"   [{t['action']}] {t['reason']}")
        if len(result["trace"]) > 5:
            print(f"   ... и ещё {len(result['trace']) - 5} записей")


def get_filtered_edges(owl_kb, edges_list, hard_constraints):
    """Определить, какие рёбра отфильтрованы жёсткими ограничениями."""
    if not hard_constraints:
        return []
    filtered = []
    for edge in edges_list:
        attrs = owl_kb.get_edge_attributes(edge["id"])
        for c in hard_constraints:
            attr = c["attribute"]
            op = c["operator"]
            val = c["value"]
            edge_val = attrs.get(attr)
            if edge_val is None:
                continue
            violated = False
            if op == ">=" and edge_val < val:
                violated = True
            elif op == ">" and edge_val <= val:
                violated = True
            elif op == "<" and edge_val >= val:
                violated = True
            elif op == "<=" and edge_val > val:
                violated = True
            elif op == "==" and edge_val != val:
                violated = True
            elif op == "!=" and edge_val == val:
                violated = True
            if violated:
                filtered.append(edge["id"])
                break
    return filtered


def visualize_scenario(api, owl_kb, vertices_dict, edges_list,
                       result, scenario_title, hard_constraints=None):
    """Сгенерировать и открыть HTML-визуализацию сценария."""
    filtered = get_filtered_edges(owl_kb, edges_list, hard_constraints or [])
    html_file = generate_graph_visualization(
        vertices=vertices_dict,
        edges=edges_list,
        route_vertices=result["route"],
        route_edges=result["edges"],
        filtered_edges=filtered,
        scenario_title=scenario_title,
        metrics={
            "total_distance": result["metrics"]["total_distance"] if result["metrics"] else 0,
            "edge_count": result["metrics"]["edge_count"] if result["metrics"] else 0,
            "elapsed_ms": result["elapsed_ms"],
        },
        trace=result["trace"],
        output_dir="output"
    )
    print(f"📊 Визуализация: {html_file}")
    try:
        webbrowser.open(f"file://{os.path.abspath(html_file)}")
    except Exception:
        pass


# ========== ГЛАВНАЯ ФУНКЦИЯ ==========

def main():
    print_header("РЕШАТЕЛЬ ЗАДАЧ НА БАЗЕ OWL ОНТОЛОГИИ")

    # 1. Путь к файлу онтологии
    ontology_path = os.path.join(os.path.dirname(__file__), "data", "transport_ontology.ttl")

    # 2. Генерация онтологии, если файл ещё не создан
    if not os.path.exists(ontology_path):
        print("Файл онтологии не найден. Генерируем OWL онтологию (RDFLib)...")
        os.makedirs(os.path.dirname(ontology_path), exist_ok=True)
        ontology = build_transport_ontology()
        save_ontology(ontology, ontology_path)
        print("✅ Онтология успешно сгенерирована и сохранена.\n")

    # 3. Загрузка онтологической базы знаний
    print("Загрузка OWL онтологии и извлечение фактов...")
    owl_kb = OWLKnowledgeBase(ontology_path)
    stats = owl_kb.get_ontology_stats()

    print(f"✅ База знаний загружена:")
    print(f"   • RDF-триплетов: {stats['triples']}")
    print(f"   • Вершин (индивидов): {stats['vertices']}")
    print(f"   • Рёбер (индивидов): {stats['edges']}")
    print(f"   • Правил фильтрации (жёстких): {stats['filtering_rules']}")
    print(f"   • Правил штрафов (мягких): {stats['penalty_rules']}")

    # 4. Демонстрация правил из онтологии
    print("\n📜 Продукционные правила из онтологии:")
    for rule in owl_kb.get_filtering_rules():
        print(f"   [ЖЁСТКОЕ] {rule['comment']}")
    for rule in owl_kb.get_penalty_rules():
        print(f"   [МЯГКОЕ]  {rule['comment']}")

    # 5. Адаптер: OWL → старый интерфейс решателя
    kb = OWLtoLegacyAdapter(owl_kb)
    api = SolverAPI(kb)

    # Получаем топологию для визуализации
    vertices_dict, edges_list = owl_kb.load_graph_topology()

    # ========== СЦЕНАРИЙ 1: без ограничений ==========
    print_header("Сценарий 1: Маршрут A → F без ограничений")
    result = api.find_route("vertex_A", "vertex_F")
    print_result(result)
    visualize_scenario(api, owl_kb, vertices_dict, edges_list,
                       result, "Сценарий 1: Маршрут A → F без ограничений")

    # ========== СЦЕНАРИЙ 2: жёсткие ограничения ==========
    print_header("Сценарий 2: Грузовик 12 т (жёсткое ограничение)")
    hard_2 = [{
        "type": "hard",
        "attribute": "max_weight",
        "operator": ">=",
        "value": 12,
        "description": "Масса ТС >= 12 т"
    }]
    result = api.find_route("vertex_A", "vertex_F", constraints=hard_2)
    print_result(result)
    visualize_scenario(api, owl_kb, vertices_dict, edges_list,
                       result, "Сценарий 2: Грузовик 12 т",
                       hard_constraints=hard_2)

    # ========== СЦЕНАРИЙ 3: мягкие ограничения ==========
    print_header("Сценарий 3: Избегать платных дорог (мягкое)")
    result = api.find_route("vertex_A", "vertex_F", constraints=[{
        "type": "soft",
        "attribute": "is_toll",
        "operator": "==",
        "value": True,
        "penalty": 1000.0,
        "description": "Избегать платных дорог"
    }])
    print_result(result)
    visualize_scenario(api, owl_kb, vertices_dict, edges_list,
                       result, "Сценарий 3: Избегать платных дорог")

    # ========== СЦЕНАРИЙ 4: комбинированные ==========
    print_header("Сценарий 4: Грузовик 10 т + избегать платных")
    hard_4 = [{
        "type": "hard",
        "attribute": "max_weight",
        "operator": ">=",
        "value": 10,
        "description": "Масса ТС >= 10 т"
    }]
    result = api.find_route("vertex_A", "vertex_F", constraints=[
        hard_4[0],
        {"type": "soft", "attribute": "is_toll",
         "operator": "==", "value": True, "penalty": 1000.0,
         "description": "Избегать платных дорог"}
    ])
    print_result(result)
    visualize_scenario(api, owl_kb, vertices_dict, edges_list,
                       result, "Сценарий 4: Грузовик 10 т + избегать платных",
                       hard_constraints=hard_4)

    # ========== СЦЕНАРИЙ 5: некорректные данные ==========
    print_header("Сценарий 5: Несуществующая вершина")
    result = api.find_route("vertex_A", "vertex_NONEXISTENT")
    print_result(result)

    # ========== СЦЕНАРИЙ 6: s == t ==========
    print_header("Сценарий 6: Старт совпадает с целью (A → A)")
    result = api.find_route("vertex_A", "vertex_A")
    print_result(result)

    # ========== ОТРИЦАТЕЛЬНЫЙ СЦЕНАРИЙ ==========
    print_header("Отрицательный сценарий: противоречивые ограничения")
    hard_neg = [{
        "type": "hard",
        "attribute": "max_weight",
        "operator": ">=",
        "value": 100,
        "description": "Масса ТС >= 100 т (таких рёбер нет)"
    }]
    result = api.find_route("vertex_A", "vertex_F", constraints=hard_neg)
    print_result(result)
    visualize_scenario(api, owl_kb, vertices_dict, edges_list,
                       result, "Отрицательный сценарий: противоречивые ограничения",
                       hard_constraints=hard_neg)

    print_header("РАБОТА ЗАВЕРШЕНА")
    print("Все HTML-визуализации сохранены в папке output/")


if __name__ == "__main__":
    main()