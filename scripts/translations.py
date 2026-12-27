"""Añade francés e italiano a una página ya generada en español e inglés.

Las plantillas siguen en dos idiomas. Aquí se insertan los botones FR e IT, los textos de
i18n/fr.js e i18n/it.js (interfaz) y de i18n/html_texts.py (HTML), y los datos de cada liga que
esos textos necesitan (SITE). Se llama con la página terminada, después de adaptarla a su liga.
"""

import base64
import json
import re
from pathlib import Path

import leagues
from i18n.html_texts import TEXTS

I18N_DIRECTORY = Path(__file__).resolve().parent / "i18n"
LANGUAGES = ("fr", "it")

# Bloques de i18n/*.js que usa cada página; los posteriores mandan sobre los anteriores.
BLOCKS_BY_FILE = {
    "index.html": ["header", "main"],
    "line_of_no_return.html": ["header", "main"],
    "no_return.html": ["header", "pages"],
    "max_return.html": ["header", "pages"],
    "seguimiento.html": ["header", "team", "tracker"],
    "proximo.html": ["header", "team", "next"],
    "predictor.html": ["header", "team", "predictor"],
    "historial.html": ["header", "history"],
}

# Primera y última temporada, número de temporadas y nombre de cada liga (o de las cuatro juntas).
LEAGUES = {
    "laliga": {"name": "Primera División", "first": "1997-98", "last": "2025-26", "seasons": 29},
    "premier": {"name": "Premier League", "first": "1988-89", "last": "2025-26", "seasons": 34},
    "serie-a": {"name": "Serie A", "first": "2004-05", "last": "2025-26", "seasons": 22},
    "ligue-1": {"name": "Ligue 1", "first": "1988-89", "last": "2022-23", "seasons": 23},
    "europa": {"name": None, "first": "1988-89", "last": "2025-26", "seasons": 108},
}

# Huecos en la serie de cada liga, para la frase de alcance.
GAPS = {
    "premier": {"fr": ", sans 1991-92 à 1994-95", "it": ", senza le stagioni dal 1991-92 al 1994-95"},
    "ligue-1": {"fr": ", à 20 équipes et 3 points, sans 1995-96 ni 2019-20",
                "it": ", con 20 squadre e 3 punti, senza il 1995-96 e il 2019-20"},
}

