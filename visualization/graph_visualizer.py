"""
Визуализация графа транспортной сети и маршрута.
Генерирует HTML-файл с SVG-графикой, который открывается в браузере.
Не требует внешних библиотек — только стандартная библиотека Python.
"""
import os
import html
from typing import List, Dict, Optional


def generate_graph_visualization(
    vertices: Dict[str, Dict],
    edges: List[Dict],
    route_vertices: List[str],
    route_edges: List[str],
    filtered_edges: List[str],
    scenario_title: str,
    metrics: Optional[Dict] = None,
    trace: Optional[List[Dict]] = None,
    output_dir: str = "output"
) -> str:
    """
    Генерирует HTML-файл с визуализацией графа и маршрута.
    """
    os.makedirs(output_dir, exist_ok=True)

    svg_width = 800
    svg_height = 600
    margin = 60

    x_coords = [v["x"] for v in vertices.values()]
    y_coords = [v["y"] for v in vertices.values()]

    if x_coords and y_coords:
        x_min, x_max = min(x_coords), max(x_coords)
        y_min, y_max = min(y_coords), max(y_coords)

        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1

        def scale_x(x):
            return margin + (x - x_min) / x_range * (svg_width - 2 * margin)

        def scale_y(y):
            return svg_height - margin - (y - y_min) / y_range * (svg_height - 2 * margin)
    else:
        def scale_x(x):
            return svg_width // 2
        def scale_y(y):
            return svg_height // 2

    route_v_set = set(route_vertices)
    route_e_set = set(route_edges)
    filtered_e_set = set(filtered_edges)

    svg_elements = []

    # ---------- РЁБРА ----------
    for edge in edges:
        from_v = vertices.get(edge["from"], {})
        to_v = vertices.get(edge["to"], {})
        if not from_v or not to_v:
            continue

        x1 = scale_x(from_v["x"])
        y1 = scale_y(from_v["y"])
        x2 = scale_x(to_v["x"])
        y2 = scale_y(to_v["y"])

        edge_id = edge["id"]

        if edge_id in route_e_set:
            stroke = "#27ae60"
            stroke_width = "5"
            stroke_dash = "none"
            opacity = "1.0"
        elif edge_id in filtered_e_set:
            stroke = "#e74c3c"
            stroke_width = "2"
            stroke_dash = "6,4"
            opacity = "0.55"
        else:
            stroke = "#95a5a6"
            stroke_width = "2"
            stroke_dash = "none"
            opacity = "0.75"

        svg_elements.append(f'''
        <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"
              stroke="{stroke}" stroke-width="{stroke_width}"
              stroke-dasharray="{stroke_dash}" opacity="{opacity}"
              stroke-linecap="round"/>
        ''')

        # Подпись веса ребра — только для не-отфильтрованных
        if edge_id not in filtered_e_set:
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            weight = edge.get("base_weight", 0)
            svg_elements.append(f'''
            <text x="{mid_x:.1f}" y="{mid_y:.1f}" font-size="12" font-weight="600"
                  fill="#2c3e50" text-anchor="middle" dy="-6"
                  stroke="white" stroke-width="3" paint-order="stroke">{weight}</text>
            ''')

    # ---------- ВЕРШИНЫ ----------
    for vid, vdata in vertices.items():
        cx = scale_x(vdata["x"])
        cy = scale_y(vdata["y"])

        if vid in route_v_set:
            fill = "#2ecc71"
            stroke = "#1e8449"
            radius = "20"
        else:
            fill = "#3498db"
            stroke = "#1f6fa8"
            radius = "16"

        # Круг вершины
        svg_elements.append(f'''
        <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}"
                fill="{fill}" stroke="{stroke}" stroke-width="2.5"/>
        ''')

        # Подпись вершины — ТЁМНЫЙ шрифт с белой обводкой для читаемости
        label = vdata.get("name", vid).replace("vertex_", "")
        svg_elements.append(f'''
        <text x="{cx:.1f}" y="{cy:.1f}" font-size="12" font-weight="bold"
              fill="#1a1a1a" text-anchor="middle" dy="4"
              stroke="white" stroke-width="3.5" paint-order="stroke">{label}</text>
        ''')

    svg_content = "\n".join(svg_elements)

    # ---------- МЕТРИКИ ----------
    metrics_html = ""
    if metrics:
        metrics_html = f'''
        <div class="metrics">
            <h3>📊 Метрики маршрута</h3>
            <table>
                <tr><td>Длина пути:</td><td><strong>{metrics.get("total_distance", 0)}</strong></td></tr>
                <tr><td>Количество рёбер:</td><td><strong>{metrics.get("edge_count", 0)}</strong></td></tr>
                <tr><td>Время работы:</td><td><strong>{metrics.get("elapsed_ms", 0):.3f} мс</strong></td></tr>
            </table>
        </div>
        '''

    # ---------- ТРАССИРОВКА ----------
    trace_html = ""
    if trace:
        trace_rows = ""
        for t in trace[:10]:
            trace_rows += f'''
            <tr>
                <td>{t.get("step", "")}</td>
                <td><code>{t.get("action", "")}</code></td>
                <td>{html.escape(t.get("reason", ""))}</td>
            </tr>
            '''
        trace_html = f'''
        <div class="trace">
            <h3>🔍 Трассировка решения</h3>
            <table>
                <thead>
                    <tr><th>Шаг</th><th>Действие</th><th>Описание</th></tr>
                </thead>
                <tbody>{trace_rows}</tbody>
            </table>
        </div>
        '''

    # ---------- ПОЛНЫЙ HTML ----------
    html_content = f'''<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>{html.escape(scenario_title)}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }}
        h1 {{
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
            border-bottom: 3px solid #3498db;
            padding-bottom: 15px;
        }}
        .content {{
            display: flex;
            gap: 30px;
            flex-wrap: wrap;
        }}
        .graph-container {{
            flex: 2;
            min-width: 600px;
        }}
        .sidebar {{
            flex: 1;
            min-width: 300px;
        }}
        svg {{
            width: 100%;
            height: auto;
            border: 2px solid #ecf0f1;
            border-radius: 8px;
            background: #f8f9fa;
        }}
        .legend {{
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        .legend h3 {{ margin-top: 0; color: #2c3e50; }}
        .legend-item {{
            display: flex;
            align-items: center;
            margin: 8px 0;
        }}
        .legend-color {{
            width: 30px;
            height: 4px;
            margin-right: 10px;
        }}
        .legend-circle {{
            width: 20px;
            height: 20px;
            border-radius: 50%;
            margin-right: 10px;
        }}
        .metrics, .trace {{
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        .metrics h3, .trace h3 {{ margin-top: 0; color: #2c3e50; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }}
        th, td {{
            padding: 8px 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{ background: #3498db; color: white; }}
        tr:hover {{ background: #f5f5f5; }}
        code {{
            background: #e8e8e8;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{html.escape(scenario_title)}</h1>
        <div class="content">
            <div class="graph-container">
                <svg viewBox="0 0 {svg_width} {svg_height}" xmlns="http://www.w3.org/2000/svg">
                    {svg_content}
                </svg>
                <div class="legend">
                    <h3>📖 Легенда</h3>
                    <div class="legend-item">
                        <div class="legend-circle" style="background: #3498db;"></div>
                        <span>Обычная вершина</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-circle" style="background: #2ecc71;"></div>
                        <span>Вершина маршрута</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: #95a5a6;"></div>
                        <span>Обычное ребро</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: #27ae60; height: 5px;"></div>
                        <span>Ребро маршрута</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: repeating-linear-gradient(90deg, #e74c3c 0 6px, transparent 6px 10px);"></div>
                        <span>Отфильтрованное ребро (жёсткое ограничение)</span>
                    </div>
                </div>
            </div>
            <div class="sidebar">
                {metrics_html}
                {trace_html}
            </div>
        </div>
    </div>
</body>
</html>'''

    filename = f"{output_dir}/scenario_{hash(scenario_title) % 10000}.html"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html_content)

    return filename