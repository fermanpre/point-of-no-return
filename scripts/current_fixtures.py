"""Partidos que faltan de la temporada en curso (data/laliga/fixtures_current.csv).

El calendario sale de openfootball/espana, que trae la jornada de los 380 partidos pero solo
una fecha orientativa por jornada y, en las jornadas lejanas, sin hora. La fecha y la hora
reales de la próxima jornada salen de fixtures.csv de football-data.co.uk, cuya hora es la del
Reino Unido: España peninsular va una hora por delante todo el año (los dos cambian de hora el
mismo día).

Cada fila lleva «exact» = 1 cuando la fecha y la hora están anunciadas (football-data o, en la
Premier, las jornadas del calendario que ya tienen horario de televisión).
"""

import csv
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import laliga_sources as sources
import leagues

FIXTURES_PATH = leagues.ACTIVE.data_directory / "fixtures_current.csv"
FIXTURE_COLUMNS = ["matchday", "date", "time", "home_team", "away_team", "exact"]
DISPLAY_TIME_AHEAD_OF_UK = timedelta(hours=leagues.ACTIVE.hours_ahead_of_uk)

# Línea de partido del calendario: con hora o sin ella, con resultado o sin él.
CALENDAR_LINE_PATTERN = re.compile(
    r"^\s+(?:(?P<time>\d{1,2}:\d{2})\s+)?(?P<home>.+?)\s+v\s+(?P<away>.+?)"
    r"(?:\s+\d+-\d+(?:\s+\(\d+-\d+\))?)?\s*$"
)


def parse_calendar(text, aliases, season):
    """Los 380 partidos del calendario de openfootball: jornada, fecha, hora (si la hay) y equipos."""
    start_year = int(season[:4])
    calendar = []
    matchday = None
    match_date = None
    kickoff_time = ""
    for line in text.splitlines():
        header = sources.MATCHDAY_HEADER_PATTERN.match(line.strip())
        if header:
            matchday = int(header["number"])
            continue
        date_line = sources.DATE_LINE_PATTERN.match(line.strip())
        if date_line:
            month = sources.MONTH_NUMBERS[date_line["month"]]
            if date_line["year"]:
                year = int(date_line["year"])
            elif (sources.FIRST_MONTH_OF_SECOND_CALENDAR_YEAR <= month
                  <= sources.LAST_MONTH_OF_SECOND_CALENDAR_YEAR):
                year = start_year + 1
            else:
                year = start_year
            match_date = date(year, month, int(date_line["day"]))
            kickoff_time = ""
            continue
        match_line = CALENDAR_LINE_PATTERN.match(line)
        if match_line and matchday is not None and match_date is not None:
            kickoff_time = match_line["time"] or kickoff_time
            calendar.append({
                "matchday": matchday,
                "date": match_date.isoformat(),
                "time": kickoff_time,
                "home_team": aliases[("openfootball", match_line["home"].strip())],
                "away_team": aliases[("openfootball", match_line["away"].strip())],
                "exact": 0,
            })
    if len(calendar) != sources.MATCHES_PER_SEASON:
        raise ValueError(f"El calendario tiene {len(calendar)} partidos y no {sources.MATCHES_PER_SEASON}")
    if leagues.ACTIVE.calendar_times_are_announced:
        mark_announced_times(calendar)
    return calendar


def mark_announced_times(calendar):
    """Una jornada con varias horas distintas ya tiene horario; si todas coinciden, es un relleno."""
    times_by_matchday = {}
    for fixture in calendar:
        times_by_matchday.setdefault(fixture["matchday"], set()).add(fixture["time"])
    for fixture in calendar:
        if len(times_by_matchday[fixture["matchday"]] - {""}) > 1 and fixture["time"]:
            fixture["exact"] = 1
        else:
            fixture["time"] = ""


def parse_football_data_fixtures(text, aliases):
    """Fecha y hora (la que muestra la web) de los próximos partidos de la liga, por pareja de equipos."""
    exact_by_pair = {}
    for row in csv.DictReader(text.splitlines()):
        if row.get("Div") != leagues.ACTIVE.football_data_division or not row.get("Time"):
            continue
        home_key = ("football-data", row["HomeTeam"].strip())
        away_key = ("football-data", row["AwayTeam"].strip())
        if home_key not in aliases or away_key not in aliases:
            continue
        uk_time = datetime.strptime(row["Date"].strip() + " " + row["Time"].strip(), "%d/%m/%Y %H:%M")
        spain_time = uk_time + DISPLAY_TIME_AHEAD_OF_UK
        exact_by_pair[(aliases[home_key], aliases[away_key])] = (spain_time.date().isoformat(), spain_time.strftime("%H:%M"))
    return exact_by_pair


def remaining_fixtures(calendar, played_pairs, exact_by_pair, previous_rows):
    """Partidos sin jugar. Si no hay dato nuevo de football-data se conserva el que ya se tenía exacto."""
    previous_exact = {}
    for row in previous_rows:
        if row["exact"] == "1":
            previous_exact[(row["home_team"], row["away_team"])] = (row["date"], row["time"])
    remaining = []
    for fixture in calendar:
        pair = (fixture["home_team"], fixture["away_team"])
        if pair in played_pairs:
            continue
        row = dict(fixture)
        exact = exact_by_pair.get(pair) or (None if row["exact"] else previous_exact.get(pair))
        if exact:
            row["date"], row["time"], row["exact"] = exact[0], exact[1], 1
        remaining.append(row)
    remaining.sort(key=lambda row: (row["matchday"], row["date"], row["time"], row["home_team"]))
    return remaining


def read_fixtures(path=FIXTURES_PATH):
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def to_text_rows(rows):
    return [{column: str(row[column]) for column in FIXTURE_COLUMNS} for row in rows]


def write_fixtures(rows, path=FIXTURES_PATH):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIXTURE_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(to_text_rows(rows))
