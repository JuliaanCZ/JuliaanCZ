import json
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

SVG = "http://www.w3.org/2000/svg"
MONTHS = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")
WEEKDAYS = ("Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb")

ET.register_namespace("", SVG)


def element(parent, tag, text=None, **attributes):
    node = ET.SubElement(parent, f"{{{SVG}}}{tag}", {k: str(v) for k, v in attributes.items()})
    node.text = text
    return node


def annotate(path, calendar, dark):
    root = ET.parse(path).getroot()
    min_x, _, original_width, _ = map(int, root.attrib["viewBox"].split())
    right = min_x + original_width

    # The pinned snake renderer uses 16-unit columns/rows and a 2-unit inset.
    cells = {
        (int(rect.attrib["x"]), int(rect.attrib["y"]))
        for rect in root.findall(f"{{{SVG}}}rect")
        if rect.get("class", "").split()[:1] == ["c"]
    }
    weeks = calendar["weeks"]
    expected_cells = {
        (16 * column + 2, 16 * day["weekday"] + 2)
        for column, week in enumerate(weeks)
        for day in week["contributionDays"]
    }
    if not expected_cells or cells != expected_cells:
        raise ValueError("La cuadrícula SVG no coincide con el calendario de GitHub.")

    left, top, bottom = -60, -66, 157
    width, height = right - left, bottom - top
    root.attrib.update(viewBox=f"{left} {top} {width} {height}", width=str(width), height=str(height))

    background, border, title, muted = (
        ("#101211", "#383d39", "#f9fafb", "#c1c9c3")
        if dark else ("#ffffff", "#d0d7d2", "#162019", "#425047")
    )
    panel = ET.Element(f"{{{SVG}}}rect", {
        "x": str(left + 1), "y": str(top + 1),
        "width": str(width - 2), "height": str(height - 2),
        "rx": "16", "fill": background, "stroke": border,
    })
    root.insert(0, panel)
    description = root.find(f"{{{SVG}}}desc")
    description.text = (
        "Calendario de GitHub. Cada columna es una semana y cada fila, un día. "
        "El verde indica intensidad de actividad. Animación generada con Platane/snk."
    )
    element(root, "style", """
      .u { display: none; }
      @media (prefers-reduced-motion: reduce) {
        .c { animation: none !important; }
        .s { display: none; }
      }
    """)

    labels = element(root, "g", fill=muted, **{
        "font-family": "system-ui, sans-serif", "font-size": 12, "pointer-events": "none",
    })
    element(labels, "text", "Últimos 12 meses", x=-36, y=-38, fill=title,
            **{"font-weight": 650, "font-size": 18})
    total = f'{calendar["totalContributions"]:,}'.replace(",", ".")
    count_label = "contribución" if calendar["totalContributions"] == 1 else "contribuciones"
    element(labels, "text", f"{total} {count_label}", x=right - 22, y=-38,
            **{"text-anchor": "end", "font-size": 14})
    for row, label in enumerate(WEEKDAYS):
        element(labels, "text", label, x=-10, y=12 + 16 * row, **{"text-anchor": "end"})

    # Label the first visible column for each month, avoiding adjacent labels
    # when a partial month is followed immediately by the next one.
    month_starts = {}
    for column, week in enumerate(weeks):
        for day in week["contributionDays"]:
            current = date.fromisoformat(day["date"])
            month_starts.setdefault((current.year, current.month), column)
    positions = list(month_starts.items())
    for index, ((year, month), column) in enumerate(positions):
        if index + 1 < len(positions) and positions[index + 1][1] - column < 2:
            continue
        label = f"Ene {year}" if month == 1 else MONTHS[month - 1]
        element(labels, "text", label, x=min(16 * column + 2, right - 52), y=-12)

    legend_start = right - 178
    element(labels, "text", "Menos", x=legend_start, y=139)
    for level in range(5):
        element(labels, "rect", x=legend_start + 44 + level * 15, y=128,
                width=12, height=12, rx=2, style=f"fill:var(--c{level})")
    element(labels, "text", "Más", x=legend_start + 123, y=139)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    calendar_file, svg_dir = map(Path, sys.argv[1:])
    contribution_calendar = json.loads(calendar_file.read_text(encoding="utf-8"))
    annotate(svg_dir / "contribuciones-claro.svg", contribution_calendar, dark=False)
    annotate(svg_dir / "contribuciones-oscuro.svg", contribution_calendar, dark=True)
