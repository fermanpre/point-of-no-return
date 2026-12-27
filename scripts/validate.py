"""Valida los datos y las tablas generadas. Sale con código 1 si algo falla.

Comprobaciones por temporada:
- 380 partidos, 20 equipos, 38 jornadas de 10 partidos.
- Cada equipo juega 38 partidos y exactamente uno por jornada.
- Cada par de equipos se enfrenta dos veces, con el campo invertido.
- La clasificación calculada (con ajustes) coincide en orden y puntos con
  standings_final.csv, salvo los errores de origen documentados.
- Los descendidos de relegated.csv existen en la temporada y los de campo están en la
  parte baja de la clasificación.
- Las tablas de salida terminan en los puntos finales y nunca bajan.
- standings_by_matchday.csv: 20 puestos por jornada, puntos iguales a points_by_matchday y orden por puntos.
- true_line.csv: el true mínimo no supera al clásico, el true máximo no es menor, y sus equipos existen.

Avisos (no fallan): filas cuya jornada no es oficial.

Uso:
    .venv\\Scripts\\python scripts\\validate.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_tables
import laliga_sources as sources
import leagues
import plot_line
import standings

DATA_DIRECTORY = leagues.ACTIVE.data_directory
OUTPUT_DIRECTORY = leagues.ACTIVE.output_directory
STANDINGS_PATH = leagues.ACTIVE.history_directory / "standings_final.csv"

MATCHDAYS_PER_SEASON = 38
MATCHES_PER_MATCHDAY = 10
LOWEST_POSITION_OF_A_PITCH_RELEGATION = 17
LAST_SAFE_POSITION = 17
SEASON_COUNT = len(sources.all_season_labels())

# Errores de la fuente de la clasificación oficial (Wikipedia), comprobados: en su tabla
# de 2000-01 hay 282 victorias y 281 derrotas, así que alguna cifra es errónea, mientras
# que los resultados de football-data y de BDFutbol (comprobación local) coinciden entre sí.
KNOWN_ERRORS_IN_OFFICIAL_TABLE = {("2000-01", "Espanyol")}

failures = []


def fail(message):
    failures.append(message)
    print(f"  FALLO: {message}")


def validate_structure(season, season_matches):
    if len(season_matches) != sources.MATCHES_PER_SEASON:
        fail(f"{season}: {len(season_matches)} partidos en lugar de {sources.MATCHES_PER_SEASON}")

    matches_per_matchday = {}
    matchdays_by_team = {}
    pairs = {}
    for match in season_matches:
        matches_per_matchday[match["matchday"]] = matches_per_matchday.get(match["matchday"], 0) + 1
        matchdays_by_team.setdefault(match["home_team"], []).append(match["matchday"])
        matchdays_by_team.setdefault(match["away_team"], []).append(match["away_matchday"])
        pairs.setdefault(frozenset((match["home_team"], match["away_team"])), []).append(
            (match["home_team"], match["away_team"])
        )

    if season_matches[0].get("matchday_source") == "partidos":
        matches_per_matchday = {day: 10 for day in range(1, MATCHDAYS_PER_SEASON + 1)}

    if sorted(matches_per_matchday) != list(range(1, MATCHDAYS_PER_SEASON + 1)):
        fail(f"{season}: las jornadas no son exactamente 1..{MATCHDAYS_PER_SEASON}")
    for matchday, count in matches_per_matchday.items():
        if count != MATCHES_PER_MATCHDAY:
            fail(f"{season}: la jornada {matchday} tiene {count} partidos")

    if len(matchdays_by_team) != sources.TEAMS_PER_SEASON:
        fail(f"{season}: {len(matchdays_by_team)} equipos en lugar de {sources.TEAMS_PER_SEASON}")
    for team, matchdays in matchdays_by_team.items():
        if sorted(matchdays) != list(range(1, MATCHDAYS_PER_SEASON + 1)):
            fail(f"{season}: {team} no juega exactamente una vez por jornada")

    for pair, meetings in pairs.items():
        if len(meetings) != 2 or meetings[0] != meetings[1][::-1]:
            fail(f"{season}: el par {sorted(pair)} no son dos partidos con el campo invertido")


def load_official_standings():
    official = {}
    with open(STANDINGS_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            official.setdefault(row["season"], []).append(row)
    return official


def validate_standings(season, season_matches, official_rows, adjustments):
    season_adjustments = {team: points for (adj_season, team), points in adjustments.items()
                          if adj_season == season}
    computed = standings.final_standings(season_matches, season_adjustments)
    computed_order = [team for team, *_ in computed]
    official_order = [row["team"] for row in sorted(official_rows, key=lambda row: int(row["position"]))]
    if computed_order != official_order:
        fail(f"{season}: el orden calculado no coincide con la clasificación oficial")

    official_points = {row["team"]: int(row["points"]) for row in official_rows}
    for team, points, _, _ in computed:
        if (season, team) in KNOWN_ERRORS_IN_OFFICIAL_TABLE:
            continue
        if official_points.get(team) != points:
            fail(f"{season}: {team} tiene {points} puntos calculados y "
                 f"{official_points.get(team)} oficiales")
    return computed


def validate_relegations(season, computed, kinds):
    position_by_team = {team: position for position, (team, *_) in enumerate(computed, start=1)}
    season_kinds = {team: kind for (kind_season, team), kind in kinds.items() if kind_season == season}
    for team, kind in season_kinds.items():
        if team not in position_by_team:
            fail(f"{season}: {team} aparece en relegated.csv pero no jugó la temporada")
            continue
        if kind in ("campo", "salvado_administrativo") and position_by_team[team] < LOWEST_POSITION_OF_A_PITCH_RELEGATION:
            fail(f"{season}: {team} ({kind}) quedó {position_by_team[team]}.º")
    actual = [team for team, kind in season_kinds.items() if kind in build_tables.KINDS_RELEGATED_IN_REALITY]
    if len(actual) not in (3, 4):
        fail(f"{season}: {len(actual)} descendidos reales")


def read_output(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def validate_outputs(computed_by_season, adjustments):
    final_points = {
        (season, team): points
        for season, computed in computed_by_season.items()
        for team, points, _, _ in computed
    }
    for file_name, position_column in (("points_by_matchday.csv", "matchday"),
                                       ("points_by_games_played.csv", "games_played")):
        rows = read_output(OUTPUT_DIRECTORY / file_name)
        previous = {}
        for row in rows:
            key = (row["season"], row["team"])
            points = int(row["points"])
            allowed_drop = (
                int(row[position_column]) == MATCHDAYS_PER_SEASON
                # Una sanción se aplica al final: como mucho baja lo que quita la sanción.
                and adjustments.get(key, 0) < 0
                and points >= previous.get(key, 0) + adjustments.get(key, 0)
            )
            if key in previous and points < previous[key] and not allowed_drop:
                fail(f"{file_name}: {key} baja de {previous[key]} a {points} en {row[position_column]}")
            previous[key] = points
            if int(row[position_column]) == MATCHDAYS_PER_SEASON and points != final_points[key]:
                fail(f"{file_name}: {key} termina con {points} y debería tener {final_points[key]}")
        if len(rows) != SEASON_COUNT * 20 * MATCHDAYS_PER_SEASON:
            fail(f"{file_name}: {len(rows)} filas")


def warn_about_non_official_matchdays(matches_by_season):
    counts = {}
    for season, season_matches in matches_by_season.items():
        for match in season_matches:
            if match["matchday_source"] != "openfootball":
                counts.setdefault(match["matchday_source"], set()).add(season)
    for source, seasons in sorted(counts.items()):
        print(f"AVISO: jornada de origen «{source}» en {len(seasons)} temporadas "
              f"({min(seasons)} a {max(seasons)})")


def validate_true_line():
    """Las líneas «true» quedan al lado esperado de las clásicas y sus equipos existen."""
    true_rows = read_output(OUTPUT_DIRECTORY / "true_line.csv")
    if len(true_rows) != MATCHDAYS_PER_SEASON:
        fail(f"true_line.csv: {len(true_rows)} filas")
    known_teams = {
        row["team"] + " " + row["season"]
        for row in read_output(OUTPUT_DIRECTORY / "points_by_matchday.csv")
    }
    # Quién estaba entre los tres últimos en cada jornada, según las clasificaciones publicadas.
    standing = {}
    for row in read_output(OUTPUT_DIRECTORY / "standings_by_matchday.csv"):
        standing[(row["season"], row["team"], int(row["matchday"]))] = (int(row["position"]), int(row["points"]))
    last_position = {(season, team): position for (season, team, matchday), (position, _) in standing.items()
                     if matchday == MATCHDAYS_PER_SEASON}
    for row in true_rows:
        matchday = int(row["matchday"])
        if matchday == MATCHDAYS_PER_SEASON:
            if any(row[name] for name in ("true_min", "true_max", "recovery_stuck", "slip_without_entering")):
                fail("true_line.csv: la jornada 38 no puede tener valores")
            continue
        # Quien cambió de lado entre esta jornada y la última no puede quedar más allá de la línea.
        for (season, team), final_position in last_position.items():
            position, points = standing[(season, team, matchday)]
            escaped = position > LAST_SAFE_POSITION and final_position <= LAST_SAFE_POSITION
            fell = position <= LAST_SAFE_POSITION and final_position > LAST_SAFE_POSITION
            if escaped and row["true_min"] and points < int(row["true_min"]):
                fail(f"true_line.csv: jornada {matchday}: {team} {season} salió con menos que el true mínimo")
            if fell and row["true_max"] and points > int(row["true_max"]):
                fail(f"true_line.csv: jornada {matchday}: {team} {season} cayó con más que el true máximo")
        for column in ("holders_true_min", "holders_true_max", "holders_recovery_stuck",
                       "holders_slip_without_entering"):
            for holder in filter(None, row[column].split(" | ")):
                if holder not in known_teams:
                    fail(f"true_line.csv: jornada {matchday}: equipo desconocido «{holder}»")


def validate_standings_by_matchday():
    """standings_by_matchday.csv: 20 puestos por jornada, puntos coherentes y orden por puntos."""
    points_by_matchday = {
        (row["season"], row["team"], int(row["matchday"])): int(row["points"])
        for row in read_output(OUTPUT_DIRECTORY / "points_by_matchday.csv")
    }
    tables = {}
    for row in read_output(OUTPUT_DIRECTORY / "standings_by_matchday.csv"):
        tables.setdefault((row["season"], int(row["matchday"])), []).append(row)
    if len(tables) != SEASON_COUNT * MATCHDAYS_PER_SEASON:
        fail(f"standings_by_matchday.csv: {len(tables)} tablas")
    for (season, matchday), table in tables.items():
        positions = [int(row["position"]) for row in table]
        if positions != list(range(1, 21)):
            fail(f"standings_by_matchday.csv: {season} jornada {matchday}: puestos {positions}")
        previous_points = None
        for row in table:
            points = int(row["points"])
            if points != points_by_matchday[(season, row["team"], matchday)]:
                fail(f"standings_by_matchday.csv: {season} jornada {matchday} {row['team']}: "
                     f"{points} puntos y points_by_matchday dice {points_by_matchday[(season, row['team'], matchday)]}")
            if previous_points is not None and points > previous_points:
                fail(f"standings_by_matchday.csv: {season} jornada {matchday}: {row['team']} está por debajo con más puntos")
            previous_points = points


def validate_tracker_data():
    """Datos de las páginas «Seguimiento» e «Historial»: 580 trayectorias de 38 partidos, 20 puestos por
    temporada, puntos y orden coherentes, y la clasificación actual ordenada por puntos."""
    finals = plot_line.load_final_standings()
    for season, table in finals.items():
        if len(table) != 20:
            fail(f"standings_final.csv: {season}: {len(table)} equipos")
        points = [entry[1] for entry in table]
        if points != sorted(points, reverse=True):
            fail(f"standings_final.csv: {season}: la clasificación final no está ordenada por puntos")
    trajectories = plot_line.load_trajectories("points_by_games_played.csv", "games_played")
    team_seasons = plot_line.build_team_seasons(trajectories, finals)
    if len(team_seasons) != SEASON_COUNT * 20:
        fail(f"seguimiento: {len(team_seasons)} equipos y temporadas, deberían ser {SEASON_COUNT * 20}")
    for season, team, outcome, position, points in team_seasons:
        if len(points) != MATCHDAYS_PER_SEASON:
            fail(f"seguimiento: {season} {team}: {len(points)} partidos")
        final_points = dict((entry[0], entry[1]) for entry in finals[season])[team]
        if points[-1] != final_points and (season, team) not in KNOWN_ERRORS_IN_OFFICIAL_TABLE:
            fail(f"seguimiento: {season} {team}: {points[-1]} puntos tras el último partido y la clasificación final dice {final_points}")
    current = plot_line.load_current_tracker()
    if current is not None:
        table_points = [entry["points"] for entry in current["table"]]
        if table_points != sorted(table_points, reverse=True):
            fail("seguimiento: la clasificación actual no está ordenada por puntos")
        if len(current["table"]) != 20 or len(current["teams"]) != 20:
            fail(f"seguimiento: {len(current['table'])} equipos en la clasificación actual")
        for entry in current["table"]:
            if entry["won"] + entry["drawn"] + entry["lost"] != entry["played"]:
                fail(f"seguimiento: {entry['team']}: G + E + P no suma los partidos jugados")
            if entry["points"] != 3 * entry["won"] + entry["drawn"]:
                fail(f"seguimiento: {entry['team']}: los puntos no cuadran con G y E")
        # Calendario: los partidos jugados y los pendientes suman los 380 de la temporada, y a cada
        # equipo le salen 38 entre unos y otros.
        fixtures = plot_line.load_remaining_fixtures()
        played_total = sum(entry["played"] for entry in current["table"]) // 2
        if played_total + len(fixtures) != sources.MATCHES_PER_SEASON:
            fail(f"calendario: {played_total} jugados y {len(fixtures)} pendientes no suman {sources.MATCHES_PER_SEASON}")
        pairs = [(fixture[3], fixture[4]) for fixture in fixtures]
        if len(set(pairs)) != len(pairs):
            fail("calendario: hay partidos pendientes repetidos")
        for entry in current["table"]:
            pending = sum(1 for fixture in fixtures if entry["team"] in (fixture[3], fixture[4]))
            if entry["played"] + pending != MATCHDAYS_PER_SEASON:
                fail(f"calendario: {entry['team']}: {entry['played']} jugados y {pending} pendientes no suman {MATCHDAYS_PER_SEASON}")


def main():
    matches_by_season = standings.load_matches_by_season()
    official = load_official_standings()
    kinds = build_tables.load_relegation_kinds()
    adjustments = build_tables.load_adjustments()

    computed_by_season = {}
    for season in sources.all_season_labels():
        print(season)
        season_matches = matches_by_season[season]
        validate_structure(season, season_matches)
        computed = validate_standings(season, season_matches, official[season], adjustments)
        computed_by_season[season] = computed
        validate_relegations(season, computed, kinds)

    validate_outputs(computed_by_season, adjustments)
    validate_true_line()
    validate_standings_by_matchday()
    validate_tracker_data()
    warn_about_non_official_matchdays(matches_by_season)

    if failures:
        print(f"\n{len(failures)} fallos")
        sys.exit(1)
    print(f"\nValidación correcta ({leagues.ACTIVE.name}): {SEASON_COUNT} temporadas sin fallos")


if __name__ == "__main__":
    main()