# Nota † (la realidad no fue «bajan los tres últimos») y nota ‡ de cada liga.
NOTES = {
    "laliga": {
        "fr": "† En 1997-98 et 1998-99, le 17e disputait aussi un barrage et pouvait descendre (et le 18e se maintenir) ; il n'en est pas tenu compte : reléguées = les trois dernières.",
        "it": "† Nel 1997-98 e 1998-99 anche la 17ª giocava uno spareggio e poteva retrocedere (e la 18ª salvarsi); non se ne tiene conto: retrocesse = le ultime tre.",
    },
    "ligue-1": {
        "fr": "† En 1994-95 le 18e a été repêché et en 2017-18, 2018-19 et 2020-21 il a gagné un barrage ; quatre équipes sont descendues en 1996-97 et 2022-23. Ici, les trois dernières descendent toujours.",
        "it": "† Nel 1994-95 la 18ª fu ripescata e nel 2017-18, 2018-19 e 2020-21 vinse uno spareggio; nel 1996-97 e 2022-23 retrocessero in quattro. Qui retrocedono sempre le ultime tre.",
    },
    "europa": {
        "fr": "† Cette saison-là, la réalité n'a pas été exactement « les trois derniers descendent » (barrage, sanction ou réforme). Ici, les trois dernières descendent toujours ; voir la page du championnat.",
        "it": "† In quella stagione la realtà non è stata esattamente «retrocedono le ultime tre» (spareggio, sanzione o riforma). Qui retrocedono sempre le ultime tre; vedi la pagina del campionato.",
    },
}
ADMIN_NOTES = {
    "laliga": {
        "fr": "‡ 2014-15 : la référence de la 18e place est Eibar, qui a fini en position de relégable sur le terrain, même si c'est Elche qui est descendu sur décision administrative.",
        "it": "‡ 2014-15: il riferimento per il 18º posto è l'Eibar, finito in zona retrocessione sul campo, anche se a scendere fu l'Elche per decisione amministrativa.",
    },
    "premier": {
        "fr": "‡ 1990-91 : Luton Town, 18e, compte ici comme relégué alors qu'il s'est maintenu : deux équipes seulement sont descendues, car le championnat passait à 22.",
        "it": "‡ 1990-91: il Luton Town, 18º, qui conta come retrocesso anche se si salvò: ne scesero solo due perché il campionato passava a 22 squadre.",
    },
    "serie-a": {
        "fr": "‡ 2005-06 : Messina, 18e sur le terrain, compte ici comme relégué alors qu'il s'est maintenu, la Juventus ayant été placée à la dernière place à cause du Calciopoli.",
        "it": "‡ 2005-06: il Messina, 18º sul campo, qui conta come retrocesso anche se si salvò perché la Juventus fu spostata all'ultimo posto per Calciopoli.",
    },
    "ligue-1": {
        "fr": "‡ Aucune source partageable ne donne les journées de 1988-89, 1994-95, 1996-97 et 2011-12 : elles sont déduites des dates, et un match reporté peut se trouver dans la mauvaise.",
        "it": "‡ Nessuna fonte condivisibile dà le giornate del 1988-89, 1994-95, 1996-97 e 2011-12: sono dedotte dalle date e una partita rinviata può finire in quella sbagliata.",
    },
    "europa": {
        "fr": "‡ Journées déduites des dates (Ligue 1 1988-89, 1994-95, 1996-97 et 2011-12) : un match reporté peut se trouver dans la mauvaise.",
        "it": "‡ Giornate dedotte dalle date (Ligue 1 1988-89, 1994-95, 1996-97 e 2011-12): una partita rinviata può finire in quella sbagliata.",
    },
}

# En la copia del sitio con las temporadas de 2 puntos cambian los años, el número y los huecos.
if leagues.TWO_POINTS:
    for key, first, seasons in (("laliga", "1987-88", 37), ("premier", "1905-06", 44), ("serie-a", "1948-49", 26),
                                ("ligue-1", "1958-59", 51), ("europa", "1905-06", 158)):
        LEAGUES[key].update(first=first, seasons=seasons)
    GAPS = {
        "laliga": {"fr": ", sans 1995-96 ni 1996-97", "it": ", senza il 1995-96 e il 1996-97"},
        "premier": {"fr": ", avec 20 équipes", "it": ", con 20 squadre"},
        "serie-a": {"fr": ", avec 20 équipes", "it": ", con 20 squadre"},
        "ligue-1": {"fr": ", à 20 équipes", "it": ", con 20 squadre"},
    }

FLAGS = {
    "fr": ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 3 2"><path fill="#fff" d="M0 0h3v2H0z"/>'
           '<path fill="#002654" d="M0 0h1v2H0z"/><path fill="#ce1126" d="M2 0h1v2H2z"/></svg>'),
    "it": ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 3 2"><path fill="#fff" d="M0 0h3v2H0z"/>'
           '<path fill="#009246" d="M0 0h1v2H0z"/><path fill="#ce2b37" d="M2 0h1v2H2z"/></svg>'),
}
BUTTON_LABELS = {"fr": "FRA", "it": "ITA"}

OLD_HIDING_RULE = '[data-lang="es"] .i18n-en, [data-lang="en"] .i18n-es { display:none; }'
NEW_HIDING_RULE = (
    "[data-lang] .i18n-es, [data-lang] .i18n-en, [data-lang] .i18n-fr, [data-lang] .i18n-it { display:none; }\n"
    '  [data-lang="es"] .i18n-es, [data-lang="en"] .i18n-en, [data-lang="fr"] .i18n-fr, '
    '[data-lang="it"] .i18n-it { display:inline; }')

LANGUAGE_CHOICES = (
    'savedLanguage === "es" || savedLanguage === "en" ? savedLanguage : '
    '(navigator.language || "es").toLowerCase().startsWith("es") ? "es" : "en"',
    'savedLanguage === "es" || savedLanguage === "en" ? savedLanguage : (browserIsSpanish ? "es" : "en")',
)
NEW_LANGUAGE_CHOICE = "pickLanguage(savedLanguage)"

