"""Jornada oficial de 2005-06 y 2011-12 a partir de fuentes públicas (sin BDFutbol).

En estas dos temporadas la jornada inferida por el calendario falla (jornadas completas
jugadas fuera de orden), así que la jornada sale de:

- 2005-06: el calendario de la Liga 2005-06 de elmundo.es (8 páginas con «JORNADA N (fecha)»).
- 2011-12: el calendario oficial publicado por as.com (jornadas 1 a 19 y sus espejos 20 a 38),
  contrastado con las tablas «Jornada N» de la Wikipedia en español (CC BY-SA 4.0).

Solo se guarda en el repositorio el número de jornada de cada partido (un dato de calendario).
Las páginas descargadas quedan en una caché FUERA de la carpeta del proyecto.

Uso (comprobación de las fuentes entre sí, contra football-data y contra matches.csv):
    .venv\\Scripts\\python scripts\\fetch_matchdays_external.py
"""

import csv
import html
import json
import re
import sys
import time
import urllib.parse
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources

CACHE_DIRECTORY = sources.REPOSITORY_ROOT.parent / "_point_of_no_return_cache_externa"
MATCHES_PATH = sources.REPOSITORY_ROOT / "data" / "laliga" / "matches.csv"
USER_AGENT = "point-of-no-return/0.1 (personal research, matchday numbers only)"
PAUSE_BETWEEN_DOWNLOADS_SECONDS = 2.0
ROUNDS_PER_HALF = 19
MATCHES_PER_ROUND = 10
MAXIMUM_DAYS_FROM_ROUND_DATE = 4

ELMUNDO_BASE_URL = "https://www.elmundo.es/elmundodeporte/especiales/2005/08/liga/primeradivision/calendario/"
ELMUNDO_PAGES = ["index.html", "06-10.html", "11-15.html", "16-19.html",
                 "20-24.html", "25-29.html", "30-34.html", "35-38.html"]
AS_CALENDAR_URL = "https://as.com/futbol/2011/07/06/mas_futbol/1309903248_850215.html"
WIKIPEDIA_API_URL = "https://es.wikipedia.org/w/api.php"
WIKIPEDIA_PAGE_2011_12 = "Primera División de España 2011-12"

SEASONS_WITH_EXTERNAL_MATCHDAY = {
    "2005-06": "elmundo",
    "2011-12": "as",
}


def download_cached(url, cache_file_name):
    """Descarga la URL si no está en la caché y devuelve los bytes."""
    destination = CACHE_DIRECTORY / cache_file_name
    if destination.exists() and destination.stat().st_size > 0:
        return destination.read_bytes()
    CACHE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=90) as response:
        content = response.read()
    destination.write_bytes(content)
    time.sleep(PAUSE_BETWEEN_DOWNLOADS_SECONDS)
    return content


def decode_page(content):
    """UTF-8 si es válido; si no, la codificación de las páginas antiguas (windows-1252)."""
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("cp1252", errors="replace")


def canonical_name(aliases, source, source_name):
    key = (source, " ".join(source_name.split()))
    if key not in aliases:
        raise KeyError(f"Falta el alias {key} en team_aliases.csv")
    return aliases[key]


# ---------------------------------------------------------------- El Mundo (2005-06)

def parse_elmundo_page(page_text):
    """Partidos de una página de El Mundo: lista de (jornada, fecha, local, visitante).

    Cada fila es «hora, local, goles local, separador, goles visitante, visitante, enlaces…»; según
    la página, el nombre va solo en la celda o envuelto en un <div>, así que se limpian las etiquetas.
    """
    heading_pattern = re.compile(
        r'JORNADA\s*<span class="jornada">(\d+)</span>\s*\((\d{2})/(\d{2})/(\d{4})\)')
    row_pattern = re.compile(r'<tr class="celdaclasificacion">(.*?)</tr>', re.S)
    cell_pattern = re.compile(r"<td[^>]*>(.*?)</td>", re.S)

    def cell_text(cell_html):
        return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", cell_html)).split())

    headings = list(heading_pattern.finditer(page_text))
    matches = []
    for position, heading in enumerate(headings):
        end = headings[position + 1].start() if position + 1 < len(headings) else len(page_text)
        matchday = int(heading.group(1))
        round_date = date(int(heading.group(4)), int(heading.group(3)), int(heading.group(2)))
        for row in row_pattern.finditer(page_text[heading.end():end]):
            cells = [cell_text(cell) for cell in cell_pattern.findall(row.group(1))]
            if len(cells) < 6:
                raise ValueError(f"Fila de El Mundo con {len(cells)} celdas en la jornada {matchday}")
            matches.append((matchday, round_date, cells[1], cells[5]))
    return matches


