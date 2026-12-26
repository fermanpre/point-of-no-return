"""Nombres de los equipos franceses y lectura de las jornadas de las páginas de RSSSF.

RSSSF (https://www.rsssf.org) permite copiar sus páginas citando a los autores.
"""

import html
import re

# Fragmento que identifica a cada equipo en cualquiera de las fuentes. El orden importa:
# «Gazélec Ajaccio» antes que «Ajaccio».
TEAM_KEYWORDS = [
    ("gazélec", "Gazélec Ajaccio"), ("ajaccio gfco", "Gazélec Ajaccio"), ("gfc ajaccio", "Gazélec Ajaccio"), ("ajaccio", "Ajaccio"),
    ("amiens", "Amiens"), ("angers", "Angers"), ("arles", "Arles-Avignon"), ("auxerre", "Auxerre"),
    ("bastia", "Bastia"), ("bordeaux", "Bordeaux"), ("boulogne", "Boulogne"), ("brest", "Brest"),
    ("caen", "Caen"), ("cannes", "Cannes"), ("clermont", "Clermont"), ("dijon", "Dijon"),
    ("evian", "Evian"), ("évian", "Evian"), ("gueugnon", "Gueugnon"), ("guingamp", "Guingamp"),
    ("grenoble", "Grenoble"), ("istres", "Istres"), ("le havre", "Le Havre"), ("le mans", "Le Mans"),
    ("laval", "Laval"), ("lens", "Lens"), ("lille", "Lille"), ("lorient", "Lorient"), ("lyon", "Lyon"),
    ("marseille", "Marseille"), ("martigues", "Martigues"), ("metz", "Metz"), ("monaco", "Monaco"),
    ("montpellier", "Montpellier"), ("nancy", "Nancy"), ("nantes", "Nantes"), ("nice", "Nice"),
    ("nimes", "Nîmes"), ("nîmes", "Nîmes"), ("paris", "Paris SG"), ("racing", "Racing Paris"),
    ("reims", "Reims"), ("rennais", "Rennes"), ("rennes", "Rennes"), ("sedan", "Sedan"),
    ("sochaux", "Sochaux"), ("etienne", "Saint-Étienne"), ("étienne", "Saint-Étienne"),
    ("strasbourg", "Strasbourg"), ("toulon", "Toulon"), ("toulouse", "Toulouse"), ("troyes", "Troyes"),
    ("valenciennes", "Valenciennes"),
]

ROUND_HEADER_PATTERN = re.compile(r"(?m)^\s*(?:Round|Journ[ée]e|Matchday)\s+(\d+)\b.*$")
FINAL_TABLE_PATTERN = re.compile(r"(?mi)^\s*(?:Final Table|Final Standings)")
# «Local   2-1 Visitante», con anotaciones opcionales detrás. Las líneas de goleadores van sangradas.
MATCH_LINE_PATTERN = re.compile(
    r"^(?P<home>[A-ZÀ-Ý][^\d\[\]]{1,22}?)\s+(?:\d{1,2}-\d{1,2}|ppd|abd|awd|n/p)\s+(?P<away>[A-ZÀ-Ý][^\d\[\]]{1,22}?)(?:\s{2,}.*|\s*\[.*|\s*)$")


def canonical(source_name):
    """'Olympique Lyonnais' -> 'Lyon'; 'Paris-SG' -> 'Paris SG'."""
    lowered = source_name.lower()
    for keyword, team in TEAM_KEYWORDS:
        if keyword in lowered:
            return team
    raise ValueError(f"Equipo sin reconocer: {source_name!r}")


def parse_rsssf_rounds(raw_bytes):
    """{(local, visitante): jornada} con las jornadas de la primera división de una página de RSSSF.

    Vale la primera jornada en la que aparece cada cruce: un aplazado figura en la suya.
    """
    text = html.unescape(re.sub(r"<[^>]+>", "", raw_bytes.decode("latin-1"))).replace("\r", "")
    first = ROUND_HEADER_PATTERN.search(text)
    if first is None:
        return {}
    text = text[first.start():]
    final_table = FINAL_TABLE_PATTERN.search(text)
    if final_table:
        text = text[:final_table.start()]
    rounds = {}
    matchday = None
    for line in text.split("\n"):
        header = ROUND_HEADER_PATTERN.match(line)
        if header:
            matchday = int(header[1])
            continue
        found = MATCH_LINE_PATTERN.match(line)
        if not found or matchday is None or matchday > 38:
            continue
        try:
            pair = (canonical(found["home"].strip()), canonical(found["away"].strip()))
        except ValueError:
            continue
        rounds.setdefault(pair, matchday)
    return rounds
