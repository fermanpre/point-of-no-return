"""Adapta a cada liga las páginas generadas y les pone el selector de liga.

Las plantillas están escritas para la Primera División. Para las demás ligas no se duplican:
al escribir cada página se cambian los textos propios de la liga, los colores, los nombres y los
estadios de los equipos. Si queda algún resto de la Primera División, la generación falla.

ClaudIA
"""

import json
import re
from dataclasses import dataclass

import leagues
import translations
import two_points_pages

# Textos que cambian en la Premier, en este orden (los más largos, primero).
PREMIER_TEXTS = [
    # Desde 1988 hay temporadas de la First Division: se habla de «máxima categoría».
    ("No se han enfrentado en Primera División desde 1997-98.", "No se han enfrentado en la máxima categoría en las temporadas analizadas."),
    ('"Desde 1997-98, " + total + " partidos de Primera División: "', '"En las temporadas analizadas, " + total + " partidos en la máxima categoría: "'),
    ("They have not met in the Primera División since 1997-98.", "They have not met in the top flight in the seasons covered."),
    ('"Since 1997-98, " + total + " Primera División matches: "', '"In the seasons covered, " + total + " top-flight matches: "'),
    ("Spain's Primera División", "Premier League"),
    ("in the Primera División", "in the Premier League"),
    ("en Primera División", "en la Premier League"),
    ("de Primera División", "de la Premier League"),
    ("Primera División", "Premier League"),
    ("salen de football-data.co.uk y de Wikipedia", "salen de openfootball y de football-data.co.uk"),
    ("come from football-data.co.uk and Wikipedia", "come from openfootball and football-data.co.uk"),
    ("de 1997-98 a hoy", "de 1988-89 a 1990-91 y de 1995-96 a hoy"),
    ("from 1997-98 to date", "from 1988-89 to 1990-91 and from 1995-96 to date"),
    ("de 1997-98 a 2025-26", "de 1988-89 a 1990-91 y de 1995-96 a 2025-26"),
    ("from 1997-98 to 2025-26", "from 1988-89 to 1990-91 and from 1995-96 to 2025-26"),
    ("esde 1997-98", "esde 1988-89"),
    ("ince 1997-98", "ince 1988-89"),
    ("29 temporadas", "34 temporadas"),
    ("29 seasons", "34 seasons"),
    ('["1997-98", "1998-99"]', "[]"),
    # La nota ‡ explica en España la 2014-15 y en Inglaterra la 1990-91 (solo dos descensos).
    ('const ADMIN_SEASON = "2014-15";', 'const ADMIN_SEASON = "1990-91";'),
    ("/Eibar|Elche/", "/Luton/"),
    ('season === "2014-15" && data.teams && /Eibar/', 'season === "1990-91" && data.teams && /Luton/'),
    ("‡ 2014-15: la referencia del 18.º es el Eibar, que acabó en puesto de descenso en el campo, aunque quien bajó fue el Elche, por decisión administrativa.",
     "‡ 1990-91: el Luton Town, 18.º, cuenta aquí como descendido, aunque en realidad se salvó: solo bajaron dos porque la liga pasaba a 22 equipos."),
    ("‡ 2014-15: the 18th-placed reference is Eibar, which finished in the relegation places on the pitch, although Elche was the team sent down by administrative decision.",
     "‡ 1990-91: Luton Town, 18th, counts here as relegated, although it actually survived: only two went down because the league was expanding to 22."),
    ("(Spanish mainland time)", "(UK time)"),
    ("con la clasificación final en el campo", "con la clasificación final oficial"),
    ("with the final table on the pitch", "with the official final table"),
    ("se aplican los enfrentamientos directos solo si ya han jugado ida y vuelta; si no, decide la diferencia de goles",
     "decide la diferencia de goles y, después, los goles a favor"),
    ("head-to-head results count only if all of them have already played home and away; otherwise goal difference decides",
     "goal difference decides and then goals scored"),
    ("enfrentamientos directos solo si todos los empatados han jugado ida y vuelta; si no, diferencia de goles",
     "diferencia de goles y, después, goles a favor"),
    ("head-to-head only if all tied teams have played home and away; otherwise goal difference",
     "goal difference, then goals scored"),
]