def load_elmundo_2005_06(aliases):
    """{(local, visitante): jornada} y {(local, visitante): fecha de la jornada}."""
    matchday_by_match = {}
    round_date_by_match = {}
    for page_name in ELMUNDO_PAGES:
        content = download_cached(ELMUNDO_BASE_URL + page_name, f"elmundo_2005-06_{page_name}")
        for matchday, round_date, home_name, away_name in parse_elmundo_page(decode_page(content)):
            key = (canonical_name(aliases, "elmundo", home_name), canonical_name(aliases, "elmundo", away_name))
            if key in matchday_by_match:
                raise ValueError(f"2005-06: partido repetido en El Mundo: {key}")
            matchday_by_match[key] = matchday
            round_date_by_match[key] = round_date
    return matchday_by_match, round_date_by_match


# ---------------------------------------------------------------- AS (2011-12)

def parse_as_calendar(page_text):
    """Bloques «Jornada N (fecha) / Jornada M (fecha)» con sus 10 partidos de la primera vuelta."""
    visible = re.sub(r"<script.*?</script>|<style.*?</style>", "", page_text, flags=re.S)
    visible = re.sub(r"<(br|/p|/div|/li|/tr|/h\d)[^>]*>", "\n", visible)
    visible = html.unescape(re.sub(r"<[^>]+>", " ", visible))
    heading_pattern = re.compile(r"Jornada\s+(\d+)\s*\([^)]*\)\s*/\s*Jornada\s+(\d+)\s*\([^)]*\)")
    headings = list(heading_pattern.finditer(visible))
    blocks = []
    for position, heading in enumerate(headings):
        end = headings[position + 1].start() if position + 1 < len(headings) else len(visible)
        pairs = []
        for line in visible[heading.end():end].split("\n"):
            parts = [part.strip() for part in line.split(" - ")]
            if len(parts) == 2 and all(parts):
                pairs.append((parts[0], parts[1]))
        blocks.append((int(heading.group(1)), int(heading.group(2)), pairs[:MATCHES_PER_ROUND]))
    return blocks


def load_as_2011_12(aliases):
    """{(local, visitante): jornada}: la primera vuelta del calendario y su espejo en la segunda."""
    content = download_cached(AS_CALENDAR_URL, "as_2011-12_calendario.html")
    matchday_by_match = {}
    for first_half_matchday, second_half_matchday, pairs in parse_as_calendar(decode_page(content)):
        if second_half_matchday != first_half_matchday + ROUNDS_PER_HALF:
            raise ValueError(f"2011-12: jornadas no espejo: {first_half_matchday}/{second_half_matchday}")
        if len(pairs) != MATCHES_PER_ROUND:
            raise ValueError(f"2011-12: la jornada {first_half_matchday} trae {len(pairs)} partidos")
        for home_name, away_name in pairs:
            home = canonical_name(aliases, "as", home_name)
            away = canonical_name(aliases, "as", away_name)
            matchday_by_match[(home, away)] = first_half_matchday
            matchday_by_match[(away, home)] = second_half_matchday
    return matchday_by_match


# ---------------------------------------------------------------- Wikipedia en español (2011-12)

