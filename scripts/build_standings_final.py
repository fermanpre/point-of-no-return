"""Genera data/laliga/standings_final.csv y data/laliga/adjustments.csv.

Fuente: tablas de clasificación de las páginas de temporada de Wikipedia (ya
descargadas en data/wikipedia_cache/ por fetch_relegations.py). Se guardan solo
hechos: posición, partidos, goles, ajustes de puntos y estado final.

Después compara equipo a equipo con lo calculado desde matches.csv (victorias,
empates, derrotas, goles y orden) y avisa de cualquier diferencia.

Uso:
    .venv\\Scripts\\python scripts\\build_standings_final.py
"""

import csv
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_relegations
import laliga_sources as sources
import standings

STANDINGS_PATH = sources.REPOSITORY_ROOT / "data" / "laliga" / "standings_final.csv"
ADJUSTMENTS_PATH = sources.REPOSITORY_ROOT / "data" / "laliga" / "adjustments.csv"

STANDINGS_COLUMNS = [
    "season", "position", "team", "played", "won", "drawn", "lost",
    "goals_for", "goals_against", "adjustment", "points", "status",
]
ADJUSTMENT_REASONS = {
    ("2003-04", "Racing de Santander"): "Alineación indebida de un extranjero (un punto menos)",
    ("2014-15", "Almería"): "Sanción de la LFP (tres puntos menos)",
}

TEAM_POSITION_PATTERN = re.compile(r"\|team(?P<position>\d+)=(?P<code>\w+)")
TEAM_NAME_PATTERN = re.compile(r"\|name_(?P<code>\w+)=(?P<value>\[\[[^\]]+\]\]|[^|\n]+)")
TEAM_STAT_PATTERN = re.compile(r"\|(?P<field>win|draw|loss|gf|ga|adjust_points|status)_(?P<code>\w+)=(?P<value>[^|\n]*)")
TEAM_ORDER_PATTERN = re.compile(r"\|\s*team_order\s*=\s*(?P<codes>[^\n|]+)")
COMMENT_NAME_PATTERN = re.compile(r"\|win_(?P<code>\w+)=[^\n]*?<!--\s*(?P<name>[^>]*?)\s*-->")
LINK_PATTERN = re.compile(r"\[\[(?:[^\]|]+\|)?(?P<label>[^\]]+)\]\]")


def standings_segment(wikitext):
    """Parte de la página anterior a la matriz de resultados (la primera 'match_')."""
    order_match = TEAM_ORDER_PATTERN.search(wikitext)
    order_position = order_match.start() if order_match else -1
    if order_position >= 0:
        table_start = wikitext.rfind("{{#invoke:Sports table", 0, order_position)
        table_end = wikitext.find("\n}}", order_position)
        return wikitext[max(table_start, 0):table_end if table_end >= 0 else len(wikitext)]
    first_match_position = wikitext.find("|match_")
    return wikitext if first_match_position < 0 else wikitext[:first_match_position]


def parse_season_table(wikitext, lookup):
    segment = standings_segment(wikitext)
    comment_name_by_code = {}
    for found in COMMENT_NAME_PATTERN.finditer(segment):
        comment_name_by_code.setdefault(found["code"], found["name"].strip())
    segment = re.sub(r"<!--.*?-->", "", segment, flags=re.S)

    position_by_code = {}
    order_match = TEAM_ORDER_PATTERN.search(segment)
    if order_match:
        codes = [code.strip() for code in order_match["codes"].split(",") if code.strip()]
        for position, code in enumerate(codes, start=1):
            position_by_code[code] = position
    else:
        for found in TEAM_POSITION_PATTERN.finditer(segment):
            position_by_code.setdefault(found["code"], int(found["position"]))

    name_by_code = {}
    for found in TEAM_NAME_PATTERN.finditer(segment):
        value = found["value"].strip()
        link = LINK_PATTERN.search(value)
        label = link["label"].strip() if link else value
        name_by_code.setdefault(found["code"], label)

    for code, comment_name in comment_name_by_code.items():
        name_by_code.setdefault(code, comment_name)

    stats_by_code = {}
    for found in TEAM_STAT_PATTERN.finditer(segment):
        stats_by_code.setdefault(found["code"], {}).setdefault(found["field"], found["value"].strip())

    rows = []
    for code, position in sorted(position_by_code.items(), key=lambda item: item[1]):
        if code not in name_by_code or code not in stats_by_code or "win" not in stats_by_code[code]:
            print(f"   código sin datos de clasificación, se ignora: {code}")
            continue
        wikipedia_name = name_by_code[code]
        canonical_name = lookup.get(fetch_relegations.strip_accents(wikipedia_name).lower())
        if canonical_name is None:
            print(f"   nombre sin alias: {wikipedia_name!r}")
            canonical_name = wikipedia_name
        stats = stats_by_code[code]
        won, drawn, lost = int(stats["win"]), int(stats["draw"]), int(stats["loss"])
        adjustment = int(stats.get("adjust_points", "0") or 0)
        rows.append(
            {
                "position": position,
                "team": canonical_name,
                "played": won + drawn + lost,
                "won": won,
                "drawn": drawn,
                "lost": lost,
                "goals_for": int(stats["gf"]),
                "goals_against": int(stats["ga"]),
                "adjustment": adjustment,
                "points": 3 * won + drawn + adjustment,
                "status": stats.get("status", ""),
            }
        )
    return rows