# Restos que no pueden quedar en una página de la Premier.
SPANISH_LEFTOVERS = ["Primera División", "de 1997-98", "from 1997-98", "29 temporadas", "29 seasons",
                     "mainland"]
# En Italia los desempates son como en España; en Inglaterra no puede quedar ni rastro.
HEAD_TO_HEAD_LEFTOVERS = ["enfrentamientos directos solo", "head-to-head only", "head-to-head results"]

# Colores de los 49 equipos, con contraste suficiente en fondo claro y oscuro.
PREMIER_TEAM_COLORS = {
    "Arsenal": "#e2232a", "Aston Villa": "#95325a", "Barnsley": "#d63a3a", "Birmingham City": "#3b6fd4",
    "Blackburn Rovers": "#2f86c9", "Blackpool": "#e8741a", "Bolton Wanderers": "#4a68b8", "Bournemouth": "#c8323a",
    "Bradford City": "#a85a3c", "Brentford": "#d8434b", "Brighton": "#2176d2", "Burnley": "#8c3a5c",
    "Cardiff City": "#2a6fbf", "Charlton Athletic": "#d43d3d", "Chelsea": "#2a62c9", "Coventry City": "#3f9bd6",
    "Crystal Palace": "#3a63b8", "Derby County": "#71717a", "Everton": "#2b5cc4", "Fulham": "#6e6e76",
    "Huddersfield Town": "#2e8fd0", "Hull City": "#d98a00", "Ipswich Town": "#3468c8", "Leeds United": "#b59410",
    "Leicester City": "#2f6fd0", "Liverpool": "#cf2e3e", "Luton Town": "#e26a1e", "Manchester City": "#4a9fd8",
    "Manchester United": "#d42a1f", "Middlesbrough": "#d5404a", "Newcastle United": "#77777f",
    "Norwich City": "#2b9a54", "Nottingham Forest": "#d33232", "Portsmouth": "#3a5fc0",
    "Queens Park Rangers": "#3b7cc4", "Reading": "#3f6fd0", "Sheffield United": "#d63b40",
    "Sheffield Wednesday": "#3872c6", "Southampton": "#cf3540", "Stoke City": "#cf4a55", "Sunderland": "#dc3b32",
    "Swansea City": "#6d7480", "Tottenham Hotspur": "#4c5fa8", "Watford": "#b59210",
    "West Bromwich Albion": "#4a6bb0", "West Ham United": "#9c3a55", "Wigan Athletic": "#2f74c8",
    "Wimbledon": "#4763c4", "Wolverhampton Wanderers": "#cf8a0c", "Millwall": "#2f5fbf",
}

PREMIER_SHORT_NAMES = {
    "Birmingham City": "Birmingham", "Blackburn Rovers": "Blackburn", "Bolton Wanderers": "Bolton",
    "Charlton Athletic": "Charlton", "Coventry City": "Coventry", "Crystal Palace": "C. Palace",
    "Huddersfield Town": "Huddersfield", "Ipswich Town": "Ipswich", "Leeds United": "Leeds",
    "Leicester City": "Leicester", "Manchester City": "Man City", "Manchester United": "Man Utd",
    "Middlesbrough": "Boro", "Newcastle United": "Newcastle", "Nottingham Forest": "Forest",
    "Queens Park Rangers": "QPR", "Sheffield United": "Sheff Utd", "Sheffield Wednesday": "Sheff Wed",
    "Tottenham Hotspur": "Spurs", "West Bromwich Albion": "West Brom", "West Ham United": "West Ham",
    "Wolverhampton Wanderers": "Wolves",
}

