"""Genera los datos de la Ligue 1 en data/ligue-1/.

Solo usa fuentes que permiten compartir los datos:

- Resultados y fechas: footballcsv (CC0) hasta 2013-14 y openfootball (CC0) desde 2014-15.
- Jornada: RSSSF (copia permitida citando a los autores) hasta 2013-14 y openfootball después.
  En 1988-89, 1994-95, 1996-97 y 2011-12 ninguna fuente compartible la da: se infiere por las
  fechas (infer_matchday.py) y queda marcada como «inferida».
- Clasificación final y sanciones: Wikipedia en inglés (CC BY-SA 4.0).

Solo entran temporadas de 20 equipos y 3 puntos. 1995-96 queda fuera: su inferencia no da garantías.

Uso:
    python scripts/build_ligue_1.py
"""

import csv
import os
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote

os.environ["PONR_LEAGUE"] = "ligue-1"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sources
import french
import infer_matchday
import laliga_sources as sources
import leagues
from season_tables import read_wikipedia_table, write_csv

DATA_DIRECTORY = leagues.ACTIVE.data_directory
RAW_DIRECTORY = leagues.ACTIVE.raw_directory
FIRST_OPENFOOTBALL_START_YEAR = 2014
RELEGATION_PLACES = 3
INFERRED_SEASONS = ("1988-89", "1994-95", "1996-97", "2011-12")
# Partidos dados por ganados en los despachos sin cambiar el marcador del campo: (equipo, puntos).
AWARDED_MATCHES = [
    ("2006-07", "Nantes-Toulouse, abandonado con 0-0 y dado por ganado al Toulouse", [("Toulouse", 2), ("Nantes", -1)]),
    ("2013-14", "Nantes-Bastia, dado por ganado al Bastia", [("Bastia", 2), ("Nantes", -1)]),
    ("2016-17", "Bastia-Lyon, suspendido y dado por ganado al Lyon", [("Lyon", 2), ("Bastia", -1)]),
]

FOOTBALLCSV_URL = "https://raw.githubusercontent.com/footballcsv/france/master/{season}/fr.csv"
RSSSF_URL = "https://www.rsssf.org/tablesf/{name}.html"
WIKIPEDIA_URL = "https://en.wikipedia.org/w/index.php?title={title}&action=raw"


def rsssf_name(end_year):
    """RSSSF nombra cada página por el año en que termina la temporada."""
    return f"fran{end_year % 100:02d}" if end_year < 2010 else f"fran{end_year}"


def download_sources(start_year, season):
    competition = "French_Division_1" if start_year < 2002 else "Ligue_1"
    english_title = f"{start_year}–{(start_year + 1) % 100:02d}_{competition}"
    downloads = [(WIKIPEDIA_URL.format(title=quote(english_title)), RAW_DIRECTORY / "wikipedia" / f"{season}.txt")]
    if start_year < FIRST_OPENFOOTBALL_START_YEAR:
        downloads.append((FOOTBALLCSV_URL.format(season=season), RAW_DIRECTORY / "footballcsv" / f"{season}.csv"))
        if f"{start_year}-{(start_year + 1) % 100:02d}" not in INFERRED_SEASONS:
            downloads.append((RSSSF_URL.format(name=rsssf_name(start_year + 1)),
                              RAW_DIRECTORY / "rsssf" / f"{start_year + 1}.html"))
    else:
        downloads.append((leagues.ACTIVE.openfootball_url.format(season=season),
                          RAW_DIRECTORY / "openfootball" / f"{season}.txt"))
    for url, destination in downloads:
        if fetch_sources.download_if_missing(url, destination):
            print("descargado", destination.relative_to(RAW_DIRECTORY), flush=True)
            time.sleep(1)


def follow_table_template(season):
    """Algunos artículos sacan la clasificación a una plantilla aparte: se añade al texto."""
    path = RAW_DIRECTORY / "wikipedia" / f"{season}.txt"
    text = path.read_text(encoding="utf-8")
    if re.search(r"#invoke:\s*sports table", text, re.IGNORECASE):
        return
    found = re.search(r"\{\{\s*(\d{4}[–-]\d{2} Ligue 1 (?:league )?table)", text)
    if not found:
        return
    template_path = RAW_DIRECTORY / "wikipedia" / f"{season}_tabla.tmp"
    title = "Template:" + found[1].replace("-", "–").replace(" ", "_")
    fetch_sources.download_if_missing(WIKIPEDIA_URL.format(title=quote(title)), template_path)
    path.write_text(text + "\n" + template_path.read_text(encoding="utf-8"), encoding="utf-8", newline="")
    template_path.unlink()


def footballcsv_matches(season):
    with open(RAW_DIRECTORY / "footballcsv" / f"{season}.csv", encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if "-" in row["FT"]]
    matches = []
    for row in rows:
        home_goals, away_goals = row["FT"].strip().split("-")
        matches.append({"season": season, "date": sources.parse_footballcsv_date(row["Date"]).isoformat(),
                        "home_team": french.canonical(row["Team 1"]), "away_team": french.canonical(row["Team 2"]),
                        "home_goals": int(home_goals), "away_goals": int(away_goals)})
    return matches


