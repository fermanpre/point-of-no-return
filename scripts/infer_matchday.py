"""Infiere la jornada oficial de cada partido de una temporada a partir de fechas y equipos.

Estructura que se aprovecha (comprobada en las temporadas con jornada real):
- Cada mitad de la temporada es una liga completa: cada par de equipos se enfrenta
  una vez en las jornadas 1-19 y otra vez, con el campo invertido, en las 20-38.
- En cada jornada cada equipo juega exactamente un partido.

Para cada mitad se resuelve un problema de asignación entera: a cada partido una
jornada, de modo que cada equipo tenga un partido por jornada, minimizando la
distancia entre la fecha del partido y la fecha típica de su jornada. La fecha
típica se reestima en varias iteraciones.

Uso (validación contra las temporadas con jornada real):
    .venv\\Scripts\\python scripts\\infer_matchday.py
"""

import statistics
import sys
from pathlib import Path

import numpy
from scipy.optimize import LinearConstraint, milp
from scipy.sparse import lil_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources

ROUNDS_PER_HALF = 19
REFERENCE_ITERATIONS = 4
DAYS_FROM_REFERENCE_TO_FLAG = 5


def split_into_halves(season_matches):
    """Separa los 380 partidos en primera y segunda mitad.

    De cada par de equipos, el partido más antiguo se asigna a la primera mitad.
    """
    matches_by_pair = {}
    for match in season_matches:
        pair = frozenset((match["home_team"], match["away_team"]))
        matches_by_pair.setdefault(pair, []).append(match)

    first_half = []
    second_half = []
    for pair, pair_matches in matches_by_pair.items():
        if len(pair_matches) != 2:
            raise ValueError(f"El par {sorted(pair)} tiene {len(pair_matches)} partidos")
        earlier, later = sorted(pair_matches, key=lambda match: match["date"])
        first_half.append(earlier)
        second_half.append(later)
    return first_half, second_half


def estimate_initial_reference_days(half_matches):
    """Fecha típica inicial de cada jornada de la mitad, contando partidos por equipo."""
    ordered = sorted(half_matches, key=lambda match: match["date"])
    matches_played_by_team = {}
    days_by_estimated_round = {}
    for match in ordered:
        home_count = matches_played_by_team.get(match["home_team"], 0) + 1
        away_count = matches_played_by_team.get(match["away_team"], 0) + 1
        matches_played_by_team[match["home_team"]] = home_count
        matches_played_by_team[match["away_team"]] = away_count
        estimated_round = round((home_count + away_count) / 2)
        estimated_round = min(max(estimated_round, 1), ROUNDS_PER_HALF)
        days_by_estimated_round.setdefault(estimated_round, []).append(match["date"].toordinal())

    reference_days = []
    for round_number in range(1, ROUNDS_PER_HALF + 1):
        days = days_by_estimated_round.get(round_number)
        if days:
            reference_days.append(statistics.median(days))
        elif reference_days:
            reference_days.append(reference_days[-1] + 7)
        else:
            reference_days.append(ordered[0]["date"].toordinal())
    return reference_days


def solve_assignment(half_matches, reference_days):
    """Resuelve la asignación entera. Devuelve la lista de jornadas (0-18) por partido."""
    match_count = len(half_matches)
    teams = sorted({m["home_team"] for m in half_matches} | {m["away_team"] for m in half_matches})
    team_position = {team: position for position, team in enumerate(teams)}
    variable_count = match_count * ROUNDS_PER_HALF

    def variable(match_index, round_index):
        return match_index * ROUNDS_PER_HALF + round_index

    costs = numpy.zeros(variable_count)
    for match_index, match in enumerate(half_matches):
        match_day = match["date"].toordinal()
        for round_index in range(ROUNDS_PER_HALF):
            costs[variable(match_index, round_index)] = abs(match_day - reference_days[round_index])

    one_round_per_match = lil_matrix((match_count, variable_count))
    for match_index in range(match_count):
        for round_index in range(ROUNDS_PER_HALF):
            one_round_per_match[match_index, variable(match_index, round_index)] = 1

    team_count = len(teams)
    one_match_per_team_and_round = lil_matrix((team_count * ROUNDS_PER_HALF, variable_count))
    for match_index, match in enumerate(half_matches):
        for team in (match["home_team"], match["away_team"]):
            for round_index in range(ROUNDS_PER_HALF):
                row = team_position[team] * ROUNDS_PER_HALF + round_index
                one_match_per_team_and_round[row, variable(match_index, round_index)] = 1

    constraints = [
        LinearConstraint(one_round_per_match.tocsr(), lb=1, ub=1),
        LinearConstraint(one_match_per_team_and_round.tocsr(), lb=1, ub=1),
    ]
    result = milp(
        c=costs,
        constraints=constraints,
        integrality=numpy.ones(variable_count),
        bounds=(0, 1),
    )
    if not result.success:
        raise RuntimeError(f"El solver no encontró solución: {result.message}")

    assigned_rounds = []
    for match_index in range(match_count):
        values = [result.x[variable(match_index, round_index)] for round_index in range(ROUNDS_PER_HALF)]
        assigned_rounds.append(values.index(max(values)))
    return assigned_rounds