# Cómo se nombra cada equipo dentro de una frase en español; los demás van con «el».
PREMIER_SPOKEN_EXCEPTIONS = {
    "Brighton": "el Brighton", "Manchester City": "el City", "Manchester United": "el United",
    "Nottingham Forest": "el Forest", "Tottenham Hotspur": "el Tottenham", "Leeds United": "el Leeds",
    "Newcastle United": "el Newcastle", "Coventry City": "el Coventry", "Hull City": "el Hull",
    "Ipswich Town": "el Ipswich", "West Ham United": "el West Ham",
}

# Estadios de la 2026-27 sin nombres publicitarios (tabla de estadios de Wikipedia).
# Hay que revisarlo cada temporada; si falta un equipo, se escribe «(fuera)».
PREMIER_AWAY_VENUES = {
    "Arsenal": "en Ashburton Grove", "Aston Villa": "en Villa Park", "Bournemouth": "en Dean Court",
    "Brentford": "en Lionel Road", "Brighton": "en Falmer", "Chelsea": "en Stamford Bridge",
    "Coventry City": "en Coventry", "Crystal Palace": "en Selhurst Park", "Everton": "en Bramley-Moore Dock",
    "Fulham": "en Craven Cottage", "Hull City": "en Anlaby Road", "Ipswich Town": "en Portman Road",
    "Leeds United": "en Elland Road", "Liverpool": "en Anfield", "Manchester City": "en el City of Manchester",
    "Manchester United": "en Old Trafford", "Newcastle United": "en St James' Park",
    "Nottingham Forest": "en el City Ground", "Sunderland": "en el Stadium of Light",
    "Tottenham Hotspur": "en el estadio del Tottenham",
}

SELECTOR_ANCHOR = '<div class="migas" data-i18n="breadcrumb"></div>'


# --- Serie A ---------------------------------------------------------------------------------

SERIE_A_TEXTS = [
    ("Spain's Primera División", "Italy's Serie A"),
    ("in the Primera División", "in Serie A"),
    ("en Primera División", "en la Serie A"),
    ("de Primera División", "de la Serie A"),
    ("Primera División", "Serie A"),
    ("salen de football-data.co.uk y de Wikipedia", "salen de openfootball, footballcsv y Wikipedia"),
    ("come from football-data.co.uk and Wikipedia", "come from openfootball, footballcsv and Wikipedia"),
    ("de 1997-98 a hoy", "de 2004-05 a hoy"),
    ("from 1997-98 to date", "from 2004-05 to date"),
    ("de 1997-98 a 2025-26", "de 2004-05 a 2025-26"),
    ("from 1997-98 to 2025-26", "from 2004-05 to 2025-26"),
    ("esde 1997-98", "esde 2004-05"),
    ("ince 1997-98", "ince 2004-05"),
    ("29 temporadas", "22 temporadas"),
    ("29 seasons", "22 seasons"),
    ('["1997-98", "1998-99"]', "[]"),
    # La nota ‡: en 2005-06 el Calciopoli cambió después quién bajaba.
    ('const ADMIN_SEASON = "2014-15";', 'const ADMIN_SEASON = "2005-06";'),
    ("/Eibar|Elche/", "/Messina/"),
    ('season === "2014-15" && data.teams && /Eibar/', 'season === "2005-06" && data.teams && /Messina/'),
    ("‡ 2014-15: la referencia del 18.º es el Eibar, que acabó en puesto de descenso en el campo, aunque quien bajó fue el Elche, por decisión administrativa.",
     "‡ 2005-06: el Messina, 18.º en el campo, cuenta aquí como descendido, aunque se salvó porque la Juventus fue enviada al último puesto por el Calciopoli."),
    ("‡ 2014-15: the 18th-placed reference is Eibar, which finished in the relegation places on the pitch, although Elche was the team sent down by administrative decision.",
     "‡ 2005-06: Messina, 18th on the pitch, counts here as relegated, although it survived because Juventus was moved to last place over Calciopoli."),
    ("(Spanish mainland time)", "(Italian time)"),
]

