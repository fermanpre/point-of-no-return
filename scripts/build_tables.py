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

Descenso por promoción (1997-98 y 1998-99): en esas dos temporadas el 17.º clasificado
también jugaba una promoción de descenso y podía bajar, y el 18.º podía salvarse. No se
tiene en cuenta: se cuenta como descendidos solo a quien acabó 18.º, 19.º o 20.º, y como
salvados al resto (Compostela 1997-98 y Extremadura 1998-99, 17.º y descendidos por la
promoción, pasan a salvados; Real Oviedo 1997-98, 18.º y salvado por la promoción, pasa a
descendido; Villarreal 1998-99, 18.º, ya contaba como descendido).

Uso:
    .venv\\Scripts\\python scripts\\build_tables.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources
import leagues
import standings

DATA_DIRECTORY = leagues.ACTIVE.data_directory
OUTPUT_DIRECTORY = leagues.ACTIVE.output_directory
RELEGATED_PATH = leagues.ACTIVE.history_directory / "relegated.csv"
ADJUSTMENTS_PATH = leagues.ACTIVE.history_directory / "adjustments.csv"

KINDS_RELEGATED_IN_REALITY = {"campo", "play-off", "administrativo"}
KINDS_RELEGATED_ON_THE_PITCH = {"campo", "play-off", "salvado_administrativo"}
MATCHES_PER_TEAM = 38
POINTS_PER_WIN = 3
# Para acabar entre los tres últimos hay que tener 17 equipos por encima.
SAFE_POSITION_COUNT = 17
STANDINGS_FINAL_PATH = leagues.ACTIVE.history_directory / "standings_final.csv"

# Temporadas con promoción de descenso para el 17.º (y la salvación posible del 18.º).
PROMOTION_PLAYOFF_SEASONS = leagues.ACTIVE.promotion_playoff_seasons
FIRST_RELEGATED_POSITION = 18