def complete_missing_rounds(season, matches, rounds, warnings):
    """RSSSF omite algún partido suelto: va en la única jornada que les queda libre a los dos equipos."""
    taken = {}
    for match in matches:
        pair = (match["home_team"], match["away_team"])
        if pair in rounds:
            for team in pair:
                taken.setdefault(team, set()).add(rounds[pair])
    for match in matches:
        pair = (match["home_team"], match["away_team"])
        if pair in rounds:
            continue
        free = set(range(1, 39)) - taken[pair[0]] - taken[pair[1]]
        if len(free) != 1:
            raise ValueError(f"{season}: no se puede deducir la jornada de {pair}: {sorted(free)}")
        rounds[pair] = free.pop()
        for team in pair:
            taken[team].add(rounds[pair])
        warnings.append(f"{season} {pair[0]}-{pair[1]}: jornada {rounds[pair]} deducida (falta en RSSSF)")


def inferred_matches(season, warnings, review_rows):
    """Jornada inferida por las fechas; los partidos más dudosos quedan anotados para revisión."""
    matches = footballcsv_matches(season)
    for match in matches:
        match["date"] = date.fromisoformat(match["date"])
    built = infer_matchday.infer_season(matches)
    for match in built:
        match.update(date=match["date"].isoformat(), matchday_source="inferida")
        days_away = match.pop("days_from_reference")
        if match.pop("needs_review"):
            review_rows.append({"season": season, "matchday": match["matchday"], "date": match["date"],
                                "home_team": match["home_team"], "away_team": match["away_team"],
                                "days_from_reference": round(days_away)})
    warnings.append(f"{season}: jornada inferida")
    return built


def build_matches(season, warnings, review_rows):
    start_year = int(season[:4])
    if start_year >= FIRST_OPENFOOTBALL_START_YEAR:
        path = RAW_DIRECTORY / "openfootball" / f"{season}.txt"
        calendar_text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"\s*\[awarded\]", "", calendar_text), encoding="utf-8", newline="")
        built = sources.load_openfootball_season(season, {}, resolve_names=False)
        for match in built:
            match.update(home_team=french.canonical(match["home_team"]),
                         away_team=french.canonical(match["away_team"]),
                         date=match["date"].isoformat(), matchday_source="openfootball")
    elif season in INFERRED_SEASONS:
        built = inferred_matches(season, warnings, review_rows)
    else:
        built = footballcsv_matches(season)
        rounds = french.parse_rsssf_rounds((RAW_DIRECTORY / "rsssf" / f"{start_year + 1}.html").read_bytes())
        complete_missing_rounds(season, built, rounds, warnings)
        for match in built:
            match.update(matchday=rounds[(match["home_team"], match["away_team"])], matchday_source="rsssf")
    for match in built:
        match["away_matchday"] = match["matchday"]
    built.sort(key=lambda match: (match["matchday"], match["date"], match["home_team"]))
    return built


def main():
    matches, standings_rows, relegated_rows, adjustment_rows, warnings = [], [], [], [], []
    review_rows = []
    for season in sources.all_season_labels():
        download_sources(int(season[:4]), season)
        follow_table_template(season)
        matches.extend(build_matches(season, warnings, review_rows))
        table = read_wikipedia_table(RAW_DIRECTORY, season, french.canonical)
        standings_rows.extend(table)
        for row in table:
            if row["position"] > sources.TEAMS_PER_SEASON - RELEGATION_PLACES:
                relegated_rows.append({"season": season, "team": row["team"], "kind": "campo",
                                       "note": "Descenso deportivo"})
            if row["adjustment"]:
                adjustment_rows.append({"season": season, "team": row["team"], "points": row["adjustment"],
                                        "reason": f"Sanción de puntos ({row['adjustment']})"})

    for season, reason, changes in AWARDED_MATCHES:
        adjustment_rows.extend({"season": season, "team": team, "points": points, "reason": reason}
                               for team, points in changes)

    write_csv(DATA_DIRECTORY / "team_aliases.csv", ["source", "source_name", "canonical_name"],
              [{"source": "web", "source_name": team, "canonical_name": team}
               for team in sorted({match["home_team"] for match in matches})])
    write_csv(DATA_DIRECTORY / "matches.csv",
              ["season", "matchday", "away_matchday", "date", "home_team", "away_team", "home_goals",
               "away_goals", "matchday_source"], matches)
    write_csv(DATA_DIRECTORY / "review_jornadas.csv",
              ["season", "matchday", "date", "home_team", "away_team", "days_from_reference"], review_rows)
    write_csv(DATA_DIRECTORY / "standings_final.csv", list(standings_rows[0]), standings_rows)
    write_csv(DATA_DIRECTORY / "relegated.csv", ["season", "team", "kind", "note"], relegated_rows)
    write_csv(DATA_DIRECTORY / "adjustments.csv", ["season", "team", "points", "reason"], adjustment_rows)
    print(f"{len(matches)} partidos de {len(sources.all_season_labels())} temporadas")
    print("Sanciones:", [(row["season"], row["team"], row["points"]) for row in adjustment_rows])
    for warning in warnings:
        print("aviso:", warning)


if __name__ == "__main__":
    main()
