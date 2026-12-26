"""Nombres de los equipos italianos y lectura de los calendarios de la Wikipedia en italiano."""

import re

# Fragmento que identifica a cada equipo en cualquiera de las fuentes. El orden importa:
# «Internazionale Milano» contiene «milan», y «Chievo Verona» contiene «verona».
TEAM_KEYWORDS = [
    ("internazionale", "Inter"), ("inter", "Inter"), ("chievo", "Chievo"), ("verona", "Hellas Verona"),
    ("atalanta", "Atalanta"), ("ascoli", "Ascoli"), ("bari", "Bari"), ("benevento", "Benevento"),
    ("bologna", "Bologna"), ("brescia", "Brescia"), ("cagliari", "Cagliari"), ("carpi", "Carpi"),
    ("catania", "Catania"), ("cesena", "Cesena"), ("como", "Como"), ("cremonese", "Cremonese"),
    ("crotone", "Crotone"), ("empoli", "Empoli"), ("fiorentina", "Fiorentina"), ("frosinone", "Frosinone"),
    ("genoa", "Genoa"), ("juventus", "Juventus"), ("lazio", "Lazio"), ("lecce", "Lecce"),
    ("livorno", "Livorno"), ("messina", "Messina"), ("milan", "Milan"), ("monza", "Monza"),
    ("napoli", "Napoli"), ("novara", "Novara"), ("palermo", "Palermo"), ("parma", "Parma"),
    ("pescara", "Pescara"), ("pisa", "Pisa"), ("reggina", "Reggina"), ("roma", "Roma"),
    ("salernitana", "Salernitana"), ("sampdoria", "Sampdoria"), ("sassuolo", "Sassuolo"),
    ("siena", "Siena"), ("spal", "SPAL"), ("spezia", "Spezia"), ("torino", "Torino"),
    ("treviso", "Treviso"), ("udinese", "Udinese"), ("venezia", "Venezia"),
]


def canonical(source_name):
    """'FC Internazionale Milano' -> 'Inter'; 'U.S. Città di Palermo' -> 'Palermo'."""
    lowered = source_name.lower()
    for keyword, team in TEAM_KEYWORDS:
        if keyword in lowered:
            return team
    raise ValueError(f"Equipo sin reconocer: {source_name!r}")


class AliasesByKeyword(dict):
    """Alias de openfootball para la temporada en curso: admite ascendidos que aún no figuran."""

    def __missing__(self, key):
        return canonical(key[1])


def plain_text(wikitext):
    """Quita referencias, enlaces, plantillas y negritas."""
    text = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", wikitext, flags=re.DOTALL)
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    return re.sub(r"\{\{[^{}]*\}\}|<[^>]+>|'''", "", text)


def matchday_blocks(wikitext):
    """[(número, texto)] de cada bloque «Nª giornata»."""
    pieces = re.split(r"(?i)(\d{1,2})ª giornata", plain_text(wikitext))
    return [(int(number), block) for number, block in zip(pieces[1::2], pieces[2::2])]


def parse_calendar(wikitext):
    """{(local, visitante): (jornada, goles local, goles visitante)} de una temporada terminada.

    Cada bloque trae la ida y la vuelta (jornada N + 19). El marcador de la vuelta se escribe con
    los equipos en el orden de la ida, así que se invierte.
    """
    row_pattern = re.compile(
        r"(\d+)\s*[-–]\s*(\d+)\s*\*?\s*\|\|\s*([^|\n\d]+?)\s*[-–]\s*([^|\n\d]+?)\s*\*?\s*\|\|\s*(\d+)\s*[-–]\s*(\d+)")
    calendar = {}
    for number, block in matchday_blocks(wikitext):
        for found in row_pattern.finditer(block):
            home_goals, away_goals, home, away, return_home_goals, return_away_goals = found.groups()
            home_team, away_team = canonical(home), canonical(away)
            calendar[(home_team, away_team)] = (number, int(home_goals), int(away_goals))
            calendar[(away_team, home_team)] = (number + 19, int(return_away_goals), int(return_home_goals))
    return calendar


def parse_current_results(wikitext):
    """{(local, visitante): (goles, goles)} de la temporada en curso: un partido por fila."""
    row_pattern = re.compile(
        r"\|\s*([^|\n\d]+?)\s*[-–]\s*([^|\n\d]+?)\s*\*?\s*\|\|\s*(\d+)\s*[-–]\s*(\d+)")
    results = {}
    for _, block in matchday_blocks(wikitext):
        for found in row_pattern.finditer(block):
            home, away, home_goals, away_goals = found.groups()
            if any(letter.isalpha() for letter in home) and any(letter.isalpha() for letter in away):
                results[(canonical(home), canonical(away))] = (int(home_goals), int(away_goals))
    return results