SERIE_A_TEAM_COLORS = {
    "Ascoli": "#71717a", "Atalanta": "#2a62c9", "Bari": "#cf3540", "Benevento": "#c9a20f",
    "Bologna": "#a3293f", "Brescia": "#2f6fd0", "Cagliari": "#b02a3a", "Carpi": "#c8323a",
    "Catania": "#2f86c9", "Cesena": "#6e6e76", "Chievo": "#c9a20f", "Como": "#2a66c3",
    "Cremonese": "#c4454f", "Crotone": "#3a63b8", "Empoli": "#2a6fbf", "Fiorentina": "#7b4fc0",
    "Frosinone": "#c9a20f", "Genoa": "#b4323c", "Hellas Verona": "#b59410", "Inter": "#2a62c9",
    "Juventus": "#77777f", "Lazio": "#4a9fd8", "Lecce": "#cf8a0c", "Livorno": "#9c3a55",
    "Messina": "#b59210", "Milan": "#d42a1f", "Monza": "#d5404a", "Napoli": "#2e8fd0",
    "Novara": "#3f7fd0", "Palermo": "#d45d86", "Parma": "#d98a00", "Pescara": "#3f9bd6",
    "Pisa": "#3468c8", "Reggina": "#8c3a5c", "Roma": "#c0392b", "SPAL": "#4a8fd0",
    "Salernitana": "#99394a", "Sampdoria": "#2b5cc4", "Sassuolo": "#2b9a54", "Siena": "#7a7a82",
    "Spezia": "#8a8f99", "Torino": "#96303f", "Treviso": "#3b7cc4", "Udinese": "#6d7480",
    "Venezia": "#c8741a",
}

SERIE_A_SHORT_NAMES = {"Hellas Verona": "Verona", "Salernitana": "Salernit."}

# Cómo se nombra cada equipo dentro de una frase en español; los demás van con «el».
SERIE_A_FEMININE = {"Atalanta", "Cremonese", "Fiorentina", "Juventus", "Lazio", "Reggina", "Roma",
                    "SPAL", "Salernitana", "Sampdoria"}

# Estadios de la 2026-27 sin nombres publicitarios. Hay que revisarlo cada temporada.
SERIE_A_AWAY_VENUES = {
    "Atalanta": "en el Stadio di Bergamo", "Bologna": "en el Renato Dall'Ara", "Cagliari": "en Cagliari",
    "Como": "en el Giuseppe Sinigaglia", "Fiorentina": "en el Artemio Franchi", "Frosinone": "en el Benito Stirpe",
    "Genoa": "en el Luigi Ferraris", "Inter": "en San Siro", "Juventus": "en Turín", "Lazio": "en el Olímpico de Roma",
    "Lecce": "en Via del Mare", "Milan": "en San Siro", "Monza": "en el Brianteo",
    "Napoli": "en el Diego Armando Maradona", "Parma": "en el Ennio Tardini", "Roma": "en el Olímpico de Roma",
    "Sassuolo": "en Reggio Emilia", "Torino": "en el Olímpico Grande Torino", "Udinese": "en el Friuli",
    "Venezia": "en el Pier Luigi Penzo",
}


# --- Ligue 1 ---------------------------------------------------------------------------------

# Los desempates franceses son como los ingleses: diferencia de goles y goles a favor.
TIE_BREAK_TEXTS = [(spanish, other) for spanish, other in PREMIER_TEXTS
                   if "head-to-head" in spanish or "enfrentamientos directos" in spanish]

LIGUE_1_INFERRED = '["1988-89", "1994-95", "1996-97", "2011-12"]'

