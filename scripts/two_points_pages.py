"""Interruptor de las temporadas de 2 puntos y textos de la copia del sitio que las incluye."""

import csv
import re

import leagues
import two_points

# Textos de cada liga (ya adaptados) que cambian al añadir las temporadas de 2 puntos, en orden.
REPLACEMENTS = {
    "laliga": [("de 1997-98 a", "de 1987-88 a"), ("from 1997-98", "from 1987-88"), ("esde 1997-98", "esde 1987-88"),
               ("ince 1997-98", "ince 1987-88"), ("29 temporadas", "37 temporadas"), ("29 seasons", "37 seasons")],
    "premier": [("de 1988-89 a 1990-91", "de 1905-06 a 1914-15, de 1988-89 a 1990-91"),
                ("from 1988-89 to 1990-91", "from 1905-06 to 1914-15, from 1988-89 to 1990-91"),
                ("1988-89 a 2025-26", "1905-06 a 2025-26"), ("1988-89 to 2025-26", "1905-06 to 2025-26"),
                ("esde 1988-89", "esde 1905-06"), ("ince 1988-89", "ince 1905-06"),
                ("34 temporadas", "44 temporadas"), ("34 seasons", "44 seasons")],
    "serie-a": [("de 2004-05 a", "de 1948-49 a 1951-52 y de 2004-05 a"),
                ("from 2004-05 to", "from 1948-49 to 1951-52 and from 2004-05 to"),
                ("esde 2004-05", "esde 1948-49"), ("ince 2004-05", "ince 1948-49"),
                ("22 temporadas", "26 temporadas"), ("22 seasons", "26 seasons")],
    "ligue-1": [("entre 1988-89 y 2022-23, con 20 equipos y 3 puntos, sin 1995-96 ni 2019-20",
                 "entre 1958-59 y 2022-23, con 20 equipos"),
                ("between 1988-89 and 2022-23, with 20 teams and 3 points, without 1995-96 and 2019-20",
                 "between 1958-59 and 2022-23, with 20 teams"),
                ("de 1988-89 a 2022-23", "de 1958-59 a 2022-23"), ("from 1988-89 to 2022-23", "from 1958-59 to 2022-23"),
                ("esde 1988-89", "esde 1958-59"), ("ince 1988-89", "ince 1958-59"),
                ("23 temporadas", "51 temporadas"), ("23 seasons", "51 seasons")],
    "europa": [],
}
FOR_ALL = [("20 equipos y 3 puntos", "20 equipos"), ("20 teams and 3 points", "20 teams"),
           ("20 équipes et 3 points", "20 équipes"), ("20 squadre e 3 punti", "20 squadre")]

