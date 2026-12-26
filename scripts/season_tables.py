"""Utilidades comunes a los generadores de datos de cada liga."""

import csv
import re

TEAMS_PER_SEASON = 20


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_wikipedia_table(raw_directory, season, canonical):
    """Clasificación final según la plantilla {{#invoke:Sports table}} del artículo de la temporada."""
    text = (raw_directory / "wikipedia" / f"{season}.txt").read_text(encoding="utf-8")
    start = re.search(r"#invoke:\s*sports table", text, re.IGNORECASE).start()
    end = text.index("\n}}", start)
    block = text[start:end]
    order = re.search(r"\|\s*team_order\s*=\s*([A-Z0-9_, ]+)", block)
    if order:
        codes = [code.strip() for code in order.group(1).split(",") if code.strip()]
    else:
        numbered = re.findall(r"\|\s*team(\d+)\s*=\s*([A-Z0-9_]+)", block)
        codes = [code for _, code in sorted(numbered, key=lambda item: int(item[0]))]

    def value(name, code, default=None):
        found = re.search(rf"\|\s*{name}_{code}\s*=\s*([−–+-]?\d+)", block)
        if found is None:
            return default
        return int(found.group(1).replace("−", "-").replace("–", "-"))

    table = []
    for position, code in enumerate(codes, start=1):
        link = re.search(rf"\|\s*name_{code}\s*=\s*\[\[(?:[^\]|]*\|)?([^\]|]+)\]\]", block)
        won, drawn, lost = value("win", code), value("draw", code), value("loss", code)
        adjustment = value("adjust_points", code, 0)
        table.append({
            "season": season, "position": position, "team": canonical(link.group(1)),
            "played": won + drawn + lost, "won": won, "drawn": drawn, "lost": lost,
            "goals_for": value("gf", code), "goals_against": value("ga", code),
            "adjustment": adjustment, "points": 3 * won + drawn + adjustment, "status": "",
        })
    if len(table) != TEAMS_PER_SEASON:
        raise ValueError(f"{season}: la clasificación de Wikipedia tiene {len(table)} equipos")
    return table
