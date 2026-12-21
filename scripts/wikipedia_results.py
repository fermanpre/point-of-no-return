"""Resultados de la temporada en curso según Wikipedia en español.

football-data.co.uk es la fuente principal, pero publica con días de retraso. La página de
la temporada en Wikipedia se suele completar el mismo día del partido, así que cubre ese
hueco. Se leen sus dos sitios: la tabla cruzada de resultados y las tablas por jornada, que
no siempre van a la par. Si se contradicen en un partido, ese partido no se toma.
Las fechas no se leen de aquí: el que llama las pone a partir del calendario.
"""

import re
from urllib.parse import quote

import laliga_sources as sources

TABLE_START = "{{#invoke:football results"
RAW_URL = "https://es.wikipedia.org/w/index.php?title={title}&action=raw"

TEAM_PATTERN = re.compile(r"\|\s*nombre_(?P<code>\w+)\s*=\s*\[\[(?P<article>[^\]|]+)")
MATCH_PATTERN = re.compile(r"\|\s*partido_(?P<home>[A-Z0-9]+)_(?P<away>[A-Z0-9]+)\s*=(?P<cell>[^\n]*)")
SCORE_PATTERN = re.compile(r"(?<![\d/.=-])(\d{1,2})\s*[–-]\s*(\d{1,2})(?![\d/.-])")
# Lo que hay que quitar de una celda antes de buscar el marcador: referencias y direcciones.
NOISE_PATTERN = re.compile(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->|https?://\S+")
# Fila de una tabla por jornada: la celda del marcador, con enlace o sin él ('|[http://... 2 – 0]').
ROUND_SCORE_PATTERN = re.compile(r"^\|\s*(?:\[https?://\S+\s+)?(\d{1,2})\s*[–-]\s*(\d{1,2})\s*\]?\s*$")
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
