"""Adapta a cada liga las páginas generadas y les pone el selector de liga.

Las plantillas están escritas para la Primera División. Para la Premier League no se duplican:
al escribir cada página se cambian los textos propios de la liga, los colores, los nombres y los
estadios de los equipos. Si queda algún resto de la Primera División, la generación falla.

ClaudIA
"""

import json
import re

import leagues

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
    ("const SPANISH_SHIFT_HOURS = 0;", "const SPANISH_SHIFT_HOURS = 1;"),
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
                     "mainland", "enfrentamientos directos solo", "head-to-head only",
                     "head-to-head results"]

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


def javascript_object(values):
    return json.dumps(values, ensure_ascii=False)


def replace_constant(html, name, values):
    """Sustituye el literal de «const NOMBRE = {...};» si la página lo tiene."""
    replacement = "const " + name + " = " + javascript_object(values) + ";"
    return re.sub(r"const " + name + r" = \{.*?\};", lambda match: replacement, html, flags=re.DOTALL)


def adapt_to_premier(html):
    for spanish, english in PREMIER_TEXTS:
        html = html.replace(spanish, english)
    team_names = sorted(PREMIER_TEAM_COLORS)
    spoken_names = {team: PREMIER_SPOKEN_EXCEPTIONS.get(team, "el " + team) for team in team_names}
    html = replace_constant(html, "TEAM_COLORS", PREMIER_TEAM_COLORS)
    html = replace_constant(html, "SHORT_NAMES", PREMIER_SHORT_NAMES)
    html = replace_constant(html, "SPOKEN_NAMES", spoken_names)
    html = replace_constant(html, "AWAY_VENUES", PREMIER_AWAY_VENUES)
    # En Inglaterra no hay descensos administrativos ni promociones que distinguir.
    leftovers = [text for text in SPANISH_LEFTOVERS if text in html]
    if leftovers:
        raise ValueError(f"Quedan restos de la Primera División en una página de la Premier: {leftovers}")
    return html


def league_selector(file_name, directory):
    """Línea con las dos ligas; enlaza la misma página de la otra liga."""
    in_site = "docs" in directory.parts
    premier = leagues.ACTIVE.key == "premier"
    if in_site:
        other_href = ("../" if premier else "premier/") + file_name
    else:
        other_href = ("../laliga/" if premier else "../premier/") + file_name
    links = []
    for key, league in leagues.LEAGUES.items():
        if key == leagues.ACTIVE.key:
            links.append(f"<strong>{league.name}</strong>")
        else:
            links.append(f'<a href="{other_href}">{league.name}</a>')
    return '\n    <div class="paginas ligas">' + " · ".join(links) + "</div>"


def write_page(path, html):
    """Escribe una página de la liga activa, adaptada y con el selector de liga."""
    if leagues.ACTIVE.key == "premier":
        html = adapt_to_premier(html)
        # Las páginas informativas son comunes y están junto a las de la Primera División.
        information = "../" if "docs" in path.parent.parts else "../laliga/"
        for name in ("licencia", "privacidad", "acerca", "autor", "enlaces", "cerveza"):
            html = html.replace(f'href="{name}.html"', f'href="{information}{name}.html"')
    if html.count(SELECTOR_ANCHOR) != 1:
        raise ValueError(f"La cabecera de {path.name} no admite el selector de liga")
    html = html.replace(SELECTOR_ANCHOR, SELECTOR_ANCHOR + league_selector(path.name, path.parent))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
