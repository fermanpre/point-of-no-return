"""Actualiza la temporada en curso y regenera el gráfico.

La jornada de cada partido sale del calendario de openfootball/espana y el resultado y
la fecha, de football-data.co.uk (openfootball tarda semanas en anotar resultados).
La temporada en curso no entra en las curvas históricas.

Pensado para ejecutarse a diario desde el Programador de tareas de Windows: solo
regenera y vuelca a P: cuando hay resultados nuevos o corregidos.

Uso:
    python scripts\\update_current_season.py
"""

import csv
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sources
import laliga_sources as sources
import plot_line

CURRENT_START_YEAR = 2026
CURRENT_SEASON = sources.season_label(CURRENT_START_YEAR)

CURRENT_PATH = sources.REPOSITORY_ROOT / "data" / "laliga" / "current_season.csv"
LOG_PATH = sources.REPOSITORY_ROOT.parent / "_point_of_no_return_update.log"
SYNC_TOOL_PATH = Path(r"P:\Claude Code\Trabajo_Local\sincronizar_proyecto.py")
COLUMNS = ["season", "matchday", "date", "home_team", "away_team", "home_goals", "away_goals"]

# Línea de partido del calendario, con o sin resultado.
FIXTURE_PATTERN = re.compile(
    r"^\s+(?:\d{1,2}:\d{2}\s+)?(?P<home>.+?)\s+v\s+(?P<away>.+?)"
    r"(?:\s+\d+-\d+(?:\s+\(\d+-\d+\))?)?\s*$"
)


def log(message):
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"{datetime.now():%Y-%m-%d %H:%M} {message}\n")
    if sys.stdout is not None:
        print(message)


def download(url):
    request = Request(url, headers={"User-Agent": fetch_sources.USER_AGENT})
    with urlopen(request, timeout=60) as response:
        return response.read()


def load_fixtures(text, aliases):
    """Devuelve {(local, visitante): jornada}."""
    fixtures = {}
    matchday = None
    for line in text.splitlines():
        header = sources.MATCHDAY_HEADER_PATTERN.match(line.strip())
        if header:
            matchday = int(header["number"])
            continue
        fixture = FIXTURE_PATTERN.match(line) or sources.MATCH_LINE_PATTERN.match(line)
        if fixture:
            home_team = aliases[("openfootball", fixture["home"].strip())]
            away_team = aliases[("openfootball", fixture["away"].strip())]
            fixtures[(home_team, away_team)] = matchday
    if len(fixtures) != sources.MATCHES_PER_SEASON:
        raise ValueError(f"El calendario tiene {len(fixtures)} partidos y no {sources.MATCHES_PER_SEASON}")
    return fixtures


def load_results(text, fixtures, aliases):
    matches = []
    for row in csv.DictReader(text.splitlines()):
        if not row.get("HomeTeam") or not row.get("FTHG"):
            continue
        home_team = aliases[("football-data", row["HomeTeam"].strip())]
        away_team = aliases[("football-data", row["AwayTeam"].strip())]
        matches.append(
            {
                "season": CURRENT_SEASON,
                "matchday": fixtures[(home_team, away_team)],
                "date": sources.parse_football_data_date(row["Date"]).isoformat(),
                "home_team": home_team,
                "away_team": away_team,
                "home_goals": row["FTHG"],
                "away_goals": row["FTAG"],
            }
        )
    matches.sort(key=lambda match: (match["matchday"], match["date"], match["home_team"]))
    return matches


def read_previous():
    if not CURRENT_PATH.exists():
        return []
    with open(CURRENT_PATH, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def update():
    aliases = sources.load_aliases()
    calendar_text = download(fetch_sources.OPENFOOTBALL_URL.format(season=CURRENT_SEASON)).decode("utf-8")
    results_url = fetch_sources.FOOTBALL_DATA_URL.format(code=fetch_sources.football_data_code(CURRENT_START_YEAR))
    results_text = download(results_url).decode("utf-8-sig", errors="replace")
    matches = load_results(results_text, load_fixtures(calendar_text, aliases), aliases)

    previous = read_previous()
    if len(matches) < len(previous):
        raise ValueError(f"La fuente trae {len(matches)} partidos y ya había {len(previous)}: no se toca nada")
    current = [{column: str(match[column]) for column in COLUMNS} for match in matches]
    if current == previous:
        log(f"Sin novedades ({len(matches)} partidos)")
        return

    with open(CURRENT_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(current)
    plot_line.main()
    log(f"Actualizado: {len(previous)} -> {len(matches)} partidos")

    result = subprocess.run(
        [sys.executable, str(SYNC_TOOL_PATH), "volcar", "point-of-no-return"],
        capture_output=True,
    )
    log(f"Volcado a P: terminado con código {result.returncode} (0 bien, 2 conflicto, 1 error)")


def main():
    try:
        update()
    except Exception as error:
        log(f"ERROR: {type(error).__name__}: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