LIGUE_1_TEXTS = [
    ("No se han enfrentado en Primera División desde 1997-98.", "No se han enfrentado en la Ligue 1 en las temporadas analizadas."),
    ("Spain's Primera División", "France's Ligue 1"),
    ("in the Primera División", "in Ligue 1"),
    ("en Primera División", "en la Ligue 1"),
    ("de Primera División", "de la Ligue 1"),
    ("Primera División", "Ligue 1"),
    ("de 1997-98 a hoy", "de 1988-89 a 2022-23"),
    ("from 1997-98 to date", "from 1988-89 to 2022-23"),
    ("de 1997-98 a 2025-26", "entre 1988-89 y 2022-23, con 20 equipos y 3 puntos, sin 1995-96 ni 2019-20"),
    ("from 1997-98 to 2025-26", "between 1988-89 and 2022-23, with 20 teams and 3 points, without 1995-96 and 2019-20"),
    ("esde 1997-98", "esde 1988-89"),
    ("ince 1997-98", "ince 1988-89"),
    ("29 temporadas", "23 temporadas"),
    ("29 seasons", "23 seasons"),
    # La nota † marca las temporadas en las que no bajaron exactamente los tres últimos.
    ('["1997-98", "1998-99"]', '["1994-95", "1996-97", "2017-18", "2018-19", "2020-21", "2022-23"]'),
    # La marca ‡ señala en la Ligue 1 las temporadas con la jornada inferida.
    ('const ADMIN_SEASON = "2014-15";',
     f'const ADMIN_SEASON = "inferida";\nconst INFERRED_SEASONS = {LIGUE_1_INFERRED};'),
    ('name.slice(-7) === ADMIN_SEASON && /Eibar|Elche/.test(name)', 'INFERRED_SEASONS.includes(name.slice(-7))'),
    ('season === ADMIN_SEASON && /Eibar|Elche/.test(text)', 'INFERRED_SEASONS.includes(season)'),
    ('season === "2014-15" && data.teams && /Eibar/.test(data.teams.join())', f'{LIGUE_1_INFERRED}.includes(season)'),
] + TIE_BREAK_TEXTS

LIGUE_1_NOTE_ES = ('"† En 1994-95 el 18.º se libró del descenso y en 2017-18, 2018-19 y 2020-21 ganó una promoción; '
                   'en 1996-97 y 2022-23 bajaron cuatro. Aquí descienden siempre los tres últimos."')
LIGUE_1_NOTE_EN = ('"† In 1994-95 the 18th was reprieved and in 2017-18, 2018-19 and 2020-21 it won a play-off; '
                   'four went down in 1996-97 and 2022-23. Here the bottom three are always the relegated teams."')
LIGUE_1_INFERRED_NOTE_ES = ('"‡ En 1988-89, 1994-95, 1996-97 y 2011-12 ninguna fuente que se pueda compartir da la jornada: '
                            'está inferida por las fechas y algún partido aplazado puede caer en otra."')
LIGUE_1_INFERRED_NOTE_EN = ('"‡ No shareable source gives the matchdays of 1988-89, 1994-95, 1996-97 and 2011-12: they are '
                            'inferred from the dates, and a postponed match may be in the wrong one."')

LIGUE_1_TEAM_COLORS = {
    "Cannes": "#c8313c", "Laval": "#e06a1f", "Martigues": "#b88a12", "Racing Paris": "#4f9fd6", "Toulon": "#2f5fb5",
    "Ajaccio": "#cf3540", "Amiens": "#6e6e76", "Angers": "#8a8f99", "Arles-Avignon": "#3f7fd0",
    "Auxerre": "#2a66c3", "Bastia": "#2f6fd0", "Bordeaux": "#3a4f9a", "Boulogne": "#c8323a",
    "Brest": "#d5404a", "Caen": "#2a62c9", "Clermont": "#a3293f", "Dijon": "#b02a3a",
    "Evian": "#d45d86", "Gazélec Ajaccio": "#b4323c", "Grenoble": "#3468c8", "Guingamp": "#c4454f",
    "Istres": "#7b4fc0", "Le Havre": "#4a9fd8", "Le Mans": "#d98a00", "Lens": "#c9a20f",
    "Lille": "#d42a1f", "Lorient": "#cf8a0c", "Lyon": "#2b5cc4", "Marseille": "#2e8fd0",
    "Metz": "#9c3a55", "Monaco": "#d63a3a", "Montpellier": "#3b7cc4", "Nancy": "#b94a48",
    "Nantes": "#b59410", "Nice": "#99394a", "Nîmes": "#c0392b", "Paris SG": "#3b4a8c",
    "Reims": "#dc3b32", "Rennes": "#c9242f", "Saint-Étienne": "#2b9a54", "Sedan": "#4f8a3c",
    "Sochaux": "#b59210", "Strasbourg": "#2f86c9", "Toulouse": "#7a4fb0", "Troyes": "#3f9bd6",
    "Valenciennes": "#a85a3c",
}