# Cambios en el código de las páginas que distinguían solo entre español e inglés.
CODE_CHANGES = (
    ('if (language === "es") return position + ".º";',
     'if (language === "es") return position + ".º";\n'
     '  if (language === "it") return position + "º";\n'
     '  if (language === "fr") return position + (position === 1 ? "er" : "e");'),
    ('return language === "es" ? text.replace(".", ",") : text;',
     'return language !== "en" ? text.replace(".", ",") : text;'),
    ('const shiftHours = language === "es" ? SPANISH_SHIFT_HOURS : 0;',
     'const shiftHours = language !== "en" ? SPANISH_SHIFT_HOURS : 0;'),
)

SPAN_PAIR = re.compile(r'<span class="i18n-es">(.*?)</span><span class="i18n-en">(.*?)</span>', re.DOTALL)
LINK_TAG = re.compile(r"<a [^>]*>|</a>")
HTML_TEXTS = {english: {"fr": french, "it": italian} for english, french, italian in TEXTS}


def translate_fragment(english):
    """Francés e italiano de un trozo de HTML, conservando sus enlaces."""
    links = LINK_TAG.findall(english)
    key = english
    for position, link in enumerate(links):
        key = key.replace(link, "{" + str(position) + "}", 1)
    if key not in HTML_TEXTS:
        raise ValueError(f"Falta la traducción al francés y al italiano de: {key}")
    translated = dict(HTML_TEXTS[key])
    for language in LANGUAGES:
        for position, link in enumerate(links):
            translated[language] = translated[language].replace("{" + str(position) + "}", link)
    return translated


def add_html_texts(html):
    def add_spans(match):
        translated = translate_fragment(match[2])
        return match[0] + "".join(f'<span class="i18n-{code}">{translated[code]}</span>' for code in LANGUAGES)

    def add_titles(match):
        title, separator, suffix = match[1].partition(" · ")
        translated = translate_fragment(title)
        suffixes = {"fr": "Le point de non-retour", "it": "Il punto di non ritorno"}
        return match[0] + "".join(f' data-title-{code}="{translated[code]} · {suffixes[code]}"' for code in LANGUAGES)

    html = SPAN_PAIR.sub(add_spans, html)
    return re.sub(r'data-title-en="([^"]*)"', add_titles, html)


def add_buttons(html):
    def buttons(match):
        added = ""
        for code in LANGUAGES:
            flag = base64.b64encode(FLAGS[code].encode("utf-8")).decode("ascii")
            added += (f'\n      <button class="opcion-idioma" data-lang-opcion="{code}" type="button">'
                      f'<img class="bandera-boton" src="data:image/svg+xml;base64,{flag}" alt="{code.upper()}">'
                      f' {BUTTON_LABELS[code]}</button>')
        return match[0] + added

    html, count = re.subn(r'<button class="opcion-idioma" data-lang-opcion="en".*?</button>', buttons, html)
    if count != 1:
        raise ValueError("No se encuentra el botón de inglés para añadir FR e IT")
    return html


def site_constant(league_key):
    """Datos de la liga que usan los textos: nombre, alcance, temporadas y notas."""
    league = LEAGUES[league_key]
    first, last, seasons = league["first"], league["last"], league["seasons"]
    name = {code: league["name"] for code in LANGUAGES}
    in_league = {"fr": f"en {league['name']}", "it": f"in {league['name']}"}
    crumb = {"fr": f"{league['name']}, de {first} à {last}", "it": f"{league['name']}, dal {first} al {last}"}
    gaps = GAPS.get(league_key, {"fr": "", "it": ""})
    scope = {"fr": f"{league['name']}, de {first} à {last}{gaps['fr']} ({seasons} saisons).",
             "it": f"{league['name']}, dal {first} al {last}{gaps['it']} ({seasons} stagioni)."}
    if league_key == "europa":
        name = {"fr": "Les quatre championnats", "it": "I quattro campionati"}
        in_league = {"fr": "dans les quatre championnats", "it": "nei quattro campionati"}
        crumb = {"fr": f"Les quatre championnats, de {first} à {last}", "it": f"I quattro campionati, dal {first} al {last}"}
        points = {"fr": "", "it": ""} if leagues.TWO_POINTS else {"fr": " et 3 points", "it": " e 3 punti"}
        scope = {"fr": f"Les quatre championnats réunis, de {first} à {last} : {seasons} saisons à 20 équipes{points['fr']}.",
                 "it": f"I quattro campionati insieme, dal {first} al {last}: {seasons} stagioni con 20 squadre{points['it']}."}
    empty = {"fr": "", "it": ""}
    return {"name": name, "inLeague": in_league, "crumb": crumb, "scope": scope, "first": first, "last": last,
            "seasons": seasons, "note": NOTES.get(league_key, empty), "admin": ADMIN_NOTES.get(league_key, empty)}


