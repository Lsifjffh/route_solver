"""
Интерактивный режим работы с решателем задач.
Позволяет пользователю самостоятельно выбирать вершины и ограничения.

Запуск:
    python interactive.py
"""
import os
import sys
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from knowledge_base.ontology_builder import build_transport_ontology, save_ontology
from knowledge_base.owl_kb import OWLKnowledgeBase
from knowledge_base.kb_adapter import OWLtoLegacyAdapter
from api.solver_api import SolverAPI
from visualization.graph_visualizer import generate_graph_visualization


# ========== ЗАГРУЗКА БАЗЫ ЗНАНИЙ ==========

def load_kb():
    """Загружает или генерирует OWL-онтологию и возвращает API решателя."""
    ontology_path = os.path.join(os.path.dirname(__file__), "data", "transport_ontology.ttl")

    if not os.path.exists(ontology_path):
        print("🔧 Генерация OWL онтологии...")
        os.makedirs(os.path.dirname(ontology_path), exist_ok=True)
        ontology = build_transport_ontology()
        save_ontology(ontology, ontology_path)

    owl_kb = OWLKnowledgeBase(ontology_path)
    kb = OWLtoLegacyAdapter(owl_kb)
    api = SolverAPI(kb)
    return api, owl_kb


# ========== СПРАВКА ПО ВЕРШИНАМ И ОГРАНИЧЕНИЯМ ==========

def show_vertices(api):
    """Выводит список всех вершин из БЗ."""
    info = api.get_graph_info()
    print("\n📍 Доступные вершины:")
    print("-" * 50)
    for v in info["vertices"]:
        short_id = v["id"].replace("vertex_", "")
        print(f"  {short_id:6} ({v['id']:12}) — {v['name']}")
    print("-" * 50)
    return {v["id"]: v["name"] for v in info["vertices"]}


def show_constraints_help():
    """Выводит справку по доступным ограничениям."""
    print("\n📋 Доступные ограничения:")
    print("-" * 50)
    print("  1. ЖЁСТКОЕ: Максимальная масса ТС (тонн)")
    print("     Пример: 10, 12, 15")
    print("     Смысл: исключить рёбра с max_weight < заданного")
    print()
    print("  2. ЖЁСТКОЕ: Избегать пешеходных зон")
    print("     Смысл: исключить рёбра с is_pedestrian_zone = True")
    print()
    print("  3. МЯГКОЕ: Избегать платных дорог")
    print("     Смысл: алгоритм предпочтёт маршруты без платных дорог")
    print()
    print("  4. МЯГКОЕ: Предпочитать асфальт")
    print("     Смысл: алгоритм предпочтёт маршруты по асфальту")
    print()
    print("  5. МЯГКОЕ: Избегать грунтовку")
    print("     Смысл: алгоритм предпочтёт маршруты без грунтовки")
    print("-" * 50)


# ========== ВВОД ДАННЫХ ОТ ПОЛЬЗОВАТЕЛЯ ==========

def input_vertex(prompt, valid_ids):
    """Запрашивает у пользователя ID вершины с проверкой."""
    while True:
        value = input(prompt).strip().upper()
        if not value:
            print("  ❌ Пустой ввод. Попробуйте ещё раз.")
            continue

        if value in valid_ids:
            return value

        candidate = f"vertex_{value}"
        if candidate in valid_ids:
            return candidate

        short_ids = sorted(set(v.replace("vertex_", "") for v in valid_ids))
        print(f"  ❌ Вершина '{value}' не найдена. Доступные: {', '.join(short_ids)}")


def input_yes_no(prompt):
    """Запрашивает ответ Да/Нет."""
    while True:
        value = input(prompt).strip().lower()
        if value in ("да", "yes", "y", "д"):
            return True
        if value in ("нет", "no", "n", "н", ""):
            return False
        print("  Введите 'да' или 'нет'")