SEASON_PAGES = ("seguimiento.html", "proximo.html", "predictor.html")


def javascript_object(values):
    return json.dumps(values, ensure_ascii=False)


def replace_constant(html, name, values):
    """Sustituye el literal de «const NOMBRE = {...};» si la página lo tiene."""
    replacement = "const " + name + " = " + javascript_object(values) + ";"
    return re.sub(r"const " + name + r" = \{.*?\};", lambda match: replacement, html, flags=re.DOTALL)


@dataclass(frozen=True)
class Profile:
    """Lo que cambia en las páginas de una liga respecto a las de la Primera División."""

    texts: list
    team_colors: dict
    short_names: dict
    spoken_names: dict
    away_venues: dict
    hours_to_spain: int
    # Si la liga tiene sus propias notas al pie, sustituyen a las de la promoción española.
    note_es: str = ""
    note_en: str = ""
    # Nota ‡ de las ligas con temporadas de jornada inferida.
    inferred_note_es: str = ""
    inferred_note_en: str = ""


def spoken_names(teams, exceptions, feminine=frozenset()):
    return {team: exceptions.get(team, ("la " if team in feminine else "el ") + team) for team in sorted(teams)}


PROFILES = {
    "premier": Profile(PREMIER_TEXTS, PREMIER_TEAM_COLORS, PREMIER_SHORT_NAMES,
                       spoken_names(PREMIER_TEAM_COLORS, PREMIER_SPOKEN_EXCEPTIONS), PREMIER_AWAY_VENUES, 1),
    "serie-a": Profile(SERIE_A_TEXTS, SERIE_A_TEAM_COLORS, SERIE_A_SHORT_NAMES,
                       spoken_names(SERIE_A_TEAM_COLORS, {"Hellas Verona": "el Verona"}, SERIE_A_FEMININE),
                       SERIE_A_AWAY_VENUES, 0),
    "ligue-1": Profile(LIGUE_1_TEXTS, LIGUE_1_TEAM_COLORS, {"Gazélec Ajaccio": "Gazélec"},
                       spoken_names(LIGUE_1_TEAM_COLORS, {}), {}, 0, LIGUE_1_NOTE_ES, LIGUE_1_NOTE_EN,
                       LIGUE_1_INFERRED_NOTE_ES, LIGUE_1_INFERRED_NOTE_EN),
}


def without_season_pages(html):
    """Quita del menú y de los textos lo que solo existe cuando hay temporada en curso."""
    html = re.sub(r' · <a href="(?:seguimiento|proximo|predictor)\.html"[^>]*></a>', "", html)
    html = re.sub(r'Para un equipo de esta temporada, mira su <a href="seguimiento\.html">seguimiento</a>; el ', "El ", html)
    html = re.sub(r'For a team of this season, see its <a href="seguimiento\.html">tracker</a>; the ', "The ", html)
    return html


