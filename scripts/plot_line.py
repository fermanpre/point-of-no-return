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
import build_tables
import current_fixtures
import fetch_crests
import info_pages
import league_pages
import leagues
import standings
import tracker_pages
import translations

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIRECTORY = leagues.ACTIVE.output_directory
TEMPLATE_PATH = Path(__file__).resolve().parent / "plot_line_template.html"
PAGES_TEMPLATE_PATH = Path(__file__).resolve().parent / "plot_pages_template.html"
STANDINGS_JS_PATH = Path(__file__).resolve().parent / "standings_dialog.js"
FOOTER_PATH = Path(__file__).resolve().parent / "footer_fragment.html"
STANDINGS_CSS_PATH = Path(__file__).resolve().parent / "standings_dialog.css"
CHART_PATH = OUTPUT_DIRECTORY / "line_of_no_return.html"
# Copia que sirve GitHub Pages (origen: rama main, carpeta /docs).
SITE_PATH = leagues.ACTIVE.site_directory / "index.html"
MATCHES_TO_REACH_A_MATCHDAY = 5


def read_rows(file_name):
    with open(OUTPUT_DIRECTORY / file_name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_line():
    """Devuelve {orden: {criterio: [{points, holders, maximum, maximumHolders}, ...]}}.

    Las líneas van un punto más allá del último caso observado: «points» es el mayor total con el
    que nadie se ha salvado (mínimo de un salvado menos uno; -1 si alguien se salvó con cero) y
    «maximum» el menor total con el que nadie ha descendido (máximo de un descendido más uno).
    Los CSV conservan los valores observados y «holders» son los equipos que los marcan.
    """
    line = {}
    for row in read_rows("line_of_no_return.csv"):
        by_criterion = line.setdefault(row["order"], {"deportivo": [], "real": []})
        for criterion in ("deportivo", "real"):
            by_criterion[criterion].append(
                {
                    "points": int(row["min_points_" + criterion]) - 1,
                    "holders": row["holders_" + criterion].split(" | "),
                    "maximum": int(row["max_relegated_" + criterion]) + 1,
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

    def shifted(text, offset):
        return int(text) + offset if text else None

    def names(text):
        return text.split(" | ") if text else []

    true_line = []
    for row in read_rows("true_line.csv"):
        true_line.append(
            {
                "trueMin": shifted(row["true_min"], -1), "trueMinHolders": names(row["holders_true_min"]),
                "trueMax": shifted(row["true_max"], 1), "trueMaxHolders": names(row["holders_true_max"]),
                "recovery": number(row["recovery_stuck"]), "recoveryHolders": names(row["holders_recovery_stuck"]),
                "slip": number(row["slip_without_entering"]),
                "slipHolders": names(row["holders_slip_without_entering"]),
            }
        )
    return true_line


def current_standings_rows():
    """Partidos y clasificación tras cada jornada de la temporada en curso: (temporada, partidos, filas).

    Llega hasta la misma jornada que las trayectorias de «add_current_season». Devuelve None si no
    hay partidos jugados.
    """
    path = leagues.ACTIVE.data_directory / "current_season.csv"
    if not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as handle:
        matches = list(csv.DictReader(handle))
    if not matches:
        return None
    for match in matches:
        match["matchday"] = match["away_matchday"] = int(match["matchday"])
        match["home_goals"] = int(match["home_goals"])
        match["away_goals"] = int(match["away_goals"])
    played_by_matchday = Counter(match["matchday"] for match in matches)
    current_matchday = max(matchday for matchday, played in played_by_matchday.items()
                           if played >= MATCHES_TO_REACH_A_MATCHDAY)
    season = matches[0]["season"]
    all_teams = sorted({match[side] for match in matches for side in ("home_team", "away_team")})
    rows = []
    for matchday in range(1, current_matchday + 1):
        played_matches = standings.played_up_to(matches, matchday)
        overall = standings.accumulate(played_matches)
        matches_played = Counter()
        for match in played_matches:
            matches_played.update(match[side] for side, counts in
                                  (("home_team", match["counts_home"]), ("away_team", match["counts_away"])) if counts)
        ranking = build_tables.provisional_ranking(played_matches)
        ranking += [team for team in all_teams if team not in ranking]
        for position, team in enumerate(ranking, start=1):
            entry = overall.get(team, {"goals_for": 0, "goals_against": 0})
            rows.append({"season": season, "matchday": matchday, "position": position, "team": team,
                         "played": matches_played[team], "goals_for": entry["goals_for"],
                         "goals_against": entry["goals_against"]})
    return season, matches, rows


def load_standings(include_current=False):
    """Clasificación de cada temporada tras cada jornada oficial, en forma compacta.

    Devuelve {temporada: {teams, order, played, goalsFor, goalsAgainst, matches}}: «teams» son los
    equipos por orden alfabético; «order[j]» son sus índices del primero al último tras la
    jornada j + 1; «played», «goalsFor» y «goalsAgainst» son listas por equipo y jornada. Los puntos
    salen de las trayectorias. «matches» son los partidos, para las victorias, empates, derrotas y
    la racha: [local, visitante, goles local, goles visitante, jornada local, jornada visitante].
    """
    rows_by_season = {}
    for row in read_rows("standings_by_matchday.csv"):
        rows_by_season.setdefault(row["season"], []).append(row)
    matches_by_season = standings.load_matches_by_season()
    current = current_standings_rows() if include_current else None
    if current:
        season, matches_by_season[season], rows_by_season[season] = current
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
                                       "goalsFor": goals_for, "goalsAgainst": goals_against,
                                       "matches": [[index_of[match["home_team"]], index_of[match["away_team"]],
                                                    match["home_goals"], match["away_goals"],
                                                    match["matchday"], match["away_matchday"]]
                                                   for match in matches_by_season[season]]}
    return standings_by_season


def load_final_standings():
    """Clasificación final de cada temporada histórica: {temporada: [[equipo, puntos], ...]}, del 1.º al 20.º."""
    path = leagues.ACTIVE.history_directory / "standings_final.csv"
    entries_by_season = {}
    with open(path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            entries_by_season.setdefault(row["season"], []).append(
                (int(row["position"]), row["team"], int(row["points"])))
    finals = {}
    for season, entries in entries_by_season.items():
        entries.sort()
        finals[season] = [[team, points] for position, team, points in entries]
    return finals


def correct_final_points(finals, trajectories_by_games):
    """Sustituye los puntos finales por los calculados a partir de los partidos.

    Coinciden con los de la clasificación de Wikipedia salvo en un error de esa fuente ya
    comprobado (Espanyol 2000-01, que figura con 52 y tiene 50), que se corrige aquí.
    """
    for season, table in finals.items():
        for entry in table:
            entry[1] = trajectories_by_games[entry[0] + " " + season]["points"][-1]


def build_team_seasons(trajectories_by_games, finals):
    """Una fila por equipo y temporada histórica: [temporada, equipo, resultado, puesto final, puntos por partido]."""
    team_seasons = []
    for key, trajectory in trajectories_by_games.items():
        season = key[-7:]
        team = key[:-8]
        final_teams = [entry[0] for entry in finals[season]]
        team_seasons.append([season, team, trajectory["outcome"],
                             final_teams.index(team) + 1, trajectory["points"]])
    team_seasons.sort(key=lambda row: (row[0], row[3]))
    return team_seasons


def compact_line_by_games(line_by_games):
    """Línea roja (nadie salvado) y verde (nadie descendido) tras cada partido, por criterio."""
    compact = {}
    for criterion in ("deportivo", "real"):
        compact[criterion] = []
        for item in line_by_games[criterion]:
            compact[criterion].append([item["points"], item["maximum"]])
    return compact


def load_current_tracker():
    """Datos de la temporada en curso para el seguimiento: partidos de cada equipo y clasificación actual."""
    path = leagues.ACTIVE.data_directory / "current_season.csv"
    if not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        return None
    played_matches = []
    team_matches = {}
    table = {}
    for row in sorted(rows, key=lambda row: (row["date"], int(row["matchday"]))):
        match = {"home_team": row["home_team"], "away_team": row["away_team"],
                 "home_goals": int(row["home_goals"]), "away_goals": int(row["away_goals"])}
        played_matches.append(match)
        sides = ((match["home_team"], match["away_team"], match["home_goals"], match["away_goals"], 1),
                 (match["away_team"], match["home_team"], match["away_goals"], match["home_goals"], 0))
        for team, opponent, goals_for, goals_against, is_home in sides:
            team_matches.setdefault(team, []).append(
                [row["date"], int(row["matchday"]), opponent, is_home, goals_for, goals_against])
            entry = table.setdefault(team, {"team": team, "played": 0, "won": 0, "drawn": 0, "lost": 0,
                                            "goalsFor": 0, "goalsAgainst": 0, "points": 0})
            entry["played"] += 1
            entry["goalsFor"] += goals_for
            entry["goalsAgainst"] += goals_against
            points = standings.match_points(goals_for, goals_against)
            entry["points"] += points
            if points == standings.POINTS_FOR_WIN:
                entry["won"] += 1
            elif points == standings.POINTS_FOR_DRAW:
                entry["drawn"] += 1
            else:
                entry["lost"] += 1
    ranking = build_tables.provisional_ranking(played_matches)
    return {
        "season": rows[0]["season"],
        "lastDate": max(row["date"] for row in rows),
        "teams": team_matches,
        "table": [table[team] for team in ranking],
    }


def load_remaining_fixtures():
    """Partidos que faltan: [jornada, fecha, hora, local, visitante, exacto], con exacto = 1 si la fecha y la hora son las reales."""
    fixtures = []
    for row in current_fixtures.read_fixtures():
        fixtures.append([int(row["matchday"]), row["date"], row["time"],
                         row["home_team"], row["away_team"], int(row["exact"])])
    return fixtures


def build_head_to_head(current_teams):
    """Enfrentamientos directos entre los equipos de la temporada en curso desde 1997-98.

    Devuelve {"A|B": {"record": [victorias de A, empates, victorias de B], "last": [...]}}, con A y B por
    orden alfabético; «last» son los cinco últimos partidos, del más reciente al más antiguo, como
    [fecha, temporada, local, visitante, goles del local, goles del visitante].
    """
    all_matches = []
    for season_matches in standings.load_matches_by_season().values():
        all_matches.extend(season_matches)
    current_path = leagues.ACTIVE.data_directory / "current_season.csv"
    if current_path.exists():
        with open(current_path, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                row["home_goals"] = int(row["home_goals"])
                row["away_goals"] = int(row["away_goals"])
                all_matches.append(row)
    meetings_by_pair = {}
    for match in all_matches:
        if match["home_team"] not in current_teams or match["away_team"] not in current_teams:
            continue
        pair = "|".join(sorted([match["home_team"], match["away_team"]]))
        meetings_by_pair.setdefault(pair, []).append(match)
    head_to_head = {}
    for pair, meetings in meetings_by_pair.items():
        first_team = pair.split("|")[0]
        wins_of_first = draws = wins_of_second = 0
        for meeting in meetings:
            goals_of_first = meeting["home_goals"] if meeting["home_team"] == first_team else meeting["away_goals"]
            goals_of_second = meeting["away_goals"] if meeting["home_team"] == first_team else meeting["home_goals"]
            if goals_of_first > goals_of_second:
                wins_of_first += 1
            elif goals_of_first == goals_of_second:
                draws += 1
            else:
                wins_of_second += 1
        meetings.sort(key=lambda meeting: meeting["date"], reverse=True)
        last = [[meeting["date"], meeting["season"], meeting["home_team"], meeting["away_team"],
                 meeting["home_goals"], meeting["away_goals"]] for meeting in meetings[:5]]
        head_to_head[pair] = {"record": [wins_of_first, draws, wins_of_second], "last": last}
    return head_to_head


def with_footer(template):
    """Inserta el pie común (licencia, privacidad, acerca de, autor, enlaces, cerveza y GitHub)."""
    return template.replace("__FOOTER__", FOOTER_PATH.read_text(encoding="utf-8"))


def write_info_pages(main_template):
    """Escribe las páginas informativas en output/laliga y en docs, con el pie común."""
    footer_html = FOOTER_PATH.read_text(encoding="utf-8")
    for directory, main_href in ((OUTPUT_DIRECTORY, "line_of_no_return.html"), (SITE_PATH.parent, "index.html")):
        directory.mkdir(parents=True, exist_ok=True)
        for file_name, builder in info_pages.PAGES.items():
            html = info_pages.build_info_page(main_template, footer_html, builder, main_href)
            html = translations.localise(html, "laliga", file_name)
            (directory / file_name).write_text(html, encoding="utf-8")


def with_standings_dialog(template):
    """Inserta el diálogo de clasificación compartido (estilos y código) en una plantilla."""
    return (template.replace("__STANDINGS_CSS__", STANDINGS_CSS_PATH.read_text(encoding="utf-8").rstrip("\n"))
            .replace("__STANDINGS_JS__", fetch_crests.crests_script() + STANDINGS_JS_PATH.read_text(encoding="utf-8")))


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
    path = leagues.ACTIVE.data_directory / "current_season.csv"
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
    """Escribe las páginas «punto de no retorno» y «punto máximo de retorno».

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
            directory.mkdir(parents=True, exist_ok=True)
            html = (template.replace("__DATA__", serialized)
                    .replace("__PAGE__", page)
                    .replace("__MAIN_HREF__", main_href))
            league_pages.write_page(directory / file_name, html)


def write_tracker_pages(main_template, data, team_seasons, finals):
    """Escribe las páginas «Seguimiento» (equipos de la temporada en curso) e «Historial» (17.º frente a 18.º)."""
    current = load_current_tracker()
    tracker_data = {
        "line": compact_line_by_games(data["line"]["partidos"]),
        "teamSeasons": team_seasons,
        "relegatedKinds": {"deportivo": sorted(build_tables.KINDS_RELEGATED_ON_THE_PITCH),
                           "real": sorted(build_tables.KINDS_RELEGATED_IN_REALITY)},
        "current": current,
        "fixtures": load_remaining_fixtures(),
        "headToHead": build_head_to_head(set(current["teams"])) if current else {},
    }
    history_data = {"finals": finals}
    footer_html = FOOTER_PATH.read_text(encoding="utf-8")
    for directory, main_href in ((OUTPUT_DIRECTORY, "line_of_no_return.html"), (SITE_PATH.parent, "index.html")):
        directory.mkdir(parents=True, exist_ok=True)
        tracker_pages.write_pages(directory, main_template, footer_html, main_href, tracker_data, history_data)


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
        "standings": load_standings(include_current=True),
        "trajectories": {
            "jornada": load_trajectories("points_by_matchday.csv", "matchday"),
            "partidos": load_trajectories("points_by_games_played.csv", games_column),
        },
    }
    finals = load_final_standings()
    correct_final_points(finals, data["trajectories"]["partidos"])
    team_seasons = build_team_seasons(data["trajectories"]["partidos"], finals)
    data["current"] = add_current_season(data["trajectories"])
    main_template_text = TEMPLATE_PATH.read_text(encoding="utf-8")
    template = with_footer(with_standings_dialog(main_template_text))
    # Los márgenes y movimientos solo los usan las páginas de no retorno y máximo de retorno.
    main_data = {key: value for key, value in data.items() if key not in ("margins", "movements")}
    page = template.replace("__DATA__", json.dumps(main_data, ensure_ascii=False, separators=(",", ":")))
    league_pages.write_page(CHART_PATH, page)
    write_threshold_pages(data)
    # Las páginas informativas son comunes: solo las genera la Primera División.
    if leagues.ACTIVE.key == "laliga":
        write_info_pages(main_template_text)
    write_tracker_pages(main_template_text, data, team_seasons, finals)
    SITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    league_pages.write_page(SITE_PATH, page)
    if sys.stdout is not None:
        print("Escrito", CHART_PATH)


if __name__ == "__main__":
    main()