def compare_with_matches(season, official_rows, season_matches):
    """Compara la tabla oficial con la calculada. Devuelve el número de diferencias."""
    computed = standings.accumulate(season_matches)
    computed_wins = {team: 0 for team in computed}
    computed_draws = {team: 0 for team in computed}
    for match in season_matches:
        if match["home_goals"] > match["away_goals"]:
            computed_wins[match["home_team"]] += 1
        elif match["home_goals"] < match["away_goals"]:
            computed_wins[match["away_team"]] += 1
        else:
            computed_draws[match["home_team"]] += 1
            computed_draws[match["away_team"]] += 1

    differences = 0
    for row in official_rows:
        team = row["team"]
        if team not in computed:
            print(f"   {season}: {team} no está en matches.csv")
            differences += 1
            continue
        entry = computed[team]
        if (
            computed_wins[team] != row["won"]
            or computed_draws[team] != row["drawn"]
            or entry["goals_for"] != row["goals_for"]
            or entry["goals_against"] != row["goals_against"]
        ):
            print(f"   {season}: {team} difiere (oficial {row['won']}-{row['drawn']} "
                  f"{row['goals_for']}:{row['goals_against']}; calculado "
                  f"{computed_wins[team]}-{computed_draws[team]} "
                  f"{entry['goals_for']}:{entry['goals_against']})")
            differences += 1

    adjustments = {row["team"]: row["adjustment"] for row in official_rows if row["adjustment"]}
    computed_order = [team for team, *_ in standings.final_standings(season_matches, adjustments)]
    official_order = [row["team"] for row in sorted(official_rows, key=lambda row: row["position"])]
    if len(computed_order) != len(official_order):
        print(f"   {season}: la tabla oficial tiene {len(official_order)} equipos y la calculada "
              f"{len(computed_order)}; faltan {sorted(set(computed_order) - set(official_order))}")
        return differences + 1
    if computed_order != official_order:
        moved = [
            (position, official, calculated)
            for position, (official, calculated) in enumerate(zip(official_order, computed_order), start=1)
            if official != calculated
        ]
        print(f"   {season}: el orden difiere desde el puesto {moved[0][0]} "
              f"(oficial {moved[0][1]}, calculado {moved[0][2]}); {len(moved)} puestos distintos")
        differences += 1
    return differences


TABLE_TEMPLATE_PATTERN = re.compile(r"\{\{(?P<title>\d{4}[\u2013-]\d{2,4} La Liga table)\}\}")


def load_season_wikitext(season):
    """Texto de la página de la temporada; si la tabla es una plantilla, descarga y usa esa."""
    page_path = fetch_relegations.CACHE_DIRECTORY / f"{season}.wiki"
    wikitext = page_path.read_text(encoding="utf-8", errors="replace")
    template_match = TABLE_TEMPLATE_PATTERN.search(wikitext)
    if "|win_" in wikitext or not template_match:
        return wikitext

    template_path = fetch_relegations.CACHE_DIRECTORY / f"{season}_tabla.wiki"
    if not template_path.exists():
        title = "Template:" + template_match["title"].replace(" ", "_")
        url = fetch_relegations.PAGE_URL.format(title=quote(title))
        request = Request(url, headers={"User-Agent": fetch_relegations.USER_AGENT})
        with urlopen(request, timeout=60) as response:
            template_path.write_bytes(response.read())
        time.sleep(fetch_relegations.PAUSE_BETWEEN_DOWNLOADS_SECONDS)
    return template_path.read_text(encoding="utf-8", errors="replace")


def main():
    lookup = fetch_relegations.canonical_lookup()
    matches_by_season = standings.load_matches_by_season()
    all_rows = []
    all_adjustments = []
    total_differences = 0
    for season in sources.all_season_labels():
        wikitext = load_season_wikitext(season)
        rows = parse_season_table(wikitext, lookup)
        print(f"{season}: {len(rows)} equipos en la tabla")
        total_differences += compare_with_matches(season, rows, matches_by_season[season])
        for row in rows:
            row["season"] = season
            all_rows.append(row)
            if row["adjustment"]:
                reason = ADJUSTMENT_REASONS.get((season, row["team"]), "Ajuste de puntos")
                all_adjustments.append(
                    {"season": season, "team": row["team"], "points": row["adjustment"], "reason": reason}
                )

    with open(STANDINGS_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=STANDINGS_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    with open(ADJUSTMENTS_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["season", "team", "points", "reason"], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(all_adjustments)
    print(f"Escritas {len(all_rows)} filas de clasificación y {len(all_adjustments)} ajustes; "
          f"{total_differences} diferencias con matches.csv")


if __name__ == "__main__":
    main()
