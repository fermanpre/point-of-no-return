"""Genera data/laliga/matches.csv y data/laliga/review_jornadas.csv.

- De 2012-13 en adelante la jornada oficial sale de openfootball/espana, contrastada
  con footballcsv donde existe.
- Antes de 2012-13 se infiere la jornada (scripts/infer_matchday.py).
- Los resultados y fechas salen siempre de football-data.co.uk, y se comprueba
  que openfootball coincide.

Uso:
    .venv\\Scripts\\python scripts\\build_matches.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_matchdays_external
import infer_matchday
import laliga_sources as sources

DATA_DIRECTORY = sources.REPOSITORY_ROOT / "data" / "laliga"
MATCHES_PATH = DATA_DIRECTORY / "matches.csv"
REVIEW_PATH = DATA_DIRECTORY / "review_jornadas.csv"

# Temporadas en las que la inferencia falla (jornadas jugadas en otro orden) y la jornada
# sale de calendarios públicos (El Mundo en 2005-06; AS contrastado con Wikipedia en 2011-12).
SEASONS_WITH_EXTERNAL_MATCHDAY = fetch_matchdays_external.SEASONS_WITH_EXTERNAL_MATCHDAY

MATCH_COLUMNS = [
    "season", "matchday", "date", "home_team", "away_team",
    "home_goals", "away_goals", "matchday_source",
]
REVIEW_COLUMNS = ["season", "matchday", "date", "home_team", "away_team", "days_from_reference"]


def match_key(match):
    return (match["home_team"], match["away_team"])


def build_season(season, aliases):
    """Devuelve (partidos con jornada y origen, partidos a revisar, avisos).

    Prioridad de la jornada: openfootball (oficial, con aplazados) y, si no existe la
    temporada, inferida por estructura. footballcsv se usa solo para contrastar.
    """
    football_data_matches = sources.load_football_data_season(season, aliases)
    warnings = []

    if season in sources.openfootball_seasons():
        openfootball_matches = sources.load_openfootball_season(season, aliases)
        official_matchday = {match_key(m): m["matchday"] for m in openfootball_matches}
        official_result = {
            match_key(m): (m["date"], m["home_goals"], m["away_goals"]) for m in openfootball_matches
        }
        if set(official_matchday) != {match_key(m) for m in football_data_matches}:
            warnings.append(f"{season}: openfootball y football-data no tienen los mismos partidos")

        if season in sources.footballcsv_seasons():
            for match in sources.load_footballcsv_season(season, aliases):
                if official_matchday[match_key(match)] != match["matchday"]:
                    warnings.append(
                        f"{season} {match_key(match)}: jornada {match['matchday']} en footballcsv "
                        f"y {official_matchday[match_key(match)]} en openfootball"
                    )

        built = []
        for match in football_data_matches:
            key = match_key(match)
            if official_result[key] != (match["date"], match["home_goals"], match["away_goals"]):
                warnings.append(f"{season} {key}: openfootball y football-data difieren")
            enriched = dict(match)
            enriched["matchday"] = official_matchday[key]
            enriched["matchday_source"] = "openfootball"
            built.append(enriched)
        return built, [], warnings

    inferred = infer_matchday.infer_season(football_data_matches)
    external_matchday = None
    external_source = None
    if season in SEASONS_WITH_EXTERNAL_MATCHDAY:
        external_matchday = fetch_matchdays_external.load_matchday_overrides(season, aliases)
        external_source = fetch_matchdays_external.matchday_source_label(season)

    built = []
    to_review = []
    for match in inferred:
        enriched = dict(match)
        if external_matchday is not None:
            enriched["matchday"] = external_matchday[match_key(match)]
            enriched["matchday_source"] = external_source
            built.append(enriched)
            continue
        enriched["matchday_source"] = "inferida"
        built.append(enriched)
        if match["needs_review"]:
            to_review.append(enriched)
    return built, to_review, warnings


def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def with_iso_dates(rows):
    """Copias de las filas con la fecha como texto ISO (no toca los originales)."""
    converted = []
    for row in rows:
        copy = dict(row)
        copy["date"] = row["date"].isoformat()
        converted.append(copy)
    return converted


def main():
    aliases = sources.load_aliases()
    all_matches = []
    all_review = []
    for season in sources.all_season_labels():
        built, to_review, warnings = build_season(season, aliases)
        sources_used = sorted({m["matchday_source"] for m in built})
        print(f"{season}: {len(built)} partidos, jornada {'/'.join(sources_used)}, "
              f"{len(to_review)} a revisar")
        for warning in warnings:
            print("   aviso:", warning)
        built.sort(key=lambda m: (m["matchday"], m["date"], m["home_team"]))
        all_matches.extend(built)
        to_review.sort(key=lambda m: (m["matchday"], m["date"]))
        all_review.extend(to_review)

    write_csv(MATCHES_PATH, MATCH_COLUMNS, with_iso_dates(all_matches))
    write_csv(REVIEW_PATH, REVIEW_COLUMNS, with_iso_dates(all_review))
    print(f"Escritos {len(all_matches)} partidos y {len(all_review)} filas de revisión")


if __name__ == "__main__":
    main()