def build_constraints():
    """Интерактивно собирает список ограничений от пользователя."""
    constraints = []

    print("\n⚙️  Настройка ограничений:")
    print("Будем добавлять ограничения по одному. Введите 'нет', когда закончите.\n")

    # 1. Масса ТС
    if input_yes_no("Добавить ограничение по массе ТС? (да/нет): "):
        while True:
            try:
                weight = float(input("  Максимальная масса ТС (тонн): "))
                if weight > 0:
                    break
                print("  Масса должна быть положительной")
            except ValueError:
                print("  Введите число")
        constraints.append({
            "type": "hard",
            "attribute": "max_weight",
            "operator": ">=",
            "value": weight,
            "description": f"Масса ТС >= {weight} т"
        })
        print(f"  ✅ Добавлено: масса >= {weight} т")

    # 2. Пешеходные зоны
    if input_yes_no("Исключить пешеходные зоны? (да/нет): "):
        constraints.append({
            "type": "hard",
            "attribute": "is_pedestrian_zone",
            "operator": "==",
            "value": True,
            "description": "Избегать пешеходных зон"
        })
        print("  ✅ Добавлено: пешеходные зоны исключены")

    # 3. Платные дороги
    if input_yes_no("Избегать платных дорог? (да/нет): "):
        constraints.append({
            "type": "soft",
            "attribute": "is_toll",
            "operator": "==",
            "value": True,
            "description": "Избегать платных дорог"
        })
        print("  ✅ Добавлено: предпочтение маршрутов без платных")

    # 4. Предпочитать асфальт
    if input_yes_no("Предпочитать асфальт? (да/нет): "):
        constraints.append({
            "type": "soft",
            "attribute": "surface",
            "operator": "!=",
            "value": "asphalt",
            "description": "Предпочитать асфальт"
        })
        print("  ✅ Добавлено: предпочтение маршрутов по асфальту")

    # 5. Избегать грунтовку
    if input_yes_no("Избегать грунтовку? (да/нет): "):
        constraints.append({
            "type": "soft",
            "attribute": "surface",
            "operator": "==",
            "value": "dirt",
            "description": "Избегать грунтовку"
        })
        print("  ✅ Добавлено: предпочтение маршрутов без грунтовки")

    return constraints


# ========== ВЫВОД РЕЗУЛЬТАТА ==========

def print_result(result):
    """Красивый вывод результата."""
    print("\n" + "=" * 60)
    print("  РЕЗУЛЬТАТ")
    print("=" * 60)
    print(f"Статус:        {result['status']}")
    print(f"Время работы:  {result['elapsed_ms']:.3f} мс")

    if result["route"]:
        short_route = [v.replace("vertex_", "") for v in result["route"]]
        print(f"Маршрут:       {' -> '.join(short_route)}")
    if result["metrics"]:
        print(f"Длина пути:    {result['metrics']['total_distance']}")
        print(f"Кол-во рёбер:  {result['metrics']['edge_count']}")
    if result["error_message"]:
        print(f"Ошибка:        {result['error_message']}")
    if result["recommendations"]:
        print("\n💡 Рекомендации:")
        for r in result["recommendations"]:
            print(f"   • {r}")
    if result["trace"]:
        print(f"\n🔍 Трассировка ({len(result['trace'])} записей):")
        for t in result["trace"][:7]:
            print(f"   [{t['action']}] {t['reason']}")
        if len(result["trace"]) > 7:
            print(f"   ... и ещё {len(result['trace']) - 7} записей")
    print("=" * 60)


# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========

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


def open_graph_visualization(vertices_dict, edges_list, title,
                             route_vertices=None, route_edges=None,
                             filtered_edges=None, metrics=None, trace=None):
    """Генерирует и открывает HTML-визуализацию графа."""
    try:
        html_file = generate_graph_visualization(
            vertices=vertices_dict,
            edges=edges_list,
            route_vertices=route_vertices or [],
            route_edges=route_edges or [],
            filtered_edges=filtered_edges or [],
            scenario_title=title,
            metrics=metrics,
            trace=trace,
            output_dir="output"
        )
        print(f"📊 Визуализация: {html_file}")
        webbrowser.open(f"file://{os.path.abspath(html_file)}")
    except Exception as e:
        print(f"⚠️  Не удалось открыть визуализацию: {e}")


# ========== ГЛАВНАЯ ФУНКЦИЯ ==========

