"""Resultados de la temporada en curso según Wikipedia en español.

football-data.co.uk es la fuente principal, pero publica con días de retraso. La página de
la temporada en Wikipedia se suele completar el mismo día del partido, así que cubre ese
hueco. Se leen sus dos sitios: la tabla cruzada de resultados y las tablas por jornada, que
no siempre van a la par. Si se contradicen en un partido, ese partido no se toma.
De las tablas por jornada se leen también la fecha y la hora anunciadas de los partidos.
"""

import re
from datetime import date
from urllib.parse import quote

import laliga_sources as sources

FIRST_MONTH_OF_SEASON = 7
TABLE_START = "{{#invoke:football results"
RAW_URL = "https://es.wikipedia.org/w/index.php?title={title}&action=raw"

TEAM_PATTERN = re.compile(r"\|\s*nombre_(?P<code>\w+)\s*=\s*\[\[(?P<article>[^\]|]+)")
MATCH_PATTERN = re.compile(r"\|\s*partido_(?P<home>[A-Z0-9]+)_(?P<away>[A-Z0-9]+)\s*=(?P<cell>[^\n]*)")
SCORE_PATTERN = re.compile(r"(?<![\d/.=-])(\d{1,2})\s*[–-]\s*(\d{1,2})(?![\d/.-])")
# Lo que hay que quitar de una celda antes de buscar el marcador: referencias y direcciones.
NOISE_PATTERN = re.compile(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->|https?://\S+")
# Fila de una tabla por jornada: la celda del marcador, con enlace o sin él ('|[http://... 2 – 0]').
ROUND_SCORE_PATTERN = re.compile(r"^\|\s*(?:\[https?://\S+\s+)?(\d{1,2})\s*[–-]\s*(\d{1,2})\s*\]?\s*$")
ROUND_HEADER_PATTERN = re.compile(r'align="center"\s*\|\s*Jornada \d+')
ATTRIBUTES_PATTERN = re.compile(r"^\s*(?:(?:rowspan|colspan|bgcolor|align|style|class|width)\s*=[^|\[{]*)\|")
ROWSPAN_PATTERN = re.compile(r"rowspan\s*=\s*\"?(\d+)")
DATE_PATTERN = re.compile(r"(\d{1,2}) de (\w+)")
TIME_PATTERN = re.compile(r"\b(\d{1,2}):(\d{2})\b")
MONTH_NAMES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
               "septiembre", "octubre", "noviembre", "diciembre"]
# Posición de cada dato en las filas de una tabla por jornada.
HOME_COLUMN, AWAY_COLUMN, DATE_COLUMN, TIME_COLUMN = 0, 2, 4, 5
ARTICLE_PATTERN = re.compile(r"\[\[(?P<article>[^\]|]+)")


def page_url(season):
    """Dirección del texto fuente de la página de la temporada ('2026-27')."""
    title = f"Primera_División_de_España_{season}"
    return RAW_URL.format(title=quote(title))


def parse_round_tables(wikitext, aliases):
    """Resultados de las tablas por jornada: celda del local, del marcador y del visitante."""
    lines = wikitext.splitlines()
    results = {}
    for index in range(1, len(lines) - 1):
        score = ROUND_SCORE_PATTERN.match(lines[index])
        if not score:
            continue
        home = ARTICLE_PATTERN.search(lines[index - 1])
        away = ARTICLE_PATTERN.search(lines[index + 1])
        if not home or not away:
            continue
        home_team = aliases.get(("wikipedia_es", home["article"].strip()))
        away_team = aliases.get(("wikipedia_es", away["article"].strip()))
        if home_team and away_team:
            results[(home_team, away_team)] = (int(score.group(1)), int(score.group(2)))
    return results


