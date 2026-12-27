"""Actualiza la temporada en curso, regenera el gráfico y lo sube al repositorio.

La jornada de cada partido sale del calendario de openfootball/espana y el resultado y
la fecha, de football-data.co.uk (openfootball tarda semanas en anotar resultados).
Como football-data publica con días de retraso, lo que aún no trae se toma de la tabla
cruzada de Wikipedia en español (wikipedia_results.py).
La temporada en curso no entra en las curvas históricas.

Pensado para ejecutarse a diario desde el Programador de tareas de Windows: solo
regenera y vuelca a P: cuando hay resultados nuevos o corregidos. El commit incluye
solo los datos de la temporada en curso y el gráfico; si un push falla, se reintenta en
la siguiente ejecución.

Uso:
    python scripts\\update_current_season.py
"""

import csv
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import current_fixtures
import fetch_sources
import italian
import laliga_sources as sources
import leagues
import plot_line
import two_points
import wikipedia_results

CURRENT_START_YEAR = 2026
CURRENT_SEASON = sources.season_label(CURRENT_START_YEAR)

CURRENT_PATH = leagues.ACTIVE.data_directory / "current_season.csv"
OTHER_LEAGUES = [key for key, league in leagues.LEAGUES.items() if key != "laliga" and league.has_current_season]
LOG_PATH = sources.REPOSITORY_ROOT.parent / "_point_of_no_return_update.log"
SYNC_TOOL_PATH = Path(r"P:\Claude Code\Trabajo_Local\sincronizar_proyecto.py")
COLUMNS = ["season", "matchday", "date", "home_team", "away_team", "home_goals", "away_goals"]

PAGE_NAMES = ["no_return", "max_return", "seguimiento", "historial", "proximo", "predictor"]
INFO_PAGE_NAMES = ["acerca", "autor", "cerveza", "enlaces", "privacidad", "licencia"]


def published_files():
    """Ficheros que la actualización automática sube al repositorio, de todas las ligas."""
    files = [f"docs/{name}.html" for name in INFO_PAGE_NAMES]
    files += [f"docs/{two_points.SITE_FOLDER}/{name}.html" for name in INFO_PAGE_NAMES]
    # Cada liga, y su copia con las temporadas de 2 puntos.
    for league in [*leagues.LEAGUES.values(), *map(leagues.with_two_point_seasons, leagues.LEAGUES.values())]:
        data = league.data_directory.relative_to(sources.REPOSITORY_ROOT).as_posix()
        output = league.output_directory.relative_to(sources.REPOSITORY_ROOT).as_posix()
        site = league.site_directory.relative_to(sources.REPOSITORY_ROOT).as_posix()
        candidates = [f"{data}/current_season.csv", f"{data}/fixtures_current.csv",
                      f"{output}/line_of_no_return.html", f"{site}/index.html"]
        for name in PAGE_NAMES:
            candidates.extend([f"{output}/{name}.html", f"{site}/{name}.html"])
        files.extend(path for path in candidates if (sources.REPOSITORY_ROOT / path).exists())
    return files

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


def add_wikipedia_results(wikitext, matches, fixtures, previous, calendar, previous_fixtures, schedule, aliases):
    """Añade los partidos ya jugados que football-data todavía no ha publicado."""
    published = {(match["home_team"], match["away_team"]): match for match in matches}
    previous_by_pair = {(row["home_team"], row["away_team"]): row for row in previous}
    try:
        results, conflicts = wikipedia_results.parse_results(wikitext, aliases)
    except Exception as error:
        log(f"AVISO: no se pudo leer Wikipedia ({type(error).__name__}: {error}); se conserva lo que ya había")
        return matches + [row for pair, row in previous_by_pair.items() if pair not in published]

    known_dates = {(row["home_team"], row["away_team"]): row["date"] for row in calendar}
    known_dates.update({(row["home_team"], row["away_team"]): row["date"] for row in previous_fixtures})
    known_dates.update({pair: scheduled[0] for pair, scheduled in schedule.items()})
    known_dates.update({pair: row["date"] for pair, row in previous_by_pair.items()})

    for home_team, away_team in conflicts:
        log(f"AVISO: Wikipedia se contradice en {home_team} - {away_team}; no se toma")

    today = datetime.now().date().isoformat()
    added = []
    for pair, (home_goals, away_goals) in results.items():
        if pair in published:
            official = (int(published[pair]["home_goals"]), int(published[pair]["away_goals"]))
            if official != (home_goals, away_goals):
                log(f"AVISO: {pair[0]} - {pair[1]}: football-data dice {official[0]}-{official[1]} "
                    f"y Wikipedia {home_goals}-{away_goals}; vale football-data")
            continue
        if known_dates[pair] > today:
            log(f"AVISO: Wikipedia da resultado a {pair[0]} - {pair[1]} antes de su fecha ({known_dates[pair]}); se ignora")
            continue
        added.append({
            "season": CURRENT_SEASON, "matchday": fixtures[pair], "date": known_dates[pair],
            "home_team": pair[0], "away_team": pair[1], "home_goals": home_goals, "away_goals": away_goals,
        })
    if added:
        log(f"{len(added)} partidos tomados de Wikipedia, aún sin publicar en football-data")
    return matches + added


