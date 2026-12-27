"""Carga de las fuentes crudas de la liga activa (ver leagues.py) con nombres de equipo normalizados.

Cada partido se devuelve como un diccionario con las claves:
season, matchday (None si la fuente no la trae), date (datetime.date),
home_team, away_team, home_goals, away_goals.
"""

import csv
import re
from datetime import date, datetime
from pathlib import Path

import leagues
import two_points

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
RAW_DIRECTORY = leagues.ACTIVE.raw_directory
ALIASES_PATH = leagues.ACTIVE.data_directory / "team_aliases.csv"

FIRST_START_YEAR = leagues.ACTIVE.first_start_year
LAST_START_YEAR = leagues.ACTIVE.last_start_year
MATCHES_PER_SEASON = 380
TEAMS_PER_SEASON = 20


def season_label(start_year):
    """1997 -> '1997-98'."""
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def all_season_labels():
    years = leagues.ACTIVE.season_start_years or (
        list(leagues.ACTIVE.earlier_start_years) + list(range(FIRST_START_YEAR, LAST_START_YEAR + 1)))
    if leagues.TWO_POINTS:
        years = sorted([*two_points.START_YEARS[leagues.ACTIVE.key], *years])
    return [season_label(year) for year in years]


def load_aliases():
    """Devuelve {(fuente, nombre_en_la_fuente): nombre_canónico}."""
    aliases = {}
    with open(ALIASES_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            aliases[(row["source"], row["source_name"])] = row["canonical_name"]
    return aliases


def parse_football_data_date(text):
    """'15/08/2025' o '31/08/97' -> date."""
    day_text, month_text, year_text = text.strip().split("/")
    year = int(year_text)
    if year < 100:
        year += 1900 if year >= 90 else 2000
    return date(year, int(month_text), int(day_text))


def parse_footballcsv_date(text):
    """'Sat Aug 17 2013' -> date."""
    return datetime.strptime(text.strip(), "%a %b %d %Y").date()


def load_football_data_season(season, aliases):
    """Partidos de una temporada de football-data.co.uk (sin jornada)."""
    path = RAW_DIRECTORY / "footballdata" / f"{season}.csv"
    matches = []
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle):
            if not row.get("HomeTeam") or not row.get("FTHG"):
                continue
            matches.append(
                {
                    "season": season,
                    "matchday": None,
                    "date": parse_football_data_date(row["Date"]),
                    "home_team": aliases[("football-data", row["HomeTeam"].strip())],
                    "away_team": aliases[("football-data", row["AwayTeam"].strip())],
                    "home_goals": int(row["FTHG"]),
                    "away_goals": int(row["FTAG"]),
                }
            )
    return matches


def load_footballcsv_season(season, aliases):
    """Partidos de una temporada de footballcsv/espana (con jornada oficial)."""
    path = RAW_DIRECTORY / "footballcsv" / f"{season}.csv"
    matches = []
    with open(path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            full_time_text = row["FT"].strip()
            if "-" not in full_time_text:
                continue
            home_goals_text, away_goals_text = full_time_text.split("-")
            matches.append(
                {
                    "season": season,
                    "matchday": int(row["Round"]),
                    "date": parse_footballcsv_date(row["Date"]),
                    "home_team": aliases[("footballcsv", row["Team 1"].strip())],
                    "away_team": aliases[("footballcsv", row["Team 2"].strip())],
                    "home_goals": int(home_goals_text),
                    "away_goals": int(away_goals_text),
                }
            )
    return matches


def footballcsv_seasons():
    """Temporadas de las que existe fichero de footballcsv."""
    directory = RAW_DIRECTORY / "footballcsv"
    return sorted(path.stem for path in directory.glob("*.csv"))


MATCH_LINE_PATTERN = re.compile(
    r"^\s+(?:\d{1,2}:\d{2}\s+)?(?P<home>.+?)\s+(?P<home_goals>\d+)-(?P<away_goals>\d+)"
    r"(?:\s+\(\d+-\d+\))?\s+(?P<away>.+?)\s*$"
)
VERSUS_LINE_PATTERN = re.compile(
    r"^\s+(?:\d{1,2}:\d{2}\s+)?(?P<home>.+?)\s+v\s+(?P<away>.+?)\s+(?P<home_goals>\d+)-(?P<away_goals>\d+)"
    r"(?:\s+\(\d+-\d+\))?\s*$"
)
MATCHDAY_HEADER_PATTERN = re.compile(
    r"^[▪•]?\s*(?:Matchday\s+|Regular Season\s*-\s*)(?P<number>\d+)\s*$"
)
DATE_LINE_PATTERN = re.compile(
    r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(?P<month>[A-Z][a-z]{2})\s+(?P<day>\d{1,2})(?:\s+(?P<year>\d{4}))?\s*$"
)
MONTH_NUMBERS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}
FIRST_MONTH_OF_SECOND_CALENDAR_YEAR = 1
LAST_MONTH_OF_SECOND_CALENDAR_YEAR = 7


def load_openfootball_season(season, aliases, resolve_names=True):
    """Partidos de una temporada de openfootball/espana (jornada oficial, con aplazados)."""
    start_year = int(season[:4])
    path = RAW_DIRECTORY / "openfootball" / f"{season}.txt"
    matches = []
    current_matchday = None
    current_date = None
    for line in path.read_text(encoding="utf-8").splitlines():
        header = MATCHDAY_HEADER_PATTERN.match(line.strip())
        if header:
            current_matchday = int(header["number"])
            continue
        date_line = DATE_LINE_PATTERN.match(line.strip())
        if date_line:
            month = MONTH_NUMBERS[date_line["month"]]
            if date_line["year"]:
                year = int(date_line["year"])
            elif FIRST_MONTH_OF_SECOND_CALENDAR_YEAR <= month <= LAST_MONTH_OF_SECOND_CALENDAR_YEAR:
                year = start_year + 1
            else:
                year = start_year
            current_date = date(year, month, int(date_line["day"]))
            continue
        match_line = VERSUS_LINE_PATTERN.match(line) or MATCH_LINE_PATTERN.match(line)
        if match_line:
            home_name = match_line["home"].strip()
            away_name = match_line["away"].strip()
            if resolve_names:
                home_name = aliases[("openfootball", home_name)]
                away_name = aliases[("openfootball", away_name)]
            matches.append(
                {
                    "season": season,
                    "matchday": current_matchday,
                    "date": current_date,
                    "home_team": home_name,
                    "away_team": away_name,
                    "home_goals": int(match_line["home_goals"]),
                    "away_goals": int(match_line["away_goals"]),
                }
            )
    return matches


def openfootball_seasons():
    """Temporadas de las que existe fichero de openfootball."""
    directory = RAW_DIRECTORY / "openfootball"
    return sorted(path.stem for path in directory.glob("*.txt"))
