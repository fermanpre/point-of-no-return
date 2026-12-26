"""Genera los datos de la Serie A en data/serie-a/.

Solo usa fuentes que permiten compartir los datos:

- Resultados y fechas: footballcsv (CC0) de 2004-05 a 2012-13 y openfootball (CC0) desde 2013-14.
- Jornada oficial: calendario de la Wikipedia en italiano (CC BY-SA 4.0) hasta 2012-13 y
  openfootball desde 2013-14.
- Clasificación final y sanciones: Wikipedia en inglés (CC BY-SA 4.0).

La 2005-06 es la excepción: las sanciones del Calciopoli se impusieron con la liga terminada,
así que su clasificación se calcula con los resultados del campo.

Uso:
    python scripts/build_serie_a.py
"""

import csv
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

os.environ["PONR_LEAGUE"] = "serie-a"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sources
import laliga_sources as sources
import leagues
import standings
from italian import canonical, parse_calendar
from season_tables import read_wikipedia_table, write_csv

DATA_DIRECTORY = leagues.ACTIVE.data_directory
RAW_DIRECTORY = leagues.ACTIVE.raw_directory
FIRST_OPENFOOTBALL_START_YEAR = 2013
SEASON_SANCTIONED_AFTERWARDS = "2005-06"
RELEGATION_PLACES = 3

FOOTBALLCSV_URL = "https://raw.githubusercontent.com/footballcsv/france/master/{season}/it.csv"
WIKIPEDIA_URL = "https://{language}.wikipedia.org/w/index.php?title={title}&action=raw"

def download_sources(start_year, season):
    english_title = f"{start_year}–{(start_year + 1) % 100:02d}_Serie_A"
    downloads = [(WIKIPEDIA_URL.format(language="en", title=quote(english_title)),
                  RAW_DIRECTORY / "wikipedia" / f"{season}.txt")]
    if start_year < FIRST_OPENFOOTBALL_START_YEAR:
        downloads.append((FOOTBALLCSV_URL.format(season=season), RAW_DIRECTORY / "footballcsv" / f"{season}.csv"))
        downloads.append((WIKIPEDIA_URL.format(language="it", title=f"Serie_A_{start_year}-{start_year + 1}"),
                          RAW_DIRECTORY / "wikipedia_it" / f"{season}.txt"))
    else:
        downloads.append((leagues.ACTIVE.openfootball_url.format(season=season),
                          RAW_DIRECTORY / "openfootball" / f"{season}.txt"))
    for url, destination in downloads:
        if fetch_sources.download_if_missing(url, destination):
            print("descargado", destination.relative_to(RAW_DIRECTORY), flush=True)
            time.sleep(1)


def download_table_template(season):
    """Desde 2017-18 la clasificación está en una plantilla aparte: se añade al texto de la temporada."""
    path = RAW_DIRECTORY / "wikipedia" / f"{season}.txt"
    text = path.read_text(encoding="utf-8")
    if re.search(r"#invoke:\s*sports table", text, re.IGNORECASE):
        return
    title = re.search(r"\{\{\s*(\d{4}[–-]\d{2} Serie A table)", text).group(1).replace("-", "–")
    template_path = RAW_DIRECTORY / "wikipedia" / f"{season}_tabla.tmp"
    url = WIKIPEDIA_URL.format(language="en", title=quote("Template:" + title.replace(" ", "_")))
    fetch_sources.download_if_missing(url, template_path)
    path.write_text(text + "\n" + template_path.read_text(encoding="utf-8"), encoding="utf-8", newline="")
    template_path.unlink()
    time.sleep(1)


def footballcsv_results(season):
    """Resultados de footballcsv. Si un cruce se repite (el desempate de 2004-05), vale el primero."""
    matches = {}
    with open(RAW_DIRECTORY / "footballcsv" / f"{season}.csv", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows.sort(key=lambda row: sources.parse_footballcsv_date(row["Date"]))
    for row in rows:
        home_goals, away_goals = row["FT"].strip().split("-")
        pair = (canonical(row["Team 1"]), canonical(row["Team 2"]))
        matches.setdefault(pair, {
            "date": sources.parse_footballcsv_date(row["Date"]).isoformat(),
            "home_team": pair[0], "away_team": pair[1],
            "home_goals": int(home_goals), "away_goals": int(away_goals),
        })
    return matches


def openfootball_matches(season):
    path = RAW_DIRECTORY / "openfootball" / f"{season}.txt"
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"\s*\[awarded\]", "", text), encoding="utf-8", newline="")
    built = sources.load_openfootball_season(season, {}, resolve_names=False)
    for match in built:
        match["home_team"], match["away_team"] = canonical(match["home_team"]), canonical(match["away_team"])
        match["date"] = match["date"].isoformat()
    return built