def parse_results(wikitext, aliases):
    """Junta las dos fuentes. Devuelve ({(local, visitante): (goles, goles)}, partidos contradictorios)."""
    matrix = parse_cross_table(wikitext, aliases)
    rounds = parse_round_tables(wikitext, aliases)
    conflicts = sorted(pair for pair in matrix if pair in rounds and matrix[pair] != rounds[pair])
    results = dict(rounds)
    results.update(matrix)
    for pair in conflicts:
        del results[pair]
    return results, conflicts


def parse_cross_table(wikitext, aliases):
    """Devuelve {(local, visitante): (goles_local, goles_visitante)}."""
    start = wikitext.find(TABLE_START)
    if start < 0:
        raise ValueError("La página de Wikipedia no tiene la tabla de resultados cruzados")
    table = wikitext[start:]

    teams = {}
    for found in TEAM_PATTERN.finditer(table):
        article = found["article"].strip()
        teams.setdefault(found["code"], aliases[("wikipedia_es", article)])
    if len(teams) != sources.TEAMS_PER_SEASON:
        raise ValueError(f"La tabla de Wikipedia tiene {len(teams)} equipos")

    results = {}
    for found in MATCH_PATTERN.finditer(table):
        cell = NOISE_PATTERN.sub(" ", found["cell"])
        score = SCORE_PATTERN.search(cell)
        if not score:
            continue
        pair = (teams[found["home"]], teams[found["away"]])
        results[pair] = (int(score.group(1)), int(score.group(2)))
    return results


def round_table_rows(wikitext):
    """Filas de las tablas por jornada, con las celdas combinadas (rowspan) ya repetidas."""
    inside_table = False
    cells = []
    spans = {}  # columna -> [filas que le quedan, contenido]

    def fill_spanned_columns():
        while len(cells) in spans:
            column = len(cells)
            cells.append(spans[column][1])
            spans[column][0] -= 1
            if spans[column][0] == 0:
                del spans[column]

    for line in wikitext.splitlines():
        if ROUND_HEADER_PATTERN.search(line):
            inside_table, cells, spans = True, [], {}
            continue
        if not inside_table:
            continue
        if line.startswith("|-") or line.startswith("|}"):
            if cells:
                fill_spanned_columns()
                yield cells
            cells = []
            inside_table = not line.startswith("|}")
            continue
        if not line.startswith("|"):
            continue
        for part in line[1:].split("||"):
            fill_spanned_columns()
            content = part
            attributes = ATTRIBUTES_PATTERN.match(part)
            if attributes:
                content = part[attributes.end():]
                rowspan = ROWSPAN_PATTERN.search(attributes.group(0))
                if rowspan and int(rowspan.group(1)) > 1:
                    spans[len(cells)] = [int(rowspan.group(1)) - 1, content]
            cells.append(content)


def parse_schedule(wikitext, aliases, start_year):
    """Devuelve {(local, visitante): (fecha ISO, 'HH:MM')} de los partidos con fecha y hora anunciadas."""
    schedule = {}
    for cells in round_table_rows(wikitext):
        if len(cells) <= TIME_COLUMN:
            continue
        home = ARTICLE_PATTERN.search(cells[HOME_COLUMN])
        away = ARTICLE_PATTERN.search(cells[AWAY_COLUMN])
        day = DATE_PATTERN.search(cells[DATE_COLUMN])
        time = TIME_PATTERN.search(cells[TIME_COLUMN])
        if not (home and away and day and time) or day.group(2).lower() not in MONTH_NAMES:
            continue
        home_team = aliases.get(("wikipedia_es", home["article"].strip()))
        away_team = aliases.get(("wikipedia_es", away["article"].strip()))
        if not home_team or not away_team:
            continue
        month = MONTH_NAMES.index(day.group(2).lower()) + 1
        year = start_year if month >= FIRST_MONTH_OF_SEASON else start_year + 1
        match_date = date(year, month, int(day.group(1))).isoformat()
        schedule[(home_team, away_team)] = (match_date, f"{int(time.group(1)):02d}:{time.group(2)}")
    return schedule