def estimate_reference_days_by_date_blocks(half_matches):
    """Fecha típica inicial: se ordenan los partidos por fecha y se reparten en bloques de 10."""
    matches_per_round = len(half_matches) // ROUNDS_PER_HALF
    ordered_days = sorted(match["date"].toordinal() for match in half_matches)
    reference_days = []
    for round_index in range(ROUNDS_PER_HALF):
        block = ordered_days[round_index * matches_per_round:(round_index + 1) * matches_per_round]
        reference_days.append(statistics.median(block))
    return reference_days


def refine_assignment(half_matches, initial_reference_days):
    """Alterna asignación entera y reestimación de las fechas típicas hasta estabilizar."""
    reference_days = initial_reference_days
    assigned_rounds = solve_assignment(half_matches, reference_days)
    for _ in range(REFERENCE_ITERATIONS):
        days_by_round = {}
        for match, round_index in zip(half_matches, assigned_rounds):
            days_by_round.setdefault(round_index, []).append(match["date"].toordinal())
        reference_days = [
            statistics.median(days_by_round[round_index]) for round_index in range(ROUNDS_PER_HALF)
        ]
        new_assigned_rounds = solve_assignment(half_matches, reference_days)
        if new_assigned_rounds == assigned_rounds:
            break
        assigned_rounds = new_assigned_rounds
    return assigned_rounds, reference_days


def total_deviation(half_matches, assigned_rounds, reference_days):
    """Suma de días entre cada partido y la fecha típica de su jornada."""
    return sum(
        abs(match["date"].toordinal() - reference_days[round_index])
        for match, round_index in zip(half_matches, assigned_rounds)
    )


def infer_half(half_matches):
    """Infiere las jornadas (0-18) de una mitad probando varias fechas típicas iniciales.

    Se devuelve la solución de menor desviación total respecto a las fechas típicas.
    """
    initial_estimates = [
        estimate_initial_reference_days(half_matches),
        estimate_reference_days_by_date_blocks(half_matches),
    ]
    best = None
    for initial_reference_days in initial_estimates:
        assigned_rounds, reference_days = refine_assignment(half_matches, initial_reference_days)
        deviation = total_deviation(half_matches, assigned_rounds, reference_days)
        if best is None or deviation < best[0]:
            best = (deviation, assigned_rounds, reference_days)
    return best[1], best[2]


def infer_season(season_matches):
    """Devuelve una copia de los partidos con 'matchday' inferida y 'needs_review'."""
    first_half, second_half = split_into_halves(season_matches)
    inferred = []
    for half_matches, first_round_number in ((first_half, 1), (second_half, ROUNDS_PER_HALF + 1)):
        assigned_rounds, reference_days = infer_half(half_matches)
        for match, round_index in zip(half_matches, assigned_rounds):
            days_from_reference = abs(match["date"].toordinal() - reference_days[round_index])
            enriched = dict(match)
            enriched["matchday"] = first_round_number + round_index
            enriched["days_from_reference"] = days_from_reference
            enriched["needs_review"] = days_from_reference > DAYS_FROM_REFERENCE_TO_FLAG
            inferred.append(enriched)
    return inferred


def validate_against_official_matchdays():
    """Oculta la jornada real de openfootball, infiere y compara."""
    aliases = sources.load_aliases()
    for season in sources.openfootball_seasons():
        official = sources.load_openfootball_season(season, aliases)
        if len(official) != sources.MATCHES_PER_SEASON:
            print(f"{season}: fichero incompleto ({len(official)} partidos), se omite")
            continue
        official_matchday = {
            (m["home_team"], m["away_team"]): m["matchday"] for m in official
        }
        football_data_matches = sources.load_football_data_season(season, aliases)
        inferred = infer_season(football_data_matches)
        wrong = [
            m for m in inferred
            if official_matchday[(m["home_team"], m["away_team"])] != m["matchday"]
        ]
        flagged = sum(1 for m in inferred if m["needs_review"])
        print(f"{season}: {len(inferred) - len(wrong)}/{len(inferred)} aciertos, "
              f"{flagged} marcados para revisión")
        for m in wrong[:6]:
            print("   fallo:", m["date"], m["home_team"], "-", m["away_team"],
                  "real", official_matchday[(m["home_team"], m["away_team"])],
                  "inferida", m["matchday"])


if __name__ == "__main__":
    validate_against_official_matchdays()