def interface_script(league_key, blocks):
    """Código que añade fr e it a los textos de la página, justo antes de elegir el idioma."""
    texts = "".join((I18N_DIRECTORY / f"{code}.js").read_text(encoding="utf-8") for code in LANGUAGES) if blocks else ""
    return (
        "const SITE = " + json.dumps(site_constant(league_key), ensure_ascii=False) + ";\n"
        "const I18N = {};\n" + texts +
        "Object.entries(I18N).forEach(([code, texts]) => {\n"
        "  if (typeof TEXT !== \"undefined\") TEXT[code] = Object.assign({}, "
        + ", ".join(f"texts.{block}" for block in blocks) + ");\n"
        "  if (typeof STANDINGS_TEXT !== \"undefined\") STANDINGS_TEXT[code] = texts.dialog;\n"
        "});\n"
        "if (typeof SITE_TEXT !== \"undefined\") {\n"
        "  Object.assign(SITE_TEXT, {\n"
        "    fr: { title: \"Le point de non-retour\", breadcrumb: \"Primera División, Premier League, Serie A et Ligue 1\", nav_main: \"Accueil\", nav_track: \"Suivi\", nav_next: \"Prochain match\", nav_pred: \"Simulateur\", nav_hist: \"Historique\", nav_min: \"Point de non-retour\", nav_max: \"Point de retour maximal\", theme_button: \"Clair / sombre\" },\n"
        "    it: { title: \"Il punto di non ritorno\", breadcrumb: \"Primera División, Premier League, Serie A e Ligue 1\", nav_main: \"Principale\", nav_track: \"Andamento\", nav_next: \"Prossima partita\", nav_pred: \"Simulatore\", nav_hist: \"Storico\", nav_min: \"Punto di non ritorno\", nav_max: \"Punto di massimo ritorno\", theme_button: \"Chiaro / scuro\" }\n"
        "  });\n"
        "}\n"
        "function pickLanguage(saved) {\n"
        "  const supported = [\"es\", \"en\", \"fr\", \"it\"];\n"
        "  if (supported.includes(saved)) return saved;\n"
        "  const browser = (navigator.language || \"es\").toLowerCase().slice(0, 2);\n"
        "  return supported.includes(browser) ? browser : \"en\";\n"
        "}\n")


def localise(html, league_key, file_name):
    """La página con los cuatro idiomas. «league_key» es la liga, o «europa» para las cuatro."""
    blocks = list(BLOCKS_BY_FILE.get(file_name, []))
    if file_name == "historial.html" and league_key == "europa":
        blocks = ["header", "historyAll"]
    html = add_html_texts(html)
    html = add_buttons(html)
    html = html.replace(OLD_HIDING_RULE, NEW_HIDING_RULE)
    for old, new in CODE_CHANGES:
        html = html.replace(old, new)
    for choice in LANGUAGE_CHOICES:
        html = html.replace(choice, NEW_LANGUAGE_CHOICE)
    anchor = "let savedLanguage = null;"
    if html.count(anchor) != 1:
        raise ValueError(f"No se encuentra dónde insertar los idiomas en {file_name}")
    html = html.replace(anchor, interface_script(league_key, blocks) + anchor)
    return html