def main():
    print("=" * 60)
    print("  РЕШАТЕЛЬ МАРШРУТОВ — ИНТЕРАКТИВНЫЙ РЕЖИМ")
    print("=" * 60)

    api, owl_kb = load_kb()

    vertices_dict, edges_list = owl_kb.load_graph_topology()
    stats = owl_kb.get_ontology_stats()

    print(f"\n✅ База знаний загружена:")
    print(f"   • Вершин: {stats['vertices']}")
    print(f"   • Рёбер: {stats['edges']}")
    print(f"   • RDF-триплетов: {stats['triples']}")
    print(f"   • Правил фильтрации: {stats['filtering_rules']}")
    print(f"   • Правил штрафов: {stats['penalty_rules']}")

    print("\n🗺️  Открываю визуализацию транспортной сети в браузере...")
    open_graph_visualization(
        vertices_dict=vertices_dict,
        edges_list=edges_list,
        title="Транспортная сеть — все вершины и рёбра"
    )

    print("\n📋 Список рёбер транспортной сети:")
    print("-" * 80)
    print(f"{'От':<6} {'→':<3} {'До':<6} {'Вес':<6} {'Покрытие':<12} "
          f"{'Макс.м':<7} {'Платн':<6} {'Пеш.з':<6}")
    print("-" * 80)
    for edge in edges_list:
        from_id = edge["from"].replace("vertex_", "")
        to_id = edge["to"].replace("vertex_", "")
        weight = edge.get("base_weight", 0)
        surface = edge.get("surface", "—") or "—"
        mw = edge.get("max_weight", 0)
        toll = "Да" if edge.get("is_toll") else "—"
        ped = "Да" if edge.get("is_pedestrian_zone") else "—"
        print(f"{from_id:<6} → {to_id:<6} {weight:<6} {surface:<12} "
              f"{mw:<7} {toll:<6} {ped:<6}")
    print("-" * 80)

    vertices = show_vertices(api)
    valid_ids = set(vertices.keys())
    show_constraints_help()

    while True:
        print("\n" + "=" * 60)
        print("  НОВЫЙ ЗАПРОС")
        print("=" * 60)

        print("\n📍 Выберите стартовую вершину:")
        start = input_vertex("  ID вершины (например, A): ", valid_ids)
        print(f"  Выбрано: {start} — {vertices.get(start, start)}")

        print("\n🎯 Выберите целевую вершину:")
        target = input_vertex("  ID вершины (например, F): ", valid_ids)
        print(f"  Выбрано: {target} — {vertices.get(target, target)}")

        if start == target:
            print("⚠️  Старт и цель совпадают. Маршрут тривиальный.")

        constraints = build_constraints()
        if constraints:
            print(f"\n📋 Итого ограничений: {len(constraints)}")
            for c in constraints:
                print(f"   • [{c['type'].upper()}] {c['description']}")
        else:
            print("\n📋 Ограничения не заданы — базовый поиск")

        print("\n⏳ Поиск маршрута...")
        result = api.find_route(start, target, constraints=constraints)

        print_result(result)

        if result["route"] or result["status"] in ("NO_PATH", "VALIDATION_ERROR"):
            if input_yes_no("\n📊 Открыть визуализацию маршрута в браузере? (да/нет): "):
                hard = [c for c in constraints if c["type"] == "hard"]
                filtered = get_filtered_edges(owl_kb, edges_list, hard)

                short_start = start.replace("vertex_", "")
                short_target = target.replace("vertex_", "")

                open_graph_visualization(
                    vertices_dict=vertices_dict,
                    edges_list=edges_list,
                    title=f"Маршрут {short_start} → {short_target}",
                    route_vertices=result["route"],
                    route_edges=result["edges"],
                    filtered_edges=filtered,
                    metrics={
                        "total_distance": result["metrics"]["total_distance"] if result["metrics"] else 0,
                        "edge_count": result["metrics"]["edge_count"] if result["metrics"] else 0,
                        "elapsed_ms": result["elapsed_ms"],
                    },
                    trace=result["trace"]
                )

        if not input_yes_no("\n🔄 Сделать ещё один запрос? (да/нет): "):
            break

    print("\n👋 Работа завершена. До свидания!")


if __name__ == "__main__":
    main()