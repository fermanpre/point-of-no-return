"""Comprueba la jornada inferida de matches.csv contra BDFutbol (solo verificación).

Uso restringido: BDFutbol no permite redistribuir sus datos como dataset, así que
este script NO escribe sus datos en el repositorio. Descarga una página por
temporada a ..\\_point_of_no_return_cache_bdfutbol\\ (fuera del proyecto), compara y solo imprime
las discrepancias. Fuente citada: BDFutbol (bdfutbol.com).

Uso:
    .venv\\Scripts\\python scripts\\check_with_bdfutbol.py [temporada ...]
Sin argumentos comprueba todas las temporadas con jornada inferida.
"""

import csv
import json
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources

# Caché fuera de la carpeta del proyecto: son datos de terceros que no deben acabar en el
# repositorio ni en las copias del proyecto.
CACHE_DIRECTORY = sources.REPOSITORY_ROOT.parent / "_point_of_no_return_cache_bdfutbol"
MATCHES_PATH = sources.REPOSITORY_ROOT / "data" / "laliga" / "matches.csv"
PAGE_URL = "https://www.bdfutbol.com/es/t/t{season}.html?tab=results&jornada=1"
USER_AGENT = "point-of-no-return/0.1 (personal research, verification only)"
PAUSE_BETWEEN_DOWNLOADS_SECONDS = 30.0

# Nombres de BDFutbol que no coinciden con el nombre canónico del repositorio.
BDFUTBOL_TO_CANONICAL = {
    "Barcelona": "FC Barcelona",
    "Betis": "Real Betis",
    "Oviedo": "Real Oviedo",
    "Salamanca": "UD Salamanca",
    "Valladolid": "Real Valladolid",
    "Zaragoza": "Real Zaragoza",
    "Murcia": "Real Murcia",
    "Recreativo": "Recreativo de Huelva",
    "Rayo Vallecano": "Rayo Vallecano",
    "Gimnàstic": "Gimnàstic de Tarragona",
    "Gimnástic": "Gimnàstic de Tarragona",
    "Sporting de Gijón": "Sporting de Gijón",
    "Celta": "Celta de Vigo",
}

TEAM_PATTERN = re.compile(r'SE\[\d+\]="(?P<index>\d+)\|(?P<name>[^"]*)"')
MATCH_PATTERN = re.compile(r"SP\[(?P<matchday>\d+)\]\.push\((?P<payload>\{[^}]*\})\)")


def strip_accents(text):
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(char for char in decomposed if unicodedata.category(char) != "Mn")


def download_page(season):
    """Descarga la página de la temporada si no está en la caché."""
    destination = CACHE_DIRECTORY / f"{season}.html"
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    CACHE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    request = Request(PAGE_URL.format(season=season), headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=90) as response:
        destination.write_bytes(response.read())
    time.sleep(PAUSE_BETWEEN_DOWNLOADS_SECONDS)
    return destination


def canonical_name_lookup():
    """Mapa 'nombre sin tildes en minúsculas' -> nombre canónico."""
    lookup = {}
    for canonical_name in set(load_canonical_names()):
        lookup[strip_accents(canonical_name).lower()] = canonical_name
    for bdfutbol_name, canonical_name in BDFUTBOL_TO_CANONICAL.items():
        lookup[strip_accents(bdfutbol_name).lower()] = canonical_name
    return lookup


def load_canonical_names():
    names = []
    with open(sources.ALIASES_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            names.append(row["canonical_name"])
    return names


def parse_page(path, lookup):
    """Devuelve (partidos, nombres_sin_alias). Cada partido: matchday, date, home, away, goles."""
    text = path.read_bytes().decode("utf-8", errors="replace")
    team_name_by_index = {}
    unmatched_names = set()
    for found in TEAM_PATTERN.finditer(text):
        raw_name = found["name"]
        canonical_name = lookup.get(strip_accents(raw_name).lower())
        if canonical_name is None:
            unmatched_names.add(raw_name)
            canonical_name = raw_name
        team_name_by_index[found["index"]] = canonical_name

    matches = []
    for found in MATCH_PATTERN.finditer(text):
        payload = json.loads(found["payload"])
        matches.append(
            {
                "matchday": int(found["matchday"]),
                "date": datetime.strptime(payload["d"], "%d/%m/%Y").date().isoformat(),
                "home_team": team_name_by_index[payload["a1"]],
                "away_team": team_name_by_index[payload["a2"]],
                "home_goals": int(payload["g1"]),
                "away_goals": int(payload["g2"]),
            }
        )
    return matches, unmatched_names


def load_matchday_overrides(season):
    """Jornada de BDFutbol por partido, leída de la caché local: {(local, visitante): jornada}.

    Devuelve None si la página de la temporada no está en la caché (no descarga nada).
    """
    page_path = CACHE_DIRECTORY / f"{season}.html"
    if not page_path.exists():
        return None
    reference_matches, unmatched_names = parse_page(page_path, canonical_name_lookup())
    if unmatched_names:
        return None
    return {
        (match["home_team"], match["away_team"]): match["matchday"] for match in reference_matches
    }


def load_repository_matches():
    matches_by_season = {}
    with open(MATCHES_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            matches_by_season.setdefault(row["season"], []).append(row)
    return matches_by_season


def check_season(season, repository_rows, lookup):
    page_path = download_page(season)
    reference_matches, unmatched_names = parse_page(page_path, lookup)
    print(f"{season}: BDFutbol trae {len(reference_matches)} partidos")
    if unmatched_names:
        print("   nombres sin alias:", sorted(unmatched_names))
        return None

    reference_by_key = {(m["home_team"], m["away_team"]): m for m in reference_matches}
    differences = []
    missing = 0
    for row in repository_rows:
        key = (row["home_team"], row["away_team"])
        reference = reference_by_key.get(key)
        if reference is None:
            missing += 1
            continue
        problems = []
        if int(row["matchday"]) != reference["matchday"]:
            problems.append(f"jornada {row['matchday']} frente a {reference['matchday']}")
        if row["date"] != reference["date"]:
            problems.append(f"fecha {row['date']} frente a {reference['date']}")
        if (int(row["home_goals"]), int(row["away_goals"])) != (
            reference["home_goals"], reference["away_goals"]
        ):
            problems.append("resultado distinto")
        if problems:
            differences.append((row, problems))

    matchday_differences = [d for d in differences if any(p.startswith("jornada") for p in d[1])]
    print(f"   sin pareja: {missing} | con alguna diferencia: {len(differences)} "
          f"| de jornada: {len(matchday_differences)}")
    for row, problems in differences[:12]:
        print(f"   {row['date']} {row['home_team']} - {row['away_team']}: {'; '.join(problems)}")
    return len(matchday_differences)


def main():
    requested = sys.argv[1:]
    repository_matches = load_repository_matches()
    if requested:
        seasons = requested
    else:
        seasons = [
            season for season, rows in repository_matches.items()
            if any(row["matchday_source"] in ("inferida", "bdfutbol") for row in rows)
        ]
    lookup = canonical_name_lookup()
    for season in sorted(seasons):
        try:
            check_season(season, repository_matches[season], lookup)
        except OSError as error:
            print(f"{season}: no se pudo descargar ({error}); se omite esta vez")


if __name__ == "__main__":
    main()