def build_matches(season, warnings):
    if int(season[:4]) >= FIRST_OPENFOOTBALL_START_YEAR:
        built = [dict(match, matchday_source="openfootball") for match in openfootball_matches(season)]
    else:
        results = footballcsv_results(season)
        calendar = parse_calendar((RAW_DIRECTORY / "wikipedia_it" / f"{season}.txt").read_text(encoding="utf-8"))
        built = []
        for pair, match in results.items():
            matchday, home_goals, away_goals = calendar[pair]
            if (home_goals, away_goals) != (match["home_goals"], match["away_goals"]):
                warnings.append(f"{season} {pair[0]}-{pair[1]}: footballcsv {match['home_goals']}-"
                                f"{match['away_goals']}, Wikipedia {home_goals}-{away_goals}")
            built.append(dict(match, season=season, matchday=matchday, matchday_source="wikipedia-it"))
    for match in built:
        match["away_matchday"] = match["matchday"]
    built.sort(key=lambda match: (match["matchday"], match["date"], match["home_team"]))
    return built


def table_on_the_pitch(season, season_matches):
    """Clasificación calculada solo con los resultados, sin las sanciones posteriores."""
    totals = standings.accumulate(season_matches)
    table = []
    for position, (team, points, _, _) in enumerate(standings.final_standings(season_matches), start=1):
        results = [(match["home_goals"], match["away_goals"]) if match["home_team"] == team
                   else (match["away_goals"], match["home_goals"])
                   for match in season_matches if team in (match["home_team"], match["away_team"])]
        table.append({
            "season": season, "position": position, "team": team, "played": len(results),
            "won": sum(1 for scored, conceded in results if scored > conceded),
            "drawn": sum(1 for scored, conceded in results if scored == conceded),
            "lost": sum(1 for scored, conceded in results if scored < conceded),
            "goals_for": totals[team]["goals_for"], "goals_against": totals[team]["goals_against"],
            "adjustment": 0, "points": points, "status": "",
        })
    return table


def main():
    seasons = sources.all_season_labels()
    matches, standings_rows, relegated_rows, adjustment_rows, warnings = [], [], [], [], []
    for season in seasons:
        download_sources(int(season[:4]), season)
        download_table_template(season)
        season_matches = build_matches(season, warnings)
        matches.extend(season_matches)
        if season == SEASON_SANCTIONED_AFTERWARDS:
            table = table_on_the_pitch(season, season_matches)
        else:
            table = read_wikipedia_table(RAW_DIRECTORY, season, canonical)
        standings_rows.extend(table)
        for row in table:
            if row["position"] > sources.TEAMS_PER_SEASON - RELEGATION_PLACES:
                relegated_rows.append({"season": season, "team": row["team"], "kind": "campo",
                                       "note": "Descenso deportivo"})
            if row["adjustment"]:
                adjustment_rows.append({"season": season, "team": row["team"], "points": row["adjustment"],
                                        "reason": f"Sanción de puntos ({row['adjustment']})"})

    # La temporada en curso se lee con estos alias: nombre de openfootball -> nombre de la web.
    aliases = {}
    for path in sorted((RAW_DIRECTORY / "openfootball").glob("*.txt")):
        for match in sources.load_openfootball_season(path.stem, {}, resolve_names=False):
            for name in (match["home_team"], match["away_team"]):
                aliases[name] = canonical(name)
    write_csv(DATA_DIRECTORY / "team_aliases.csv", ["source", "source_name", "canonical_name"],
              [{"source": "openfootball", "source_name": name, "canonical_name": team}
               for name, team in sorted(aliases.items())])
    write_csv(DATA_DIRECTORY / "matches.csv",
              ["season", "matchday", "away_matchday", "date", "home_team", "away_team", "home_goals",
               "away_goals", "matchday_source"],
              [{key: value for key, value in match.items()} for match in matches])
    write_csv(DATA_DIRECTORY / "standings_final.csv", list(standings_rows[0]), standings_rows)
    write_csv(DATA_DIRECTORY / "relegated.csv", ["season", "team", "kind", "note"], relegated_rows)
    write_csv(DATA_DIRECTORY / "adjustments.csv", ["season", "team", "points", "reason"], adjustment_rows)
    print(f"{len(matches)} partidos de {len(seasons)} temporadas")
    print("Sanciones:", [(row["season"], row["team"], row["points"]) for row in adjustment_rows])
    for warning in warnings:
        print("aviso:", warning)


if __name__ == "__main__":
    main()
