"""
Построение OWL онтологии транспортной сети.
Создаёт классы, свойства, индивиды и продукционные правила.
"""
from rdflib import Graph, Namespace, Literal, URIRef, BNode
from rdflib.namespace import RDF, RDFS, OWL, XSD

# ---------- пространства имён ----------
TS = Namespace("http://route-solver.org/transport#")
RULE = Namespace("http://route-solver.org/rules#")

def build_transport_ontology() -> Graph:
    """Создаёт полную OWL онтологию транспортной сети."""
    g = Graph()

    # ---------- префиксы ----------
    g.bind("ts", TS)
    g.bind("rule", RULE)

    # ========== СЛОЙ ОНТОЛОГИИ (схема) ==========

    # Классы
    g.add((TS.Vertex, RDF.type, OWL.Class))
    g.add((TS.Vertex, RDFS.label, Literal("Вершина графа", lang="ru")))

    g.add((TS.Edge, RDF.type, OWL.Class))
    g.add((TS.Edge, RDFS.label, Literal("Ребро графа", lang="ru")))

    g.add((TS.Attribute, RDF.type, OWL.Class))
    g.add((TS.Attribute, RDFS.label, Literal("Атрибут", lang="ru")))

    g.add((TS.SurfaceType, RDF.type, OWL.Class))
    g.add((TS.SurfaceType, RDFS.label, Literal("Тип покрытия", lang="ru")))

    g.add((TS.Constraint, RDF.type, OWL.Class))
    g.add((TS.Constraint, RDFS.label, Literal("Ограничение пользователя", lang="ru")))

    g.add((TS.HardConstraint, RDF.type, OWL.Class))
    g.add((TS.HardConstraint, RDFS.subClassOf, TS.Constraint))

    g.add((TS.SoftConstraint, RDF.type, OWL.Class))
    g.add((TS.SoftConstraint, RDFS.subClassOf, TS.Constraint))

    # Свойства вершины
    g.add((TS.hasName, RDF.type, OWL.DatatypeProperty))
    g.add((TS.hasName, RDFS.domain, TS.Vertex))
    g.add((TS.hasName, RDFS.range, XSD.string))

    g.add((TS.hasX, RDF.type, OWL.DatatypeProperty))
    g.add((TS.hasX, RDFS.domain, TS.Vertex))
    g.add((TS.hasX, RDFS.range, XSD.float))

    g.add((TS.hasY, RDF.type, OWL.DatatypeProperty))
    g.add((TS.hasY, RDFS.domain, TS.Vertex))
    g.add((TS.hasY, RDFS.range, XSD.float))

    # Свойства ребра
    g.add((TS.fromVertex, RDF.type, OWL.ObjectProperty))
    g.add((TS.fromVertex, RDFS.domain, TS.Edge))
    g.add((TS.fromVertex, RDFS.range, TS.Vertex))

    g.add((TS.toVertex, RDF.type, OWL.ObjectProperty))
    g.add((TS.toVertex, RDFS.domain, TS.Edge))
    g.add((TS.toVertex, RDFS.range, TS.Vertex))

    g.add((TS.baseWeight, RDF.type, OWL.DatatypeProperty))
    g.add((TS.baseWeight, RDFS.domain, TS.Edge))
    g.add((TS.baseWeight, RDFS.range, XSD.float))

    g.add((TS.surface, RDF.type, OWL.ObjectProperty))
    g.add((TS.surface, RDFS.domain, TS.Edge))
    g.add((TS.surface, RDFS.range, TS.SurfaceType))

    g.add((TS.maxWeight, RDF.type, OWL.DatatypeProperty))
    g.add((TS.maxWeight, RDFS.domain, TS.Edge))
    g.add((TS.maxWeight, RDFS.range, XSD.float))

    g.add((TS.isToll, RDF.type, OWL.DatatypeProperty))
    g.add((TS.isToll, RDFS.domain, TS.Edge))
    g.add((TS.isToll, RDFS.range, XSD.boolean))

    g.add((TS.isPedestrianZone, RDF.type, OWL.DatatypeProperty))
    g.add((TS.isPedestrianZone, RDFS.domain, TS.Edge))
    g.add((TS.isPedestrianZone, RDFS.range, XSD.boolean))

    # ========== СЛОЙ ФАКТОВ (экземпляры) ==========

    # Типы покрытий
    for name, label in [("asphalt", "Асфальт"), ("gravel", "Гравий"),
                        ("dirt", "Грунтовка"), ("cobblestone", "Брусчатка")]:
        uri = TS[f"surface_{name}"]
        g.add((uri, RDF.type, TS.SurfaceType))
        g.add((uri, RDFS.label, Literal(label, lang="ru")))

    # Вершины (расширяем до 12 штук для реалистичности)
    vertices = [
        ("A", "Перекрёсток А", 0, 0),
        ("B", "Перекрёсток Б", 3, 0),
        ("C", "Перекрёсток В", 3, 4),
        ("D", "Перекрёсток Г", 0, 4),
        ("E", "Перекрёсток Д", 6, 2),
        ("F", "Перекрёсток Е", 9, 2),
        ("G", "Площадь Ленина", 6, 6),
        ("H", "Ж/Д вокзал", 9, 6),
        ("I", "ТЦ Столица", 3, 8),
        ("J", "Парк Горького", 0, 8),
        ("K", "Аэропорт", 12, 4),
        ("L", "Промышленная зона", 12, 8),
    ]
    for vid, name, x, y in vertices:
        v = TS[f"vertex_{vid}"]
        g.add((v, RDF.type, TS.Vertex))
        g.add((v, TS.hasName, Literal(name, lang="ru")))
        g.add((v, TS.hasX, Literal(x, datatype=XSD.float)))
        g.add((v, TS.hasY, Literal(y, datatype=XSD.float)))

    # Рёбра (расширяем до ~25 штук)
    edges = [
        # A-B-C-D квадрат
        ("e1", "A", "B", 3, "asphalt", 20, False, False),
        ("e2", "B", "A", 3, "asphalt", 20, False, False),
        ("e3", "B", "C", 4, "asphalt", 20, False, False),
        ("e4", "C", "B", 4, "asphalt", 20, False, False),
        ("e5", "A", "D", 4, "gravel", 8, False, False),
        ("e6", "D", "A", 4, "gravel", 8, False, False),
        ("e7", "D", "C", 3, "asphalt", 20, False, False),
        ("e8", "C", "D", 3, "asphalt", 20, False, False),
        # B-E-F
        ("e9", "B", "E", 5, "asphalt", 20, True, False),
        ("e10", "E", "B", 5, "asphalt", 20, True, False),
        ("e11", "E", "F", 3, "asphalt", 20, False, False),
        ("e12", "F", "E", 3, "asphalt", 20, False, False),
        # C-E
        ("e13", "C", "E", 4, "asphalt", 20, False, False),
        ("e14", "E", "C", 4, "asphalt", 20, False, False),
        # A-C через пешеходную зону
        ("e15", "A", "C", 10, "asphalt", 5, False, True),
        # Верхний уровень: C-G-H
        ("e16", "C", "G", 4, "asphalt", 20, False, False),
        ("e17", "G", "C", 4, "asphalt", 20, False, False),
        ("e18", "G", "H", 3, "asphalt", 20, False, False),
        ("e19", "H", "G", 3, "asphalt", 20, False, False),
        # I-J верх
        ("e20", "G", "I", 3, "cobblestone", 10, False, False),
        ("e21", "I", "G", 3, "cobblestone", 10, False, False),
        ("e22", "I", "J", 3, "asphalt", 20, False, False),
        ("e23", "J", "I", 3, "asphalt", 20, False, False),
        ("e24", "J", "D", 4, "dirt", 6, False, False),
        ("e25", "D", "J", 4, "dirt", 6, False, False),
        # Правая ветка: F-K-L
        ("e26", "F", "K", 4, "asphalt", 20, False, False),
        ("e27", "K", "F", 4, "asphalt", 20, False, False),
        ("e28", "K", "L", 4, "asphalt", 15, False, False),
        ("e29", "L", "K", 4, "asphalt", 15, False, False),
        ("e30", "H", "L", 4, "gravel", 8, False, False),
        ("e31", "L", "H", 4, "gravel", 8, False, False),
    ]
    for eid, frm, to, w, surf, mw, toll, ped in edges:
        e = TS[f"edge_{eid}"]
        g.add((e, RDF.type, TS.Edge))
        g.add((e, TS.fromVertex, TS[f"vertex_{frm}"]))
        g.add((e, TS.toVertex, TS[f"vertex_{to}"]))
        g.add((e, TS.baseWeight, Literal(w, datatype=XSD.float)))
        g.add((e, TS.surface, TS[f"surface_{surf}"]))
        g.add((e, TS.maxWeight, Literal(mw, datatype=XSD.float)))
        g.add((e, TS.isToll, Literal(toll, datatype=XSD.boolean)))
        g.add((e, TS.isPedestrianZone, Literal(ped, datatype=XSD.boolean)))

    # ========== СЛОЙ ПРАВИЛ (продукционные) ==========
    # Правила хранятся как RDF-тройки с особым предикатом

    # Правило 1: Жёсткое — если масса ТС > max_weight ребра, проезд запрещён
    r1 = RULE["rule_weight_limit"]
    g.add((r1, RDF.type, RULE.FilteringRule))
    g.add((r1, RULE.ruleType, Literal("hard", lang="ru")))
    g.add((r1, RULE.conditionAttribute, Literal("maxWeight", lang="ru")))
    g.add((r1, RULE.conditionOperator, Literal("<", lang="ru")))
    g.add((r1, RULE.conditionValue, Literal("user_max_weight", lang="ru")))
    g.add((r1, RULE.action, Literal("exclude_edge", lang="ru")))
    g.add((r1, RDFS.comment, Literal(
        "Если max_weight ребра < массы ТС пользователя — исключить ребро",
        lang="ru")))

    # Правило 2: Жёсткое — пешеходная зона
    r2 = RULE["rule_pedestrian_zone"]
    g.add((r2, RDF.type, RULE.FilteringRule))
    g.add((r2, RULE.ruleType, Literal("hard", lang="ru")))
    g.add((r2, RULE.conditionAttribute, Literal("isPedestrianZone", lang="ru")))
    g.add((r2, RULE.conditionOperator, Literal("==", lang="ru")))
    g.add((r2, RULE.conditionValue, Literal("True", lang="ru")))
    g.add((r2, RULE.action, Literal("exclude_edge", lang="ru")))
    g.add((r2, RDFS.comment, Literal(
        "Пешеходная зона — исключить для ТС", lang="ru")))

    # Правило 3: Мягкое — избегать платных
    r3 = RULE["rule_avoid_toll"]
    g.add((r3, RDF.type, RULE.PenaltyRule))
    g.add((r3, RULE.ruleType, Literal("soft", lang="ru")))
    g.add((r3, RULE.conditionAttribute, Literal("isToll", lang="ru")))
    g.add((r3, RULE.conditionOperator, Literal("==", lang="ru")))
    g.add((r3, RULE.conditionValue, Literal("True", lang="ru")))
    g.add((r3, RULE.penaltyValue, Literal(1000.0, datatype=XSD.float)))
    g.add((r3, RDFS.comment, Literal(
        "Платная дорога — штраф 1000 к весу", lang="ru")))

    # Правило 4: Мягкое — предпочтение асфальта
    r4 = RULE["rule_prefer_asphalt"]
    g.add((r4, RDF.type, RULE.PenaltyRule))
    g.add((r4, RULE.ruleType, Literal("soft", lang="ru")))
    g.add((r4, RULE.conditionAttribute, Literal("surface", lang="ru")))
    g.add((r4, RULE.conditionOperator, Literal("!=", lang="ru")))
    g.add((r4, RULE.conditionValue, Literal("asphalt", lang="ru")))
    g.add((r4, RULE.penaltyValue, Literal(50.0, datatype=XSD.float)))
    g.add((r4, RDFS.comment, Literal(
        "Не асфальт — штраф 50 к весу", lang="ru")))

    # Правило 5: Мягкое — избегать грунтовки
    r5 = RULE["rule_avoid_dirt"]
    g.add((r5, RDF.type, RULE.PenaltyRule))
    g.add((r5, RULE.ruleType, Literal("soft", lang="ru")))
    g.add((r5, RULE.conditionAttribute, Literal("surface", lang="ru")))
    g.add((r5, RULE.conditionOperator, Literal("==", lang="ru")))
    g.add((r5, RULE.conditionValue, Literal("dirt", lang="ru")))
    g.add((r5, RULE.penaltyValue, Literal(200.0, datatype=XSD.float)))
    g.add((r5, RDFS.comment, Literal(
        "Грунтовка — штраф 200 к весу", lang="ru")))

    return g


def save_ontology(g: Graph, filepath: str) -> None:
    """Сохранить онтологию в файл (формат Turtle — читаемый RDF)."""
    g.serialize(destination=filepath, format="turtle")
    print(f"Онтология сохранена: {filepath}")


if __name__ == "__main__":
    ontology = build_transport_ontology()
    save_ontology(ontology, "data/transport_ontology.ttl")
    print(f"Триплетов в онтологии: {len(ontology)}")