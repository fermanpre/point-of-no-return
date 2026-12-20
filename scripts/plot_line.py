"""Genera output/laliga/line_of_no_return.html (y su copia docs/index.html para GitHub Pages)
a partir de las tablas de salida.

El HTML es autocontenido (datos, estilos y código dentro), así que se abre con doble clic.

Uso:
    python scripts\\plot_line.py
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import info_pages
import standings

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIRECTORY = REPOSITORY_ROOT / "output" / "laliga"
TEMPLATE_PATH = Path(__file__).resolve().parent / "plot_line_template.html"
PAGES_TEMPLATE_PATH = Path(__file__).resolve().parent / "plot_pages_template.html"
STANDINGS_JS_PATH = Path(__file__).resolve().parent / "standings_dialog.js"
FOOTER_PATH = Path(__file__).resolve().parent / "footer_fragment.html"
STANDINGS_CSS_PATH = Path(__file__).resolve().parent / "standings_dialog.css"
CHART_PATH = OUTPUT_DIRECTORY / "line_of_no_return.html"
# Copia que sirve GitHub Pages (origen: rama main, carpeta /docs).
SITE_PATH = REPOSITORY_ROOT / "docs" / "index.html"
MATCHES_TO_REACH_A_MATCHDAY = 5


def read_rows(file_name):
    with open(OUTPUT_DIRECTORY / file_name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_line():
    """Devuelve {orden: {criterio: [{points, holders}, ...]}}."""
    line = {}
    for row in read_rows("line_of_no_return.csv"):
        by_criterion = line.setdefault(row["order"], {"deportivo": [], "real": []})
        for criterion in ("deportivo", "real"):
            by_criterion[criterion].append(
                {
                    "points": int(row["min_points_" + criterion]),
                    "holders": row["holders_" + criterion].split(" | "),
                    "maximum": int(row["max_relegated_" + criterion]),
                    "maximumHolders": row["holders_relegated_" + criterion].split(" | "),
                }
            )
    return line


def load_margins():
    """Devuelve {criterio: [{margin, marginHolders, deficit, deficitHolders}, ...]}."""
    margins = {"deportivo": [], "real": []}
    for row in read_rows("margins.csv"):
        for criterion, items in margins.items():
            items.append(
                {
                    "margin": int(row["margin_relegated_" + criterion]),
                    "marginHolders": row["holders_margin_relegated_" + criterion].split(" | "),
                    "deficit": int(row["deficit_saved_" + criterion]),
                    "deficitHolders": row["holders_deficit_saved_" + criterion].split(" | "),
                }
            )
    return margins


def load_movements():
    """Devuelve {criterio: [{fell, fellHolders, escaped, escapedHolders}, ...]}, con None sin dato."""
    movements = {"deportivo": [], "real": []}
    for row in read_rows("movements.csv"):
        for criterion, items in movements.items():
            item = {}
            for name, column in (("fell", "margin_fell_saved_"), ("escaped", "deficit_escaped_relegated_")):
                item[name] = int(row[column + criterion]) if row[column + criterion] else None
                item[name + "Holders"] = row["holders_" + column + criterion].split(" | ") if row[column + criterion] else []
            items.append(item)
    return movements


def load_true_line():
    """Devuelve una lista de 38 elementos con las líneas «true» y las recuperaciones de cada jornada."""
    def number(text):
        return int(text) if text else None

    def names(text):
        return text.split(" | ") if text else []

    true_line = []
    for row in read_rows("true_line.csv"):
        true_line.append(
            {
                "trueMin": number(row["true_min"]), "trueMinHolders": names(row["holders_true_min"]),
                "trueMax": number(row["true_max"]), "trueMaxHolders": names(row["holders_true_max"]),
                "recovery": number(row["recovery_stuck"]), "recoveryHolders": names(row["holders_recovery_stuck"]),
                "slip": number(row["slip_without_entering"]),
                "slipHolders": names(row["holders_slip_without_entering"]),
            }
        )
    return true_line


def load_standings():
    """Clasificación de cada temporada tras cada jornada oficial, en forma compacta.

    Devuelve {temporada: {teams, order, played, goalsFor, goalsAgainst}}: «teams» son los
    equipos por orden alfabético; «order[j]» son sus índices del primero al último tras la
    jornada j + 1; el resto son listas por equipo y jornada. Los puntos salen de las trayectorias.
    """
    rows_by_season = {}
    for row in read_rows("standings_by_matchday.csv"):
        rows_by_season.setdefault(row["season"], []).append(row)
    standings_by_season = {}
    for season, rows in rows_by_season.items():
        teams = sorted({row["team"] for row in rows})
        index_of = {team: index for index, team in enumerate(teams)}
        matchdays = max(int(row["matchday"]) for row in rows)
        order = [[] for _ in range(matchdays)]
        played = [[0] * matchdays for _ in teams]
        goals_for = [[0] * matchdays for _ in teams]
        goals_against = [[0] * matchdays for _ in teams]
        for row in sorted(rows, key=lambda row: (int(row["matchday"]), int(row["position"]))):
            matchday_index = int(row["matchday"]) - 1
            team_index = index_of[row["team"]]
            order[matchday_index].append(team_index)
            played[team_index][matchday_index] = int(row["played"])
            goals_for[team_index][matchday_index] = int(row["goals_for"])
            goals_against[team_index][matchday_index] = int(row["goals_against"])
        standings_by_season[season] = {"teams": teams, "order": order, "played": played,
                                       "goalsFor": goals_for, "goalsAgainst": goals_against}
    return standings_by_season


def with_footer(template):
    """Inserta el pie común (licencia, privacidad, acerca de, autor, enlaces, cerveza y GitHub)."""
    return template.replace("__FOOTER__", FOOTER_PATH.read_text(encoding="utf-8"))


def write_info_pages(main_template):
    """Escribe las páginas informativas en output/laliga y en docs, con el pie común."""
    footer_html = FOOTER_PATH.read_text(encoding="utf-8")
    for directory, main_href in ((OUTPUT_DIRECTORY, "line_of_no_return.html"), (SITE_PATH.parent, "index.html")):
        directory.mkdir(exist_ok=True)
        for file_name, builder in info_pages.PAGES.items():
            html = info_pages.build_info_page(main_template, footer_html, builder, main_href)
            (directory / file_name).write_text(html, encoding="utf-8")


def with_standings_dialog(template):
    """Inserta el diálogo de clasificación compartido (estilos y código) en una plantilla."""
    return (template.replace("__STANDINGS_CSS__", STANDINGS_CSS_PATH.read_text(encoding="utf-8").rstrip("\n"))
            .replace("__STANDINGS_JS__", STANDINGS_JS_PATH.read_text(encoding="utf-8")))


def load_trajectories(file_name, position_column):
    """Devuelve {"temporada equipo": {points, outcome}}, con la misma clave que los «holders»."""
    rows = read_rows(file_name)
    rows.sort(key=lambda row: (row["season"], row["team"], int(row[position_column])))
    trajectories = {}
    for row in rows:
        key = row["team"] + " " + row["season"]
        trajectory = trajectories.setdefault(key, {"points": [], "outcome": row["outcome"]})
        trajectory["points"].append(int(row["points"]))
    return trajectories


def add_current_season(trajectories):
    """Añade a las trayectorias los equipos de la temporada en curso. Devuelve su etiqueta."""
    path = REPOSITORY_ROOT / "data" / "laliga" / "current_season.csv"
    if not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as handle:
        matches = list(csv.DictReader(handle))
    if not matches:
        return None
    # La jornada en curso es la más alta con al menos la mitad de sus partidos jugados: un
    # partido adelantado suelto no alarga la línea.
    played_by_matchday = Counter(int(match["matchday"]) for match in matches)
    current_matchday = max(
        matchday for matchday, played in played_by_matchday.items()
        if played >= MATCHES_TO_REACH_A_MATCHDAY
    )
    by_team = {}
    for match in sorted(matches, key=lambda match: (match["date"], int(match["matchday"]))):
        home_goals = int(match["home_goals"])
        away_goals = int(match["away_goals"])
        for team, goals_for, goals_against in (
            (match["home_team"], home_goals, away_goals),
            (match["away_team"], away_goals, home_goals),
        ):
            points = standings.match_points(goals_for, goals_against)
            by_team.setdefault(team, []).append((int(match["matchday"]), points))
    season = matches[0]["season"]
    for team, played in by_team.items():
        by_matchday = [
            sum(points for matchday, points in played if matchday <= limit)
            for limit in range(1, current_matchday + 1)
        ]
        by_games = [sum(points for _, points in played[:count]) for count in range(1, len(played) + 1)]
        key = team + " " + season
        advanced = [
            {"matchday": matchday, "points": points}
            for matchday, points in played if matchday > current_matchday
        ]
        trajectories["jornada"][key] = {"points": by_matchday, "outcome": "en curso", "advanced": advanced}
        trajectories["partidos"][key] = {"points": by_games, "outcome": "en curso"}
    return {"season": season, "lastDate": max(match["date"] for match in matches)}


def write_threshold_pages(data):
    """Escribe las páginas «punto de no retorno» y «punto de máximo retorno».

    Cada una va en output/laliga (enlace a la principal: line_of_no_return.html) y en docs
    (enlace a la principal: index.html). Solo usan el orden por jornada oficial.
    """
    page_data = {
        "line": data["line"]["jornada"],
        "trueLine": data["trueLine"],
        "margins": data["margins"],
        "movements": data["movements"],
        "trajectories": {"jornada": data["trajectories"]["jornada"]},
        "standings": data["standings"],
        "current": data["current"],
    }
    template = with_footer(with_standings_dialog(PAGES_TEMPLATE_PATH.read_text(encoding="utf-8")))
    serialized = json.dumps(page_data, ensure_ascii=False, separators=(",", ":"))
    for page, file_name in (("min", "no_return.html"), ("max", "max_return.html")):
        for directory, main_href in ((OUTPUT_DIRECTORY, "line_of_no_return.html"), (SITE_PATH.parent, "index.html")):
            directory.mkdir(exist_ok=True)
            html = (template.replace("__DATA__", serialized)
                    .replace("__PAGE__", page)
                    .replace("__MAIN_HREF__", main_href))
            (directory / file_name).write_text(html, encoding="utf-8")


def main():
    matchday_columns = read_rows("points_by_games_played.csv")[0].keys()
    games_column = next(
        name for name in matchday_columns
        if name not in ("season", "team", "points", "outcome")
    )
    data = {
        "line": load_line(),
        "margins": load_margins(),
        "movements": load_movements(),
        "trueLine": load_true_line(),
        "standings": load_standings(),
        "trajectories": {
            "jornada": load_trajectories("points_by_matchday.csv", "matchday"),
            "partidos": load_trajectories("points_by_games_played.csv", games_column),
        },
    }
    data["current"] = add_current_season(data["trajectories"])
    main_template_text = TEMPLATE_PATH.read_text(encoding="utf-8")
    template = with_footer(with_standings_dialog(main_template_text))
    # Los márgenes y movimientos solo los usan las páginas de no retorno y de máximo retorno.
    main_data = {key: value for key, value in data.items() if key not in ("margins", "movements")}
    page = template.replace("__DATA__", json.dumps(main_data, ensure_ascii=False, separators=(",", ":")))
    CHART_PATH.write_text(page, encoding="utf-8")
    write_threshold_pages(data)
    write_info_pages(main_template_text)
    SITE_PATH.parent.mkdir(exist_ok=True)
    SITE_PATH.write_text(page, encoding="utf-8")
    if sys.stdout is not None:
        print("Escrito", CHART_PATH)


if __name__ == "__main__":
    main()