def add_italian_results(matches, fixtures, previous, calendar):
    """Añade los resultados del calendario de la temporada en la Wikipedia en italiano."""
    title = f"Serie_A_{CURRENT_START_YEAR}-{CURRENT_START_YEAR + 1}"
    try:
        wikitext = download(f"https://it.wikipedia.org/w/index.php?title={title}&action=raw").decode("utf-8")
        results = italian.parse_current_results(wikitext)
    except Exception as error:
        log(f"AVISO: no se pudo leer la Wikipedia en italiano ({type(error).__name__}: {error})")
        return matches
    dates = {(row["home_team"], row["away_team"]): row["date"] for row in calendar}
    dates.update({(row["home_team"], row["away_team"]): row["date"] for row in previous})
    today = datetime.now().date().isoformat()
    added = []
    for pair, (home_goals, away_goals) in results.items():
        if pair not in fixtures:
            log(f"AVISO: {pair[0]} - {pair[1]} no está en el calendario; se ignora")
            continue
        # La fecha del calendario es la del sábado o domingo de la jornada: se admite jugar antes.
        date_played = min(dates[pair], today)
        added.append({"season": CURRENT_SEASON, "matchday": fixtures[pair], "date": date_played,
                      "home_team": pair[0], "away_team": pair[1],
                      "home_goals": home_goals, "away_goals": away_goals})
    return matches + added


def add_openfootball_results(calendar_text, matches, fixtures, previous, calendar, aliases):
    """Añade los resultados que openfootball ya tiene y football-data todavía no ha publicado."""
    known_pairs = {(match["home_team"], match["away_team"]) for match in matches}
    dates = {(row["home_team"], row["away_team"]): row["date"] for row in calendar}
    added = []
    for line in calendar_text.splitlines():
        played = sources.VERSUS_LINE_PATTERN.match(line)
        if not played:
            continue
        pair = (aliases[("openfootball", played["home"].strip())], aliases[("openfootball", played["away"].strip())])
        if pair in known_pairs:
            continue
        added.append({"season": CURRENT_SEASON, "matchday": fixtures[pair], "date": dates[pair],
                      "home_team": pair[0], "away_team": pair[1],
                      "home_goals": played["home_goals"], "away_goals": played["away_goals"]})
        known_pairs.add(pair)
    if added:
        log(f"{len(added)} partidos tomados de openfootball, aún sin publicar en football-data")
    # Lo que ya se tenía no se pierde si una fuente deja de traerlo.
    missing = [row for row in previous if (row["home_team"], row["away_team"]) not in known_pairs]
    return matches + added + missing