def load_wikipedia_es_2011_12(aliases):
    """{(local, visitante): jornada} a partir de las tablas «Jornada N» del wikitext."""
    query = urllib.parse.urlencode({
        "action": "parse", "page": WIKIPEDIA_PAGE_2011_12, "prop": "wikitext",
        "format": "json", "redirects": 1,
    })
    content = download_cached(f"{WIKIPEDIA_API_URL}?{query}", "wikipedia_es_2011-12.json")
    wikitext = json.loads(content)["parse"]["wikitext"]["*"]
    heading_pattern = re.compile(r'!colspan="\d+"[^|\n]*\|\s*Jornada\s+(\d+)')
    link_pattern = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")
    headings = list(heading_pattern.finditer(wikitext))
    matchday_by_match = {}
    for position, heading in enumerate(headings):
        end = headings[position + 1].start() if position + 1 < len(headings) else len(wikitext)
        table_text = wikitext[heading.end():end].split("\n|}", 1)[0]
        for row_text in table_text.split("\n|-")[1:]:
            lines = [line for line in row_text.strip().split("\n") if line.startswith("|")]
            if len(lines) < 3 or not re.search(r"\d+\s*-\s*\d+", lines[1]):
                continue
            home_link = link_pattern.search(lines[0])
            away_link = link_pattern.search(lines[2])
            if not home_link or not away_link:
                continue
            key = (canonical_name(aliases, "wikipedia_es", home_link.group(1)),
                   canonical_name(aliases, "wikipedia_es", away_link.group(1)))
            matchday_by_match[key] = int(heading.group(1))
    return matchday_by_match


# ---------------------------------------------------------------- interfaz para build_matches.py

def load_matchday_overrides(season, aliases):
    """{(local, visitante): jornada} de la fuente elegida para la temporada."""
    if SEASONS_WITH_EXTERNAL_MATCHDAY[season] == "elmundo":
        return load_elmundo_2005_06(aliases)[0]
    return load_as_2011_12(aliases)


def matchday_source_label(season):
    return SEASONS_WITH_EXTERNAL_MATCHDAY[season]


# ---------------------------------------------------------------- comprobación

def load_repository_matchdays(season):
    with open(MATCHES_PATH, encoding="utf-8", newline="") as handle:
        return {(row["home_team"], row["away_team"]): int(row["matchday"])
                for row in csv.DictReader(handle) if row["season"] == season}


def report_differences(label, expected, found):
    only_expected = sorted(set(expected) - set(found))
    only_found = sorted(set(found) - set(expected))
    different = sorted(key for key in set(expected) & set(found) if expected[key] != found[key])
    print(f"   {label}: {len(set(expected) & set(found)) - len(different)} coinciden, "
          f"{len(different)} difieren, {len(only_expected)} solo en el primero, {len(only_found)} solo en el segundo")
    for key in different[:8]:
        print("      difiere:", key, expected[key], "frente a", found[key])
    for key in only_expected[:4]:
        print("      solo en el primero:", key)
    for key in only_found[:4]:
        print("      solo en el segundo:", key)
    return not (only_expected or only_found or different)


def main():
    aliases = sources.load_aliases()
    everything_agrees = True

    print("2005-06")
    elmundo_matchday, elmundo_dates = load_elmundo_2005_06(aliases)
    football_data = sources.load_football_data_season("2005-06", aliases)
    print(f"   El Mundo: {len(elmundo_matchday)} partidos, jornadas {min(elmundo_matchday.values())}-{max(elmundo_matchday.values())}")
    everything_agrees &= report_differences("El Mundo frente a matches.csv", load_repository_matchdays("2005-06"), elmundo_matchday)
    far_from_round_date = [
        (match["home_team"], match["away_team"], match["date"], elmundo_dates[(match["home_team"], match["away_team"])])
        for match in football_data
        if abs((match["date"] - elmundo_dates[(match["home_team"], match["away_team"])]).days) > MAXIMUM_DAYS_FROM_ROUND_DATE
    ]
    print(f"   partidos a más de {MAXIMUM_DAYS_FROM_ROUND_DATE} días de la fecha de su jornada: {len(far_from_round_date)}")
    for item in far_from_round_date[:10]:
        print("      ", item)

    print("2011-12")
    as_matchday = load_as_2011_12(aliases)
    wikipedia_matchday = load_wikipedia_es_2011_12(aliases)
    print(f"   AS: {len(as_matchday)} partidos; Wikipedia: {len(wikipedia_matchday)} partidos")
    everything_agrees &= report_differences("AS frente a Wikipedia", as_matchday, wikipedia_matchday)
    everything_agrees &= report_differences("AS frente a matches.csv", load_repository_matchdays("2011-12"), as_matchday)

    print("TODO COINCIDE" if everything_agrees else "HAY DIFERENCIAS: revisar antes de seguir")


if __name__ == "__main__":
    main()