def adapt(html, profile):
    for spanish, other in profile.texts:
        html = html.replace(spanish, other)
    if profile.inferred_note_es:
        html = re.sub(r'"‡ 2014-15: la referencia[^"]*"', lambda match: profile.inferred_note_es, html)
        html = re.sub(r'"‡ 2014-15: the 18th[^"]*"', lambda match: profile.inferred_note_en, html)
    html = replace_constant(html, "TEAM_COLORS", profile.team_colors)
    html = replace_constant(html, "SHORT_NAMES", profile.short_names)
    html = replace_constant(html, "SPOKEN_NAMES", profile.spoken_names)
    html = replace_constant(html, "AWAY_VENUES", profile.away_venues)
    if profile.note_es:
        html = re.sub(r'"† (?:En )?1997-98 y 1998-99[^"]*"', lambda match: profile.note_es, html)
        html = re.sub(r'"† (?:In )?1997-98 and 1998-99[^"]*"', lambda match: profile.note_en, html)
    if not leagues.ACTIVE.has_current_season:
        html = without_season_pages(html)
    html = html.replace("const SPANISH_SHIFT_HOURS = 0;", f"const SPANISH_SHIFT_HOURS = {profile.hours_to_spain};")
    forbidden = SPANISH_LEFTOVERS + ([] if leagues.ACTIVE.uses_head_to_head else HEAD_TO_HEAD_LEFTOVERS)
    leftovers = [text for text in forbidden if text in html]
    if leftovers:
        raise ValueError(f"Quedan restos de la Primera División en una página de {leagues.ACTIVE.name}: {leftovers}")
    return html


def league_selector(file_name, directory, current=None):
    """Línea con las ligas; enlaza la misma página de cada una."""
    in_site = "docs" in directory.parts
    current = current or leagues.ACTIVE.key
    links = []
    for key, league in leagues.LEAGUES.items():
        if key == current:
            links.append(f"<strong>{league.name}</strong>")
            continue
        # Las páginas de temporada en curso no existen en todas las ligas: se enlaza la principal.
        target = file_name
        if not league.has_current_season and file_name in SEASON_PAGES:
            target = "index.html" if in_site else "line_of_no_return.html"
        if not in_site:
            href = f"../{key}/{target}"
        elif current == "laliga":
            href = f"{key}/{target}"
        elif key == "laliga":
            href = f"../{target}"
        else:
            href = f"../{key}/{target}"
        links.append(f'<a href="{href}">{league.name}</a>')
    # Las cuatro juntas: sin páginas de temporada en curso.
    target = file_name
    if file_name in SEASON_PAGES:
        target = "index.html" if in_site else "line_of_no_return.html"
    if current == leagues.COMBINED_KEY:
        links.append(f"<strong>{leagues.COMBINED_NAME}</strong>")
    else:
        prefix = "" if in_site and current == "laliga" else "../"
        links.append(f'<a href="{prefix}{leagues.COMBINED_KEY}/{target}">{leagues.COMBINED_NAME}</a>')
    return '\n    <div class="paginas ligas">' + " · ".join(links) + "</div>"


def write_page(path, html):
    """Escribe una página de la liga activa, adaptada y con el selector de liga."""
    if leagues.ACTIVE.key != "laliga":
        html = adapt(html, PROFILES[leagues.ACTIVE.key])
        # Las páginas informativas son comunes y están junto a las de la Primera División.
        information = "../" if "docs" in path.parent.parts else "../laliga/"
        for name in ("licencia", "privacidad", "acerca", "autor", "enlaces", "cerveza"):
            html = html.replace(f'href="{name}.html"', f'href="{information}{name}.html"')
    if html.count(SELECTOR_ANCHOR) != 1:
        raise ValueError(f"La cabecera de {path.name} no admite el selector de liga")
    selector = league_selector(path.name, path.parent)
    html = html.replace(SELECTOR_ANCHOR, SELECTOR_ANCHOR + selector)
    html = translations.localise(html, leagues.ACTIVE.key, path.name)
    html = two_points_pages.extend_texts(html, leagues.ACTIVE.key)
    html = two_points_pages.add_toggle(html, path, leagues.ACTIVE.key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