def read_previous():
    if not CURRENT_PATH.exists():
        return []
    with open(CURRENT_PATH, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def run_git(*arguments):
    """Ejecuta git sin abrir ventana ni esperar contraseñas. Lanza un error si falla."""
    result = subprocess.run(
        ["git", *arguments],
        cwd=sources.REPOSITORY_ROOT,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {arguments[0]}: {result.stderr.strip()}")
    return result.stdout.strip()


def publish():
    """Hace commit de los ficheros de la temporada en curso y push de lo pendiente."""
    branch = run_git("rev-parse", "--abbrev-ref", "HEAD")
    if branch != "main":
        log(f"Sin commit ni push: la rama activa es {branch} y no main")
        return
    files = published_files()
    if run_git("status", "--porcelain", "--", *files):
        run_git("add", "--", *files)
        run_git("commit", "-m", f"Temporada {CURRENT_SEASON}: actualización automática", "--", *files)
        log("Commit hecho")
    if run_git("rev-list", "--count", "origin/main..HEAD") != "0":
        run_git("push", "origin", "main")
        log("Push hecho")


def update():
    aliases = sources.load_aliases()
    if not leagues.ACTIVE.current_from_football_data:
        aliases = italian.AliasesByKeyword(aliases)
    calendar_text = download(leagues.ACTIVE.openfootball_url.format(season=CURRENT_SEASON)).decode("utf-8")
    results_text = ""
    if leagues.ACTIVE.current_from_football_data:
        results_url = ("https://www.football-data.co.uk/mmz4281/"
                       f"{fetch_sources.football_data_code(CURRENT_START_YEAR)}/{leagues.ACTIVE.football_data_division}.csv")
        results_text = download(results_url).decode("utf-8-sig", errors="replace")
    fixtures = load_fixtures(calendar_text, aliases)
    matches = load_results(results_text, fixtures, aliases)

    previous = read_previous()
    calendar = current_fixtures.parse_calendar(calendar_text, aliases, CURRENT_SEASON)
    previous_fixtures = current_fixtures.read_fixtures()
    schedule = {}
    if leagues.ACTIVE.supplements_from_wikipedia:
        try:
            wikitext = download(wikipedia_results.page_url(CURRENT_SEASON)).decode("utf-8")
        except Exception as error:
            log(f"AVISO: no se pudo descargar la página de Wikipedia ({type(error).__name__}: {error})")
            wikitext = ""
        schedule = wikipedia_results.parse_schedule(wikitext, aliases, CURRENT_START_YEAR)
        matches = add_wikipedia_results(wikitext, matches, fixtures, previous, calendar, previous_fixtures, schedule, aliases)
    else:
        if not leagues.ACTIVE.current_from_football_data:
            matches = add_italian_results(matches, fixtures, previous, calendar)
        matches = add_openfootball_results(calendar_text, matches, fixtures, previous, calendar, aliases)
    matches.sort(key=lambda match: (int(match["matchday"]), match["date"], match["home_team"]))
    if len(matches) < len(previous):
        raise ValueError(f"La fuente trae {len(matches)} partidos y ya había {len(previous)}: no se toca nada")
    current = [{column: str(match[column]) for column in COLUMNS} for match in matches]

    # Partidos que faltan: calendario de openfootball con la fecha y la hora reales de la próxima jornada.
    try:
        fixtures_text = ""
        if leagues.ACTIVE.current_from_football_data:
            fixtures_text = download(fetch_sources.FOOTBALL_DATA_FIXTURES_URL).decode("utf-8-sig", errors="replace")
        exact_by_pair = current_fixtures.parse_football_data_fixtures(fixtures_text, aliases)
    except Exception as error:
        log(f"AVISO: no se pudo leer fixtures.csv de football-data ({type(error).__name__}: {error}); se conservan las horas ya conocidas")
        exact_by_pair = {}
    played_pairs = {(match["home_team"], match["away_team"]) for match in matches}
    # Si las dos fuentes anuncian el partido, vale la de football-data.
    exact_by_pair = {**schedule, **exact_by_pair}
    remaining = current_fixtures.remaining_fixtures(calendar, played_pairs, exact_by_pair, previous_fixtures)
    fixtures_changed = current_fixtures.to_text_rows(remaining) != previous_fixtures

    if current == previous and not fixtures_changed:
        log(f"{leagues.ACTIVE.name}: sin novedades ({len(matches)} partidos)")
        return

    with open(CURRENT_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(current)
    current_fixtures.write_fixtures(remaining)
    plot_line.main()
    # La copia del sitio con las temporadas de 2 puntos enseña la misma temporada en curso.
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "plot_line.py")], check=True,
                   env={**os.environ, "PONR_TWO_POINTS": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log(f"{leagues.ACTIVE.name}: actualizado {len(previous)} -> {len(matches)} partidos; faltan {len(remaining)}")

    result = subprocess.run(
        [sys.executable, str(SYNC_TOOL_PATH), "volcar", "point-of-no-return"],
        capture_output=True,
    )
    log(f"Volcado a P: terminado con código {result.returncode} (0 bien, 2 conflicto, 1 error)")


def main():
    # Cada liga se actualiza en su propio proceso, porque la configuración se fija al importar.
    # El proceso principal (Primera División) lanza las demás y hace un único commit al final.
    failed = False
    try:
        update()
    except Exception as error:
        log(f"ERROR ({leagues.ACTIVE.name}): {type(error).__name__}: {error}")
        failed = True
    if leagues.ACTIVE.key == "laliga":
        for key in OTHER_LEAGUES:
            result = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                                    env={**os.environ, "PONR_LEAGUE": key},
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            failed = failed or result.returncode != 0
        try:
            publish()
        except Exception as error:
            log(f"ERROR al publicar: {type(error).__name__}: {error}")
            failed = True
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
