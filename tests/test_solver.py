"""
Тесты решателя задач на основе OWL онтологии с лексикографической оптимизацией.
Покрывают все 3 группы тестов по методичке:
  1. Типичные корректные случаи
  2. Граничные случаи
  3. Отрицательные случаи

Дополнительно:
  - замеры времени выполнения каждого теста;
  - генерация HTML-отчёта о тестировании для пояснительной записки.
"""
import os
import sys
import time
import unittest
from datetime import datetime

# Добавляем корень проекта в пути поиска модулей
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from knowledge_base.ontology_builder import build_transport_ontology, save_ontology
from knowledge_base.owl_kb import OWLKnowledgeBase
from knowledge_base.kb_adapter import OWLtoLegacyAdapter
from api.solver_api import SolverAPI


# ========== ВСПОМОГАТЕЛЬНЫЕ КЛАССЫ ==========

class TestResult:
    """Структура для хранения результата одного теста."""
    def __init__(self, test_id: str, group: str, description: str):
        self.test_id = test_id
        self.group = group
        self.description = description
        self.status = "PENDING"
        self.expected = ""
        self.actual = ""
        self.time_ms = 0.0
        self.comment = ""


class TestReport:
    """Генератор HTML-отчёта о тестировании."""

    def __init__(self):
        self.results = []

    def add(self, result: TestResult):
        self.results.append(result)

    def generate_html(self, output_path: str) -> str:
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "PASSED")
        failed = sum(1 for r in self.results if r.status == "FAILED")
        errors = sum(1 for r in self.results if r.status == "ERROR")
        total_time = sum(r.time_ms for r in self.results)

        rows = ""
        for r in self.results:
            status_color = {"PASSED": "#27ae60", "FAILED": "#e74c3c",
                           "ERROR": "#e67e22", "PENDING": "#95a5a6"}.get(r.status, "#95a5a6")
            rows += f"""
            <tr>
                <td>{r.test_id}</td>
                <td>{r.group}</td>
                <td>{r.description}</td>
                <td>{r.expected}</td>
                <td>{r.actual}</td>
                <td style="background:{status_color};color:white;font-weight:bold;">{r.status}</td>
                <td>{r.time_ms:.3f} мс</td>
                <td>{r.comment}</td>
            </tr>
            """

        html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Отчёт о тестировании решателя задач</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1400px; margin: 0 auto; background: white;
                      padding: 30px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 15px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; flex-wrap: wrap; }}
        .stat {{ padding: 15px 25px; border-radius: 8px; color: white; font-weight: bold; }}
        .stat-total {{ background: #3498db; }}
        .stat-passed {{ background: #27ae60; }}
        .stat-failed {{ background: #e74c3c; }}
        .stat-errors {{ background: #e67e22; }}
        .stat-time {{ background: #8e44ad; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 14px; }}
        th {{ background: #3498db; color: white; padding: 10px; text-align: left; }}
        td {{ padding: 8px 10px; border-bottom: 1px solid #ecf0f1; }}
        tr:hover {{ background: #f8f9fa; }}
        code {{ background: #ecf0f1; padding: 2px 6px; border-radius: 3px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📋 Отчёт о тестировании решателя задач</h1>
        <p><strong>Дата:</strong> {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}</p>
        <p><strong>База знаний:</strong> OWL онтология (RDFLib), транспортная сеть</p>
        <p><strong>Метод оптимизации:</strong> лексикографический (длина + количество нарушений мягких ограничений)</p>

        <div class="summary">
            <div class="stat stat-total">Всего тестов: {total}</div>
            <div class="stat stat-passed">Прошло: {passed}</div>
            <div class="stat stat-failed">Провалилось: {failed}</div>
            <div class="stat stat-errors">Ошибок: {errors}</div>
            <div class="stat stat-time">Общее время: {total_time:.3f} мс</div>
        </div>

        <h2>Результаты тестирования</h2>
        <table>
            <thead>
                <tr>
                    <th>ID теста</th>
                    <th>Группа</th>
                    <th>Описание</th>
                    <th>Ожидаемый результат</th>
                    <th>Фактический результат</th>
                    <th>Статус</th>
                    <th>Время</th>
                    <th>Комментарий</th>
                </tr>
            </thead>
            <tbody>{rows}</tbody>
        </table>
    </div>
</body>
</html>"""

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        return output_path


# ========== ГЛОБАЛЬНЫЙ ОТЧЁТ ==========
_report = TestReport()


# ========== ТЕСТЫ ==========

class TestSolverAPI(unittest.TestCase):
    """Набор тестов для SolverAPI на основе OWL онтологии."""

    @classmethod
    def setUpClass(cls):
        """Загружаем OWL онтологию один раз на все тесты."""
        ontology_path = os.path.join(os.path.dirname(__file__), "..",
                                     "data", "transport_ontology.ttl")
        if not os.path.exists(ontology_path):
            os.makedirs(os.path.dirname(ontology_path), exist_ok=True)
            ontology = build_transport_ontology()
            save_ontology(ontology, ontology_path)

        owl_kb = OWLKnowledgeBase(ontology_path)
        cls.kb = OWLtoLegacyAdapter(owl_kb)
        cls.api = SolverAPI(cls.kb)
        cls.stats = owl_kb.get_ontology_stats()

    def _run_with_timing(self, test_id: str, group: str, description: str,
                         expected_status: str, func, *args, **kwargs):
        """Обёртка для запуска теста с замером времени и записью в отчёт."""
        result = TestResult(test_id, group, description)
        result.expected = expected_status
        t0 = time.time()
        try:
            actual = func(*args, **kwargs)
            elapsed = (time.time() - t0) * 1000
            result.time_ms = elapsed
            actual_status = actual.get("status", "UNKNOWN")
            result.actual = actual_status
            if actual_status == expected_status:
                result.status = "PASSED"
            else:
                result.status = "FAILED"
                result.comment = f"Ожидался статус {expected_status}"
            return actual
        except Exception as e:
            elapsed = (time.time() - t0) * 1000
            result.time_ms = elapsed
            result.status = "ERROR"
            result.actual = f"Исключение: {type(e).__name__}: {e}"
            result.comment = "Непредвиденная ошибка"
            raise
        finally:
            _report.add(result)

    # ========== ГРУППА 1: Типичные корректные случаи ==========

    def test_01_basic_route(self):
        """Сценарий 1: Маршрут A→F без ограничений."""
        r = self._run_with_timing(
            "TC-01", "Типичный",
            "Построение маршрута без ограничений",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F"
        )
        self.assertEqual(r["route"][0], "vertex_A")
        self.assertEqual(r["route"][-1], "vertex_F")
        self.assertGreater(r["metrics"]["total_distance"], 0)

    def test_02_hard_constraints(self):
        """Сценарий 2: Грузовик 12 т (жёсткое ограничение по массе)."""
        r = self._run_with_timing(
            "TC-02", "Типичный",
            "Маршрут с жёстким ограничением по массе",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[{
                "type": "hard",
                "attribute": "max_weight",
                "operator": ">=",
                "value": 12,
                "description": "Масса ТС >= 12 т"
            }]
        )
        # Проверяем, что в маршруте нет рёбер с max_weight < 12
        for eid in r["edges"]:
            attrs = self.kb.get_edge_attributes(eid)
            if "max_weight" in attrs:
                self.assertGreaterEqual(attrs["max_weight"], 12,
                    f"Ребро {eid} нарушает жёсткое ограничение")

    def test_03_soft_constraints(self):
        """Сценарий 3: Избегать платных дорог (мягкое ограничение)."""
        r = self._run_with_timing(
            "TC-03", "Типичный",
            "Маршрут с мягким ограничением (избегать платных)",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[{
                "type": "soft",
                "attribute": "is_toll",
                "operator": "==",
                "value": True,
                "description": "Избегать платных дорог"
            }]
        )
        self.assertEqual(r["status"], "SUCCESS")

    def test_04_combined_constraints(self):
        """Сценарий 4: Комбинированные ограничения."""
        r = self._run_with_timing(
            "TC-04", "Типичный",
            "Маршрут с жёсткими и мягкими ограничениями",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[
                {"type": "hard", "attribute": "max_weight",
                 "operator": ">=", "value": 10,
                 "description": "Масса ТС >= 10 т"},
                {"type": "soft", "attribute": "is_toll",
                 "operator": "==", "value": True,
                 "description": "Избегать платных дорог"}
            ]
        )
        self.assertEqual(r["status"], "SUCCESS")

    def test_05_trace_present(self):
        """Проверка наличия трассировки (объяснимости)."""
        r = self._run_with_timing(
            "TC-05", "Типичный",
            "Проверка наличия трассировки решения",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F"
        )
        self.assertGreater(len(r["trace"]), 0)
        # Проверяем наличие записей EXPAND и ROUTE_FOUND
        actions = [t["action"] for t in r["trace"]]
        self.assertIn("EXPAND", actions)
        self.assertIn("ROUTE_FOUND", actions)

    def test_06_route_via_intermediate(self):
        """Маршрут через промежуточные вершины G→K."""
        r = self._run_with_timing(
            "TC-06", "Типичный",
            "Маршрут между удалёнными вершинами (G → K)",
            "SUCCESS",
            self.api.find_route, "vertex_G", "vertex_K"
        )
        self.assertEqual(r["route"][0], "vertex_G")
        self.assertEqual(r["route"][-1], "vertex_K")

    # ========== ГРУППА 2: Граничные случаи ==========

    def test_07_same_vertex(self):
        """Сценарий 6: Старт совпадает с целью (s = t)."""
        r = self._run_with_timing(
            "TC-07", "Граничный",
            "Стартовая и целевая вершины совпадают",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_A"
        )
        self.assertEqual(r["route"], ["vertex_A"])
        self.assertEqual(r["metrics"]["total_distance"], 0.0)

    def test_08_max_weight_edge(self):
        """Граничный: ограничение ровно по минимальному max_weight в БЗ."""
        r = self._run_with_timing(
            "TC-08", "Граничный",
            "Ограничение массы = 5 т (минимальное в БЗ)",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[{
                "type": "hard",
                "attribute": "max_weight",
                "operator": ">=",
                "value": 5,
                "description": "Масса ТС >= 5 т"
            }]
        )
        self.assertEqual(r["status"], "SUCCESS")

    def test_09_all_soft_constraints(self):
        """Граничный: все мягкие ограничения одновременно."""
        r = self._run_with_timing(
            "TC-09", "Граничный",
            "Все мягкие ограничения одновременно",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[
                {"type": "soft", "attribute": "is_toll",
                 "operator": "==", "value": True,
                 "description": "Избегать платных"},
                {"type": "soft", "attribute": "surface",
                 "operator": "!=", "value": "asphalt",
                 "description": "Предпочитать асфальт"},
                {"type": "soft", "attribute": "surface",
                 "operator": "==", "value": "dirt",
                 "description": "Избегать грунтовку"}
            ]
        )
        self.assertEqual(r["status"], "SUCCESS")

    # ========== ГРУППА 3: Отрицательные случаи ==========

    def test_10_nonexistent_vertex(self):
        """Сценарий 5: Несуществующая вершина."""
        r = self._run_with_timing(
            "TC-10", "Отрицательный",
            "Запрос с несуществующей вершиной",
            "VALIDATION_ERROR",
            self.api.find_route, "vertex_A", "vertex_NONEXISTENT"
        )
        self.assertIn("не найдена", r["error_message"])

    def test_11_contradictory_constraints(self):
        """Противоречивые жёсткие ограничения — путь невозможен."""
        r = self._run_with_timing(
            "TC-11", "Отрицательный",
            "Противоречивые ограничения (масса >= 100 т)",
            "NO_PATH",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[{
                "type": "hard",
                "attribute": "max_weight",
                "operator": ">=",
                "value": 100,
                "description": "Масса ТС >= 100 т (невозможно)"
            }]
        )
        self.assertGreater(len(r["recommendations"]), 0)

    def test_12_empty_constraints(self):
        """Отрицательный: пустой список ограничений."""
        r = self._run_with_timing(
            "TC-12", "Отрицательный",
            "Пустой список ограничений",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[]
        )
        self.assertEqual(r["status"], "SUCCESS")

    def test_13_invalid_attribute(self):
        """Отрицательный: ограничение по несуществующему атрибуту."""
        r = self._run_with_timing(
            "TC-13", "Отрицательный",
            "Ограничение по несуществующему атрибуту",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[{
                "type": "hard",
                "attribute": "nonexistent_attr",
                "operator": "==",
                "value": True,
                "description": "Несуществующий атрибут"
            }]
        )
        # Ограничение по несуществующему атрибуту не должно ломать поиск
        self.assertEqual(r["status"], "SUCCESS")

    def test_14_invalid_operator(self):
        """Отрицательный: некорректный оператор."""
        r = self._run_with_timing(
            "TC-14", "Отрицательный",
            "Некорректный оператор в ограничении",
            "SUCCESS",
            self.api.find_route, "vertex_A", "vertex_F",
            constraints=[{
                "type": "hard",
                "attribute": "max_weight",
                "operator": "INVALID_OP",
                "value": 10,
                "description": "Некорректный оператор"
            }]
        )
        self.assertIn(r["status"], ("SUCCESS", "NO_PATH"))


# ========== ЗАПУСК С ГЕНЕРАЦИЕЙ ОТЧЁТА ==========

if __name__ == "__main__":
    # Запускаем тесты
    suite = unittest.TestLoader().loadTestsFromTestCase(TestSolverAPI)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Генерируем HTML-отчёт
    report_path = os.path.join(os.path.dirname(__file__), "..",
                               "output", "test_report.html")
    _report.generate_html(report_path)
    print(f"\n✅ HTML-отчёт о тестировании сохранён: {report_path}")
    print(f"📊 Статистика: всего={len(_report.results)}, "
          f"прошло={sum(1 for r in _report.results if r.status == 'PASSED')}, "
          f"провалилось={sum(1 for r in _report.results if r.status == 'FAILED')}, "
          f"ошибок={sum(1 for r in _report.results if r.status == 'ERROR')}")