def apply_final_position_rule(kinds):
    """En las temporadas con promoción, descendido = acabar 18.º o peor; el resto, salvado."""
    with open(STANDINGS_FINAL_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["season"] not in PROMOTION_PLAYOFF_SEASONS:
                continue
            key = (row["season"], row["team"])
            if int(row["position"]) >= FIRST_RELEGATED_POSITION:
                kinds[key] = "campo"
            else:
                kinds.pop(key, None)


def load_relegation_kinds():
    """Devuelve {(temporada, equipo): tipo}, con la regla de la posición final en 1997-98 y 1998-99."""
    kinds = {}
    with open(RELEGATED_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            kinds[(row["season"], row["team"])] = row["kind"]
    apply_final_position_rule(kinds)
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
        home_points = standings.match_points(match["home_goals"], match["away_goals"], match.get("season"))
        away_points = standings.match_points(match["away_goals"], match["home_goals"], match.get("season"))
        by_team.setdefault(match["home_team"], []).append((match, home_points))
        # Sin jornada oficial, el visitante lleva su propio número de partido.
        away_view = dict(match, matchday=match.get("away_matchday", match["matchday"]))
        by_team.setdefault(match["away_team"], []).append((away_view, away_points))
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


def build_margin_rows(matchday_rows):
    """Distancias récord con el corte del descenso tras cada jornada oficial.

    - margin_relegated: máxima ventaja sobre el 18.º de un equipo que acabó descendiendo.
    - deficit_saved: máxima desventaja respecto al 17.º de un equipo que acabó salvándose.
    """
    tables = {}
    for row in matchday_rows:
        tables.setdefault((row["matchday"], row["season"]), []).append(row)

    margins = {}
    deficits = {}
    for (matchday, season), table in tables.items():
        ranked_points = sorted((row["points"] for row in table), reverse=True)
        last_safe = SAFE_POSITION_COUNT - 1
        points_of_17th = ranked_points[last_safe]
        points_of_18th = ranked_points[last_safe + 1]
        for row in table:
            for criterion, kinds_relegated in (("deportivo", KINDS_RELEGATED_ON_THE_PITCH),
                                               ("real", KINDS_RELEGATED_IN_REALITY)):
                if is_saved(row["outcome"], kinds_relegated):
                    group, distance = deficits, points_of_17th - row["points"]
                else:
                    group, distance = margins, row["points"] - points_of_18th
                group.setdefault((criterion, matchday), []).append((distance, season, row["team"]))

    margin_rows = []
    for matchday in range(1, MATCHES_PER_TEAM + 1):
        row = {"matchday": matchday}
        for criterion in ("deportivo", "real"):
            for name, group in (("margin_relegated", margins), ("deficit_saved", deficits)):
                distance, holders_text = find_maximum(group[(criterion, matchday)])
                row[f"{name}_{criterion}"] = distance
                row[f"holders_{name}_{criterion}"] = holders_text
        margin_rows.append(row)
    return margin_rows


def provisional_ranking(played_matches):
    """Clasificación a mitad de temporada, de primero a último.

    Entre equipos igualados a puntos se miran los enfrentamientos directos solo si todos
    ellos ya han jugado ida y vuelta; si no, decide la diferencia de goles general.
    """
    overall = standings.accumulate(played_matches)
    season = played_matches[0].get("season")
    # Con la temporada de 2 puntos completa, el puesto publicado.
    if season in standings.TWO_POINT_SEASONS and len(played_matches) == standings.MATCHES_PER_SEASON \
            and all(match.get("counts_home", True) and match.get("counts_away", True) for match in played_matches):
        positions = standings.official_positions()
        return sorted(overall, key=lambda team: positions[(season, team)])
    teams_by_points = {}
    for team, entry in overall.items():
        teams_by_points.setdefault(entry["points"], []).append(team)

    ranking = []
    for points in sorted(teams_by_points, reverse=True):
        tied_teams = set(teams_by_points[points])
        direct_matches = [match for match in played_matches
                          if match["home_team"] in tied_teams and match["away_team"] in tied_teams]
        all_legs_played = leagues.ACTIVE.uses_head_to_head and len(direct_matches) == len(tied_teams) * (len(tied_teams) - 1)
        direct = standings.accumulate(direct_matches) if all_legs_played else {}

        def tie_break_key(team):
            head_to_head = direct.get(team, {"points": 0, "goals_for": 0, "goals_against": 0})
            total = overall[team]
            return (not standings.lost_playoff(played_matches, team),
                    head_to_head["points"],
                    head_to_head["goals_for"] - head_to_head["goals_against"],
                    total["goals_for"] - total["goals_against"],
                    total["goals_for"])

        # Orden alfabético previo: si todos los criterios empatan, el resultado no debe depender
        # del orden interno del conjunto (que cambia de una ejecución a otra).
        ranking.extend(sorted(sorted(tied_teams), key=tie_break_key, reverse=True))
    return ranking


def bottom_three_by_matchday(season_matches, adjustments):
    """Lista de 38 conjuntos: los equipos en los tres últimos puestos tras cada jornada."""
    bottom_three = []
    places = 3
    for matchday in range(1, MATCHES_PER_TEAM):
        played = standings.played_up_to(season_matches, matchday)
        bottom_three.append(set(provisional_ranking(played)[-places:]))
    final_ranking = [row[0] for row in standings.final_standings(season_matches, adjustments)]
    bottom_three.append(set(final_ranking[-places:]))
    return bottom_three


def build_movement_rows(matchday_rows, matches_by_season, adjustments, relegation_kinds):
    """Dos casos que cambian de signo a mitad de temporada, según cómo acabó el equipo.

    - margin_fell_saved: máxima ventaja sobre el 18.º de un equipo que estaba fuera de los
      tres últimos, más adelante entró en ellos y aun así acabó salvándose.
    - deficit_escaped_relegated: máxima desventaja respecto al 17.º de un equipo que estaba
      entre los tres últimos, más adelante salió de ellos y aun así acabó descendiendo.
    Los equipos que acabaron igual que estaban (descendidos que cayeron desde fuera,
    salvados que salieron del pozo) van en margins.csv.
    """
    points = {(row["season"], row["team"], row["matchday"]): row["points"] for row in matchday_rows}
    candidates = {}
    for season, season_matches in matches_by_season.items():
        season_adjustments = {team: value for (adjusted_season, team), value in adjustments.items()
                              if adjusted_season == season}
        bottom_three = bottom_three_by_matchday(season_matches, season_adjustments)
        teams = sorted({match["home_team"] for match in season_matches})
        last_safe = SAFE_POSITION_COUNT - 1
        for matchday in range(1, MATCHES_PER_TEAM + 1):
            ranked_points = sorted((points[(season, team, matchday)] for team in teams), reverse=True)
            later = bottom_three[matchday:]
            for team in teams:
                own_points = points[(season, team, matchday)]
                kind = relegation_kinds.get((season, team), "salvado")
                for criterion, kinds_relegated in (("deportivo", KINDS_RELEGATED_ON_THE_PITCH),
                                                   ("real", KINDS_RELEGATED_IN_REALITY)):
                    saved = is_saved(kind, kinds_relegated)
                    if team in bottom_three[matchday - 1]:
                        if not saved and any(team not in group for group in later):
                            candidates.setdefault(("deficit_escaped_relegated", criterion, matchday), []).append(
                                (ranked_points[last_safe] - own_points, season, team))
                    elif saved and any(team in group for group in later):
                        candidates.setdefault(("margin_fell_saved", criterion, matchday), []).append(
                            (own_points - ranked_points[last_safe + 1], season, team))

    movement_rows = []
    for matchday in range(1, MATCHES_PER_TEAM + 1):
        row = {"matchday": matchday}
        for name in ("margin_fell_saved", "deficit_escaped_relegated"):
            for criterion in ("deportivo", "real"):
                group = candidates.get((name, criterion, matchday))
                # Sin ningún equipo así en esa jornada, las celdas quedan vacías.
                distance, holders_text = find_maximum(group) if group else ("", "")
                row[f"{name}_{criterion}"] = distance
                row[f"holders_{name}_{criterion}"] = holders_text
        movement_rows.append(row)
    return movement_rows


def build_standings_rows(matches_by_season, adjustments):
    """Clasificación completa de cada temporada tras cada jornada oficial.

    Una fila por temporada, jornada y equipo, con su puesto, partidos jugados, puntos y goles.
    Tras las jornadas 1 a 37 el orden es el provisional de `provisional_ranking`; tras la 38 es
    la clasificación final, con los ajustes de puntos.
    """
    standings_rows = []
    for season, season_matches in matches_by_season.items():
        season_adjustments = {team: value for (adjusted_season, team), value in adjustments.items()
                              if adjusted_season == season}
        for matchday in range(1, MATCHES_PER_TEAM + 1):
            played_matches = standings.played_up_to(season_matches, matchday)
            overall = standings.accumulate(played_matches)
            matches_played = {}
            for match in played_matches:
                for team, counts in ((match["home_team"], match["counts_home"]), (match["away_team"], match["counts_away"])):
                    if counts:
                        matches_played[team] = matches_played.get(team, 0) + 1
            if matchday == MATCHES_PER_TEAM:
                ranking = [row[0] for row in standings.final_standings(season_matches, season_adjustments)]
            else:
                ranking = provisional_ranking(played_matches)
            for position, team in enumerate(ranking, start=1):
                points = overall[team]["points"]
                if matchday == MATCHES_PER_TEAM:
                    points += season_adjustments.get(team, 0)
                standings_rows.append(
                    {"season": season, "matchday": matchday, "position": position, "team": team,
                     "played": matches_played[team], "points": points,
                     "goals_for": overall[team]["goals_for"],
                     "goals_against": overall[team]["goals_against"]})
    return standings_rows


def is_relegation_still_possible(points_of_all_teams, own_points, matches_left, safe_count=SAFE_POSITION_COUNT):
    """¿Puede el equipo acabar todavía entre los tres últimos?

    Caso más desfavorable: el equipo no suma nada más y los demás suman todo lo que pueden. Un
    equipo lo bastante lejos como para que se pueda dar alcance con un empate a puntos se cuenta
    como posible rival por encima (el desempate no se conoce). Si al menos 17 equipos pueden
    acabar por encima o igualados, el descenso sigue siendo posible.
    """
    teams_that_can_reach_it = 0
    for other_points in points_of_all_teams:
        if other_points + POINTS_PER_WIN * matches_left >= own_points:
            teams_that_can_reach_it += 1
    # El propio equipo también cumple la condición, así que se descuenta.
    return teams_that_can_reach_it - 1 >= safe_count


def is_survival_still_possible(points_of_all_teams, own_points, matches_left, safe_count=SAFE_POSITION_COUNT):
    """¿Puede el equipo acabar todavía fuera de los tres últimos?

    Caso más favorable: el equipo gana todo lo que le queda y los demás no suman nada más.
    Está condenado si al menos 17 equipos ya tienen más puntos de los que él puede llegar a
    sumar.
    """
    best_final_points = own_points + POINTS_PER_WIN * matches_left
    teams_certainly_above = 0
    for other_points in points_of_all_teams:
        if other_points > best_final_points:
            teams_certainly_above += 1
    return teams_certainly_above < safe_count


def build_true_line_rows(matchday_rows, matches_by_season, adjustments):
    """Líneas «true»: según se mueven los equipos por la zona de descenso, no según cómo acaban.

    Para cada jornada J (1 a 37; en la 38 no queda «después») se miran los equipos que estaban
    entre los tres últimos y los que estaban fuera, y si en alguna jornada posterior cambiaron
    de lado, acabaran como acabaran:

    - true_min: mínimo de puntos de un equipo que estaba entre los tres últimos en J y salió de
      ellos más adelante (el «true point of no return»).
    - true_max: máximo de puntos de un equipo que estaba fuera de los tres últimos en J y entró
      en ellos más adelante.
    - recovery_stuck: entre los que estaban en el pozo en J y no salieron nunca, la mayor
      distancia recuperada respecto al 17.º (déficit en J menos el mejor déficit posterior).
      No cuentan los equipos ya condenados matemáticamente en J.
    - slip_without_entering: entre los que estaban fuera en J y no entraron nunca, la mayor
      ventaja perdida sobre el 18.º (margen en J menos el peor margen posterior). No cuentan
      los equipos que en J ya no podían descender matemáticamente: su margen baja por cómo
      puntúan los demás, no porque ellos estuvieran en apuros.
    """
    points = {(row["season"], row["team"], row["matchday"]): row["points"] for row in matchday_rows}
    candidates = {}
    for season, season_matches in matches_by_season.items():
        season_adjustments = {team: value for (adjusted_season, team), value in adjustments.items()
                              if adjusted_season == season}
        bottom_three = bottom_three_by_matchday(season_matches, season_adjustments)
        teams = sorted({match["home_team"] for match in season_matches})

        points_of_17th = {}
        points_of_18th = {}
        for matchday in range(1, MATCHES_PER_TEAM + 1):
            ranked_points = sorted((points[(season, team, matchday)] for team in teams), reverse=True)
            safe_count = SAFE_POSITION_COUNT
            points_of_17th[matchday] = ranked_points[safe_count - 1]
            points_of_18th[matchday] = ranked_points[safe_count]

        for matchday in range(1, MATCHES_PER_TEAM):
            later_matchdays = range(matchday + 1, MATCHES_PER_TEAM + 1)
            points_of_all_teams = [points[(season, other_team, matchday)] for other_team in teams]
            matches_left = MATCHES_PER_TEAM - matchday
            for team in teams:
                own_points = points[(season, team, matchday)]
                was_in_the_zone = team in bottom_three[matchday - 1]
                changed_side = False
                for later in later_matchdays:
                    in_the_zone_later = team in bottom_three[later - 1]
                    if in_the_zone_later != was_in_the_zone:
                        changed_side = True
                        break
                if was_in_the_zone and changed_side:
                    candidates.setdefault(("true_min", matchday), []).append((own_points, season, team))
                elif not was_in_the_zone and changed_side:
                    candidates.setdefault(("true_max", matchday), []).append((own_points, season, team))
                elif was_in_the_zone:
                    if not is_survival_still_possible(points_of_all_teams, own_points, matches_left, safe_count):
                        continue
                    deficit_now = points_of_17th[matchday] - own_points
                    best_deficit = deficit_now
                    for later in later_matchdays:
                        best_deficit = min(best_deficit, points_of_17th[later] - points[(season, team, later)])
                    candidates.setdefault(("recovery_stuck", matchday), []).append(
                        (deficit_now - best_deficit, season, team))
                else:
                    if not is_relegation_still_possible(points_of_all_teams, own_points, matches_left, safe_count):
                        continue
                    margin_now = own_points - points_of_18th[matchday]
                    worst_margin = margin_now
                    for later in later_matchdays:
                        worst_margin = min(worst_margin, points[(season, team, later)] - points_of_18th[later])
                    candidates.setdefault(("slip_without_entering", matchday), []).append(
                        (margin_now - worst_margin, season, team))

    true_line_rows = []
    for matchday in range(1, MATCHES_PER_TEAM + 1):
        row = {"matchday": matchday}
        for name in ("true_min", "true_max", "recovery_stuck", "slip_without_entering"):
            group = candidates.get((name, matchday))
            if not group:
                row[name] = ""
                row[f"holders_{name}"] = ""
            elif name == "true_min":
                row[name], row[f"holders_{name}"] = find_minimum(group)
            else:
                row[name], row[f"holders_{name}"] = find_maximum(group)
        true_line_rows.append(row)
    return true_line_rows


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
    margin_rows = build_margin_rows(matchday_rows)
    write_csv(OUTPUT_DIRECTORY / "margins.csv", list(margin_rows[0]), margin_rows)
    movement_rows = build_movement_rows(matchday_rows, matches_by_season, adjustments, relegation_kinds)
    write_csv(OUTPUT_DIRECTORY / "movements.csv", list(movement_rows[0]), movement_rows)
    standings_rows = build_standings_rows(matches_by_season, adjustments)
    write_csv(OUTPUT_DIRECTORY / "standings_by_matchday.csv", list(standings_rows[0]), standings_rows)
    true_line_rows = build_true_line_rows(matchday_rows, matches_by_season, adjustments)
    write_csv(OUTPUT_DIRECTORY / "true_line.csv", list(true_line_rows[0]), true_line_rows)
    print(f"{len(matchday_rows)} filas por jornada, {len(games_played_rows)} por partidos, "
          f"{len(line_rows)} de la línea")


def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
