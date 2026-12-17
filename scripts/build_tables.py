"""Genera las tablas de salida en output/laliga/.

- points_by_matchday.csv: puntos acumulados por equipo tras la jornada oficial k, es
  decir, la suma de los partidos cuya jornada es 1..k, se hayan jugado cuando se hayan
  jugado.
- points_by_games_played.csv: puntos acumulados por equipo tras su partido n-ésimo en
  orden cronológico real.
- line_of_no_return.csv: para cada jornada o partido n, el mínimo de puntos acumulados
  entre los equipos que acabaron salvándose, con el equipo y la temporada que lo logran;
  y el máximo de puntos entre los equipos que acabaron descendiendo (columnas
  max_relegated_*).

Los ajustes de puntos (sanciones) se aplican solo en la última jornada o partido de la
temporada: no se conoce con precisión en qué punto de la temporada se aplicaron.

Dos criterios de «salvarse»:
- deportivo: no bajar en el campo (descenso de campo o play-off perdido). Elche 2014-15
  cuenta como salvado y Eibar 2014-15 como descendido.
- real: no bajar de categoría. Elche 2014-15 descendido y Eibar 2014-15 salvado.

Uso:
    .venv\\Scripts\\python scripts\\build_tables.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources
import standings

DATA_DIRECTORY = sources.REPOSITORY_ROOT / "data" / "laliga"
OUTPUT_DIRECTORY = sources.REPOSITORY_ROOT / "output" / "laliga"
RELEGATED_PATH = DATA_DIRECTORY / "relegated.csv"
ADJUSTMENTS_PATH = DATA_DIRECTORY / "adjustments.csv"

KINDS_RELEGATED_IN_REALITY = {"campo", "play-off", "administrativo"}
KINDS_RELEGATED_ON_THE_PITCH = {"campo", "play-off", "salvado_administrativo"}
MATCHES_PER_TEAM = 38


def load_relegation_kinds():
    """Devuelve {(temporada, equipo): tipo}."""
    kinds = {}
    with open(RELEGATED_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            kinds[(row["season"], row["team"])] = row["kind"]
    return kinds


def load_adjustments():
    """Devuelve {(temporada, equipo): puntos}."""
    adjustments = {}
    with open(ADJUSTMENTS_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            adjustments[(row["season"], row["team"])] = int(row["points"])
    return adjustments


def team_matches(season_matches):
    """Devuelve {equipo: [(partido, puntos_del_equipo)]} para la temporada."""
    by_team = {}
    for match in season_matches:
        home_points = standings.match_points(match["home_goals"], match["away_goals"])
        away_points = standings.match_points(match["away_goals"], match["home_goals"])
        by_team.setdefault(match["home_team"], []).append((match, home_points))
        by_team.setdefault(match["away_team"], []).append((match, away_points))
    return by_team


def cumulative_by_matchday(matches_of_team):
    """Lista de 38 puntos acumulados, uno por jornada oficial."""
    points_by_matchday = {match["matchday"]: points for match, points in matches_of_team}
    cumulative = []
    running_total = 0
    for matchday in range(1, MATCHES_PER_TEAM + 1):
        running_total += points_by_matchday[matchday]
        cumulative.append(running_total)
    return cumulative


def cumulative_by_games_played(matches_of_team):
    """Lista de (fecha, jornada, puntos acumulados) en orden cronológico real."""
    ordered = sorted(matches_of_team, key=lambda item: (item[0]["date"], item[0]["matchday"]))
    cumulative = []
    running_total = 0
    for match, points in ordered:
        running_total += points
        cumulative.append((match["date"], match["matchday"], running_total))
    return cumulative


def is_saved(kind, kinds_relegated):
    return kind not in kinds_relegated


def find_minimum(candidates):
    """candidates: lista de (puntos, temporada, equipo). Devuelve (mínimo, texto de empates)."""
    minimum = min(points for points, _, _ in candidates)
    holders = sorted((season, team) for points, season, team in candidates if points == minimum)
    holders_text = " | ".join(f"{team} {season}" for season, team in holders)
    return minimum, holders_text


def find_maximum(candidates):
    """Como find_minimum, pero devuelve el máximo."""
    maximum = max(points for points, _, _ in candidates)
    holders = sorted((season, team) for points, season, team in candidates if points == maximum)
    holders_text = " | ".join(f"{team} {season}" for season, team in holders)
    return maximum, holders_text


def main():
    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    matches_by_season = standings.load_matches_by_season()
    relegation_kinds = load_relegation_kinds()
    adjustments = load_adjustments()

    matchday_rows = []
    games_played_rows = []
    matchday_candidates = {"deportivo": {}, "real": {}}
    games_played_candidates = {"deportivo": {}, "real": {}}
    matchday_relegated = {"deportivo": {}, "real": {}}
    games_played_relegated = {"deportivo": {}, "real": {}}

    for season in sources.all_season_labels():
        for team, matches_of_team in sorted(team_matches(matches_by_season[season]).items()):
            kind = relegation_kinds.get((season, team), "salvado")
            adjustment = adjustments.get((season, team), 0)
            saved_on_the_pitch = is_saved(kind, KINDS_RELEGATED_ON_THE_PITCH)
            saved_in_reality = is_saved(kind, KINDS_RELEGATED_IN_REALITY)

            by_matchday = cumulative_by_matchday(matches_of_team)
            by_games = cumulative_by_games_played(matches_of_team)

            for index, points in enumerate(by_matchday):
                matchday = index + 1
                shown_points = points + (adjustment if matchday == MATCHES_PER_TEAM else 0)
                matchday_rows.append(
                    {"season": season, "team": team, "matchday": matchday, "points": shown_points,
                     "outcome": kind}
                )
                for criterion, saved in (("deportivo", saved_on_the_pitch), ("real", saved_in_reality)):
                    group = matchday_candidates if saved else matchday_relegated
                    group[criterion].setdefault(matchday, []).append((shown_points, season, team))

            for index, (match_date, matchday, points) in enumerate(by_games):
                games_played = index + 1
                shown_points = points + (adjustment if games_played == MATCHES_PER_TEAM else 0)
                games_played_rows.append(
                    {"season": season, "team": team, "games_played": games_played,
                     "date": match_date, "matchday": matchday,
                     "points": shown_points, "outcome": kind}
                )
                for criterion, saved in (("deportivo", saved_on_the_pitch), ("real", saved_in_reality)):
                    group = games_played_candidates if saved else games_played_relegated
                    group[criterion].setdefault(games_played, []).append((shown_points, season, team))

    line_rows = []
    for order_name, candidates_by_criterion, relegated_by_criterion in (
        ("jornada", matchday_candidates, matchday_relegated),
        ("partidos", games_played_candidates, games_played_relegated),
    ):
        for position in range(1, MATCHES_PER_TEAM + 1):
            row = {"order": order_name, "position": position}
            for criterion in ("deportivo", "real"):
                minimum, holders_text = find_minimum(candidates_by_criterion[criterion][position])
                row[f"min_points_{criterion}"] = minimum
                row[f"holders_{criterion}"] = holders_text
                maximum, holders_text = find_maximum(relegated_by_criterion[criterion][position])
                row[f"max_relegated_{criterion}"] = maximum
                row[f"holders_relegated_{criterion}"] = holders_text
            line_rows.append(row)

    write_csv(OUTPUT_DIRECTORY / "points_by_matchday.csv",
              ["season", "team", "matchday", "points", "outcome"], matchday_rows)
    write_csv(OUTPUT_DIRECTORY / "points_by_games_played.csv",
              ["season", "team", "games_played", "date", "matchday", "points", "outcome"],
              games_played_rows)
    write_csv(OUTPUT_DIRECTORY / "line_of_no_return.csv",
              ["order", "position", "min_points_deportivo", "holders_deportivo",
               "min_points_real", "holders_real",
               "max_relegated_deportivo", "holders_relegated_deportivo",
               "max_relegated_real", "holders_relegated_real"], line_rows)
    print(f"{len(matchday_rows)} filas por jornada, {len(games_played_rows)} por partidos, "
          f"{len(line_rows)} de la línea")


def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
