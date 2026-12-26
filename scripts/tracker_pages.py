"""Páginas «Seguimiento» (un equipo de la temporada en curso frente a la historia) e «Historial»
(el 17.º frente al 18.º de cada temporada).

Reutilizan la cabecera, los estilos y el pie de la página principal. Cada página tiene su plantilla
(tracker_template.html, history_template.html) con su estilo, su marcado y su código; el código común
de idioma y tema está en page_common.js.
"""

import json
import re
from pathlib import Path

import fetch_crests
import league_pages
import leagues

SCRIPTS_DIRECTORY = Path(__file__).resolve().parent
COMMON_SCRIPT_PATH = SCRIPTS_DIRECTORY / "page_common.js"
TEAM_SCRIPT_PATH = SCRIPTS_DIRECTORY / "team_common.js"
TEAM_CSS_PATH = SCRIPTS_DIRECTORY / "team_common.css"

# Nombre de archivo, plantilla y clave de navegación de cada página.
PAGES = (
    ("seguimiento.html", "tracker_template.html", "nav_track", "Seguimiento"),
    ("proximo.html", "next_template.html", "nav_next", "Próximo partido"),
    ("predictor.html", "predictor_template.html", "nav_pred", "Predictor"),
    ("historial.html", "history_template.html", "nav_hist", "Historial"),
)


def extract_team_colors(main_template):
    """Devuelve el literal del objeto TEAM_COLORS de la página principal (única fuente de los colores)."""
    match = re.search(r"const TEAM_COLORS = (\{.*?\});", main_template)
    if match is None:
        raise ValueError("No se encuentra TEAM_COLORS en la plantilla principal")
    return match.group(1)


def build_page(main_template, footer_html, main_href, page_template, navigation_key, page_title, serialized_data):
    """Monta una página con la cabecera y los estilos de la principal y el contenido de su plantilla."""
    header_end = main_template.index("</header>") + len("</header>")
    head_and_header = main_template[:header_end].replace("__STANDINGS_CSS__", "")
    title_start = head_and_header.index("<title>")
    title_end = head_and_header.index("</title>") + len("</title>")
    head_and_header = (head_and_header[:title_start]
                       + f"<title>{page_title} · Primera División</title>"
                       + head_and_header[title_end:])
    head_and_header = head_and_header.replace(
        '<a href="#" aria-current="page" data-i18n="nav_main">', f'<a href="{main_href}" data-i18n="nav_main">')
    current_link = f'data-i18n="{navigation_key}"'
    if head_and_header.count(current_link) != 1:
        raise ValueError(f"La cabecera no tiene un único enlace {navigation_key}")
    head_and_header = head_and_header.replace(current_link, 'aria-current="page" ' + current_link)

    body = (page_template
            .replace("__DATA__", serialized_data)
            .replace("__TEAM_COLORS__", extract_team_colors(main_template))
            .replace("__TEAM_CSS__", TEAM_CSS_PATH.read_text(encoding="utf-8"))
            .replace("__COMMON__", fetch_crests.crests_script() + COMMON_SCRIPT_PATH.read_text(encoding="utf-8"))
            .replace("__TEAM_COMMON__", TEAM_SCRIPT_PATH.read_text(encoding="utf-8")))
    # El pie se coloca entre el contenido y el script, igual que en el resto de páginas.
    script_start = body.index("<script>")
    return (head_and_header + "\n" + body[:script_start] + footer_html + "\n" + body[script_start:]
            + "\n</body>\n</html>\n")


def write_pages(directory, main_template, footer_html, main_href, tracker_data, history_data):
    """Escribe seguimiento.html e historial.html en el directorio indicado."""
    # Cada página lleva solo los datos que usa: el seguimiento no necesita el calendario ni los
    # enfrentamientos directos, y el predictor no necesita estos últimos.
    def without(data, *names):
        return {key: value for key, value in data.items() if key not in names}

    data_by_page = {"seguimiento.html": without(tracker_data, "fixtures", "headToHead"),
                    "proximo.html": tracker_data,
                    "predictor.html": without(tracker_data, "headToHead"),
                    "historial.html": history_data}
    for file_name, template_name, navigation_key, page_title in PAGES:
        if not leagues.ACTIVE.has_current_season and file_name in league_pages.SEASON_PAGES:
            continue
        page_template = (SCRIPTS_DIRECTORY / template_name).read_text(encoding="utf-8")
        serialized = json.dumps(data_by_page[file_name], ensure_ascii=False, separators=(",", ":"))
        html = build_page(main_template, footer_html, main_href, page_template,
                          navigation_key, page_title, serialized)
        league_pages.write_page(directory / file_name, html)