LABEL = {
    "es": "Incluir las temporadas de 2 puntos por victoria",
    "en": "Include the seasons with 2 points for a win",
    "fr": "Inclure les saisons à 2 points par victoire",
    "it": "Includi le stagioni con 2 punti a vittoria",
}
WARNING = {
    "es": "No son homogéneas con las demás: un sistema de puntos diferente cambia los incentivos de los equipos (un empate vale más).",
    "en": "They are not comparable like for like: a different points system changes the teams’ incentives (a draw is worth more).",
    "fr": "Elles ne sont pas homogènes avec les autres : un barème différent change les incitations des équipes (un match nul vaut davantage).",
    "it": "Non sono omogenee con le altre: un diverso sistema di punteggio cambia gli incentivi delle squadre (un pareggio vale di più).",
}
INCLUDED = {
    "es": "Sus puntos, clasificaciones y descensos están recalculados con 3 por victoria; la jornada es el número de partidos jugados y descienden siempre los tres últimos.",
    "en": "Their points, tables and relegations are recalculated with 3 points for a win; the matchday is the number of games played, and the bottom three are always relegated.",
    "fr": "Leurs points, classements et relégations sont recalculés avec 3 points par victoire ; la journée est le nombre de matchs joués et les trois dernières sont toujours reléguées.",
    "it": "Punti, classifiche e retrocessioni sono ricalcolati con 3 punti a vittoria; la giornata è il numero di partite giocate e retrocedono sempre le ultime tre.",
}
CHANGES_TITLE = {
    "es": "Temporadas en las que el recuento cambia quién baja",
    "en": "Seasons where the recount changes who goes down",
    "fr": "Saisons où le recalcul change les relégués",
    "it": "Stagioni in cui il ricalcolo cambia le retrocesse",
}
CHANGE_LINE = {
    "es": "{season}: baja {after} en lugar de {before}",
    "en": "{season}: {after} down instead of {before}",
    "fr": "{season} : {after} relégué à la place de {before}",
    "it": "{season}: retrocede {after} al posto di {before}",
}
CHANGES_PATH = leagues.REPOSITORY_ROOT / "data" / two_points.SITE_FOLDER / "cambios.csv"
STYLE = ('<style>.dos-puntos { margin:8px 0 0; font-size:13px; } .dos-puntos label { display:inline-flex; gap:6px; '
         'align-items:center; cursor:pointer; font-weight:600; } .dos-puntos p { margin:4px 0 0; color:var(--muted); '
         'max-width:70ch; } .dos-puntos details { margin-top:4px; color:var(--muted); } '
         '.dos-puntos summary { cursor:pointer; } .dos-puntos ul { margin:4px 0 0; padding-left:18px; }</style>')


def extend_texts(html, section):
    """En la copia con las temporadas de 2 puntos, pone al día años y número de temporadas."""
    if not leagues.TWO_POINTS:
        return html
    for old, new in REPLACEMENTS[section] + FOR_ALL:
        html = html.replace(old, new)
    return html


def counterpart(path, section):
    """Dirección relativa de la misma página en la otra copia del sitio."""
    name = path.name
    if "docs" not in path.parent.parts:
        return f"../../{section}/{name}" if leagues.TWO_POINTS else f"../con-2-puntos/{section}/{name}"
    depth = 0 if section == "laliga" else 1
    folder = "" if section == "laliga" else section + "/"
    if leagues.TWO_POINTS:
        return "../" * (depth + 1) + folder + name
    return "../" * depth + two_points.SITE_FOLDER + "/" + folder + name


def spans(texts):
    return "".join(f'<span class="i18n-{language}">{text}</span>' for language, text in texts.items())


def changes_list(section):
    """Desplegable con los equipos que entran o salen de los tres últimos al recontar; solo en la copia."""
    with open(CHANGES_PATH, encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if section in ("europa", row["league"])]
    if not rows:
        return ""
    rows.sort(key=lambda row: (row["season"], row["league"]))
    items = "".join("<li>" + spans({language: template.format(**row) for language, template in CHANGE_LINE.items()}) + "</li>"
                    for row in rows)
    return f"<details><summary>{spans(CHANGES_TITLE)} ({len(rows)})</summary><ul>{items}</ul></details>"


def add_toggle(html, path, section):
    """Inserta el interruptor detrás del selector de liga de la cabecera."""
    note = WARNING
    if leagues.TWO_POINTS:
        note = {language: text + " " + INCLUDED[language] for language, text in WARNING.items()}
    checked = " checked" if leagues.TWO_POINTS else ""
    block = (f'\n    <div class="dos-puntos"><label><input type="checkbox" autocomplete="off"{checked} '
             f'data-other="{counterpart(path, section)}" onchange="location.href=this.dataset.other+location.hash">'
             f'<span>{spans(LABEL)}</span></label><p>{spans(note)}</p>{changes_list(section) if leagues.TWO_POINTS else ''}</div>')
    selector = re.search(r'<div class="paginas ligas">.*?</div>', html, re.DOTALL)
    if selector is None:
        raise ValueError(f"No se encuentra dónde poner el interruptor en {path}")
    html = html[:selector.end()] + block + html[selector.end():]
    return html.replace("</head>", STYLE + "\n</head>", 1)
