"""Label each day in the animated snake with its GitHub calendar count."""

import json
from datetime import date
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
# Platane's calendar uses a 16-pixel grid and a 2-pixel inset.
CELL_SIZE = 16
INSET = 2

calendar_path, snake_path = map(Path, sys.argv[1:])
calendar = json.loads(calendar_path.read_text(encoding="utf-8"))
weeks = calendar["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

labels = {}
for column, week in enumerate(weeks):
    for day in week["contributionDays"]:
        weekday = day["weekday"]
        count = day["contributionCount"]
        day_date = date.fromisoformat(day["date"])
        position = (column * CELL_SIZE + INSET, weekday * CELL_SIZE + INSET)
        label = "contribution" if count == 1 else "contributions"
        display_date = f"{day_date:%b} {day_date.day}, {day_date.year}"
        labels[position] = f"{display_date} · {count:,} {label}"

ET.register_namespace("", SVG)
snake = ET.parse(snake_path)
root = snake.getroot()
cells = {
    (int(rect.attrib["x"]), int(rect.attrib["y"])): rect
    for rect in root.iter(f"{{{SVG}}}rect")
    if "c" in rect.get("class", "").split()
}
if not cells or cells.keys() != labels.keys():
    sys.exit("The snake and GitHub calendar do not cover the same days.")

for position, cell in cells.items():
    title = ET.SubElement(cell, f"{{{SVG}}}title")
    title.text = labels[position]

style = ET.SubElement(root, f"{{{SVG}}}style")
style.text = ".s { pointer-events: none; } .c:hover { stroke: #fff; }"
snake.write(snake_path, encoding="utf-8")
print(f"Labeled {len(cells)} days in the contribution snake.")
