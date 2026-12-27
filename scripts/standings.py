"""Clasificación final de cada temporada calculada a partir de data/laliga/matches.csv.

Desempate de Primera División entre equipos igualados a puntos: puntos en los enfrentamientos
directos entre los igualados, diferencia de goles en esos enfrentamientos, diferencia
de goles global y goles a favor globales.

Uso:
    .venv\\Scripts\\python scripts\\standings.py [temporada]
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources
import leagues
import two_points

MATCHES_PATH = leagues.ACTIVE.history_directory / "matches.csv"
# Temporadas de 2 puntos por victoria; solo en la copia del sitio que las incluye.
TWO_POINT_SEASONS = two_points.SEASONS[leagues.ACTIVE.key] if leagues.TWO_POINTS else frozenset()
POINTS_FOR_WIN = 3
POINTS_FOR_DRAW = 1
MATCHES_PER_SEASON = 380


def load_matches_by_season():
    matches_by_season = {}
    with open(MATCHES_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            row["matchday"] = int(row["matchday"])
            # Solo difiere de «matchday» cuando no hay jornada oficial.
            row["away_matchday"] = int(row.get("away_matchday") or row["matchday"])
            row["home_goals"] = int(row["home_goals"])
            row["away_goals"] = int(row["away_goals"])
            matches_by_season.setdefault(row["season"], []).append(row)
    return matches_by_season


def official_positions():
    """{(temporada, equipo): puesto} de las temporadas de 2 puntos, para sus desempates."""
    global _official_positions
    if _official_positions is None:
        with open(leagues.ACTIVE.history_directory / "standings_final.csv", encoding="utf-8", newline="") as handle:
            _official_positions = {(row["season"], row["team"]): int(row["position"])
                                   for row in csv.DictReader(handle) if row["season"] in TWO_POINT_SEASONS}
    return _official_positions


_official_positions = None


def match_points(goals_for, goals_against, season=None):
    if goals_for > goals_against:
        return 2 if season in TWO_POINT_SEASONS else POINTS_FOR_WIN
    if goals_for == goals_against:
        return POINTS_FOR_DRAW
    return 0


def played_up_to(season_matches, matchday):
    """Los partidos que cuentan tras la jornada dada, marcando qué lado de cada uno cuenta."""
    played = []
    for match in season_matches:
        counts_home = match["matchday"] <= matchday
        counts_away = match.get("away_matchday", match["matchday"]) <= matchday
        if counts_home or counts_away:
            played.append(dict(match, counts_home=counts_home, counts_away=counts_away))
    return played


def accumulate(matches, teams=None):
    """Puntos, goles a favor y en contra por equipo, contando solo partidos entre 'teams'."""
    table = {}
    for match in matches:
        home_team = match["home_team"]
        away_team = match["away_team"]
        if teams is not None and (home_team not in teams or away_team not in teams):
            continue
        for team, goals_for, goals_against, counts in (
            (home_team, match["home_goals"], match["away_goals"], match.get("counts_home", True)),
            (away_team, match["away_goals"], match["home_goals"], match.get("counts_away", True)),
        ):
            if not counts:
                continue
            entry = table.setdefault(team, {"points": 0, "goals_for": 0, "goals_against": 0})
            entry["points"] += match_points(goals_for, goals_against, match.get("season"))
            entry["goals_for"] += goals_for
            entry["goals_against"] += goals_against
    return table


def lost_playoff(season_matches, team):
    """Cierto si, con la temporada completa, este equipo perdió un desempate por la salvación."""
    if len(season_matches) < MATCHES_PER_SEASON:
        return False
    return (season_matches[0].get("season"), team) in leagues.ACTIVE.playoff_losers


def final_standings(season_matches, adjustments=None):
    """Lista de (equipo, puntos, diferencia, goles a favor) ordenada con los desempates."""
    adjustments = adjustments or {}
    overall = accumulate(season_matches)
    for team, adjustment in adjustments.items():
        overall[team]["points"] += adjustment

    teams_by_points = {}
    for team, entry in overall.items():
        teams_by_points.setdefault(entry["points"], []).append(team)

    # En las temporadas de 2 puntos los desempates variaban: manda el puesto de la clasificación publicada.
    season = season_matches[0].get("season")
    ordered = []
    for points in sorted(teams_by_points, reverse=True):
        tied_teams = teams_by_points[points]
        if len(tied_teams) > 1 and season in TWO_POINT_SEASONS:
            tied_teams = sorted(tied_teams, key=lambda team: official_positions()[(season, team)])
        elif len(tied_teams) > 1:
            head_to_head = accumulate(season_matches, set(tied_teams)) if leagues.ACTIVE.uses_head_to_head else {}

            def tie_break_key(team):
                direct = head_to_head.get(team, {"points": 0, "goals_for": 0, "goals_against": 0})
                total = overall[team]
                return (
                    not lost_playoff(season_matches, team),
                    direct["points"],
                    direct["goals_for"] - direct["goals_against"],
                    total["goals_for"] - total["goals_against"],
                    total["goals_for"],
                )

            tied_teams = sorted(tied_teams, key=tie_break_key, reverse=True)
        ordered.extend(tied_teams)

    return [
        (
            team,
            overall[team]["points"],
            overall[team]["goals_for"] - overall[team]["goals_against"],
            overall[team]["goals_for"],
        )
        for team in ordered
    ]


def main():
    matches_by_season = load_matches_by_season()
    seasons = sys.argv[1:] or sorted(matches_by_season)
    for season in seasons:
        standings = final_standings(matches_by_season[season])
        print(season)
        for position, (team, points, difference, goals_for) in enumerate(standings, start=1):
            print(f"  {position:2d} {team:26s} {points:3d} pts  {difference:+4d}")


if __name__ == "__main__":
    main()
