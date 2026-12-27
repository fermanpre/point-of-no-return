"""Genera las páginas de las cuatro ligas juntas (docs/europa y output/europa).

No recalcula nada: cada línea, margen y récord es un máximo o un mínimo por jornada, así que el
agregado es el valor más extremo entre los de las cuatro ligas, con sus equipos. Los datos de cada
liga se leen con las funciones de plot_line.py, en un proceso aparte por liga. Las páginas salen de
las mismas plantillas que las de cada liga, cambiando textos y añadiendo el desplegable de liga.

Uso:
    python scripts/build_combined.py
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIRECTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIRECTORY))

LEAGUE_KEYS = ("laliga", "premier", "serie-a", "ligue-1")
LEAGUE_CODES = {"laliga": "ESP", "premier": "ENG", "serie-a": "ITA", "ligue-1": "FRA"}
LEAGUE_NAMES = {"laliga": "Primera División", "premier": "Premier League", "serie-a": "Serie A", "ligue-1": "Ligue 1"}
# Temporadas en las que la realidad no fue exactamente «bajan los tres últimos» (marca †).
SPECIAL_SEASONS = {
    "laliga": ["1997-98", "1998-99", "2014-15"],
    "premier": ["1990-91"],
    "serie-a": ["2005-06"],
    "ligue-1": ["1994-95", "1996-97", "2017-18", "2018-19", "2020-21", "2022-23"],
}
# Temporadas de la Ligue 1 con la jornada inferida por las fechas (marca ‡).
INFERRED_SEASONS = {"ligue-1": ["1988-89", "1994-95", "1996-97", "2011-12"]}

SPECIAL_NOTE_ES = ('"† En esa temporada la realidad no fue exactamente «bajan los tres últimos» (promoción, sanción o '
                   'reestructuración). Aquí descienden siempre los tres últimos; el detalle, en la página de su liga."')
SPECIAL_NOTE_EN = ('"† In that season reality was not exactly “the bottom three go down” (play-off, sanction or '
                   'restructuring). Here the bottom three are always relegated; see the league’s own page."')
INFERRED_NOTE_ES = ('"‡ Jornada inferida por las fechas (Ligue 1 1988-89, 1994-95, 1996-97 y 2011-12): algún partido '
                    'aplazado puede caer en otra."')
INFERRED_NOTE_EN = ('"‡ Matchdays inferred from the dates (Ligue 1 1988-89, 1994-95, 1996-97 and 2011-12): a '
                    'postponed match may be in the wrong one."')


# --- Lectura de cada liga (se ejecuta en un proceso aparte, con PONR_LEAGUE puesto) -----------

def dump_league():
    """Escribe en la salida estándar, en JSON, los datos históricos de la liga activa."""
    import fetch_crests
    import league_pages
    import leagues
    import plot_line

    trajectories = {
        "jornada": plot_line.load_trajectories("points_by_matchday.csv", "matchday"),
        "partidos": plot_line.load_trajectories(
            "points_by_games_played.csv",
            next(name for name in plot_line.read_rows("points_by_games_played.csv")[0]
                 if name not in ("season", "team", "points", "outcome"))),
    }
    finals = plot_line.load_final_standings()
    plot_line.correct_final_points(finals, trajectories["partidos"])
    profile = league_pages.PROFILES.get(leagues.ACTIVE.key)
    main_template = plot_line.TEMPLATE_PATH.read_text(encoding="utf-8")
    spanish_colors = json.loads(re.search(r"const TEAM_COLORS = (\{.*?\});", main_template).group(1))
    crests_script = fetch_crests.SCRIPT_PATH.read_text(encoding="utf-8")
    spanish_short_names = json.loads(
        re.search(r"const SHORT_NAMES = (\{.*?\});", crests_script, re.DOTALL).group(1))
    json.dump({
        "line": plot_line.load_line(),
        "margins": plot_line.load_margins(),
        "movements": plot_line.load_movements(),
        "trueLine": plot_line.load_true_line(),
        "standings": plot_line.load_standings(),
        "trajectories": trajectories,
        "finals": finals,
        "teams": sorted({key[:-8] for key in trajectories["jornada"]}),
        "colors": profile.team_colors if profile else spanish_colors,
        "shortNames": profile.short_names if profile else spanish_short_names,
        "crests": {team: row["crest_url"] for team, row in fetch_crests.load_crests().items()},
    }, sys.stdout)


def read_league(key):
    environment = dict(os.environ, PONR_LEAGUE=key, PYTHONUTF8="1")
    result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--dump"], env=environment,
                            capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(result.stdout)


# --- Combinación ------------------------------------------------------------------------------

def extreme(items, value_name, holders_name, choose):
    """El valor más extremo (min o max) entre las ligas y los equipos de las que lo alcanzan."""
    with_value = [item for item in items if item[value_name] is not None]
    if not with_value:
        return None, []
    best = choose(item[value_name] for item in with_value)
    holders = [holder for item in with_value if item[value_name] == best for holder in item[holders_name]]
    # Primero los casos más recientes.
    return best, sorted(holders, key=lambda holder: holder[-7:], reverse=True)


def combine_rows(rows_by_league, rules):
    """Combina, posición a posición, listas paralelas de las cuatro ligas."""
    combined = []
    for items in zip(*rows_by_league):
        row = {}
        for value_name, holders_name, choose in rules:
            row[value_name], row[holders_name] = extreme(items, value_name, holders_name, choose)
        combined.append(row)
    return combined


LINE_RULES = (("points", "holders", min), ("maximum", "maximumHolders", max))
MARGIN_RULES = (("margin", "marginHolders", max), ("deficit", "deficitHolders", max))
MOVEMENT_RULES = (("fell", "fellHolders", max), ("escaped", "escapedHolders", max))
TRUE_LINE_RULES = (("trueMin", "trueMinHolders", min), ("trueMax", "trueMaxHolders", max),
                   ("recovery", "recoveryHolders", max), ("slip", "slipHolders", max))


def combine(league_data):
    everything = list(league_data.values())
    team_league = {}
    for key, data in league_data.items():
        for team in data["teams"]:
            if team in team_league:
                raise ValueError(f"Hay dos equipos llamados {team}: {team_league[team]} y {key}")
            team_league[team] = key
    line = {order: {criterion: combine_rows([data["line"][order][criterion] for data in everything], LINE_RULES)
                    for criterion in ("deportivo", "real")}
            for order in everything[0]["line"]}
    merged = {
        "line": line,
        "margins": {criterion: combine_rows([data["margins"][criterion] for data in everything], MARGIN_RULES)
                    for criterion in ("deportivo", "real")},
        "movements": {criterion: combine_rows([data["movements"][criterion] for data in everything], MOVEMENT_RULES)
                      for criterion in ("deportivo", "real")},
        "trueLine": combine_rows([data["trueLine"] for data in everything], TRUE_LINE_RULES),
        "trajectories": {order: {} for order in ("jornada", "partidos")},
        "standings": {},
        "finals": {key: data["finals"] for key, data in league_data.items()},
        "teamLeague": team_league,
        "colors": {},
        "shortNames": {},
        "crests": {},
    }
    for key, data in league_data.items():
        for order in merged["trajectories"]:
            merged["trajectories"][order].update(data["trajectories"][order])
        for season, table in data["standings"].items():
            merged["standings"][key + "|" + season] = table
        for name in ("colors", "shortNames", "crests"):
            merged[name].update(data[name])
    return merged


# --- Páginas ----------------------------------------------------------------------------------

def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def replace_exactly(html, old, new, minimum=1):
    if html.count(old) < minimum:
        raise ValueError(f"No se encuentra en la página: {old[:80]}")
    return html.replace(old, new)


def season_range(merged):
    seasons = sorted({season for finals in merged["finals"].values() for season in finals})
    total = sum(len(finals) for finals in merged["finals"].values())
    return seasons[0], seasons[-1], total


def adapt_texts(html, merged):
    """Cambia los textos de la Primera División por los del agregado. Vale para las tres plantillas."""
    first, last, total = season_range(merged)
    replacements = [
        ("Primera División, de 1997-98 a 2025-26 (29 temporadas)",
         f"Las cuatro ligas juntas, de {first} a {last}: {total} temporadas de 20 equipos y 3 puntos"),
        ("Spain's Primera División, from 1997-98 to 2025-26 (29 seasons)",
         f"The four leagues together, from {first} to {last}: {total} seasons with 20 teams and 3 points"),
        ("Primera División, de 1997-98 a hoy", f"Las cuatro ligas, de {first} a {last}"),
        ("Primera División, from 1997-98 to date", f"All four leagues, from {first} to {last}"),
        ("No se han enfrentado en Primera División desde 1997-98.", ""),
        (" · Primera División", " · Las cuatro ligas"),
    ]
    for old, new in replacements:
        html = html.replace(old, new)
    # El título de las páginas en inglés no debe quedar en español.
    for english_title in ("The point of no return", "The point of maximum return"):
        html = html.replace(english_title + " · Las cuatro ligas", english_title + " · All four leagues")
    html = re.sub(r'"† 1997-98 y 1998-99[^"]*"', lambda match: SPECIAL_NOTE_ES, html)
    html = re.sub(r'"† En 1997-98 y 1998-99[^"]*"', lambda match: SPECIAL_NOTE_ES, html)
    html = re.sub(r'"† 1997-98 and 1998-99[^"]*"', lambda match: SPECIAL_NOTE_EN, html)
    html = re.sub(r'"† In 1997-98 and 1998-99[^"]*"', lambda match: SPECIAL_NOTE_EN, html)
    html = re.sub(r'"‡ 2014-15: la referencia[^"]*"', lambda match: INFERRED_NOTE_ES, html)
    html = re.sub(r'"‡ 2014-15: the 18th[^"]*"', lambda match: INFERRED_NOTE_EN, html)
    return html


def league_constants():
    return ("const LEAGUE_CODES = " + compact_json(LEAGUE_CODES) + ";\n"
            "const SPECIAL_SEASONS = " + compact_json(SPECIAL_SEASONS) + ";\n"
            "const INFERRED_SEASONS = " + compact_json(INFERRED_SEASONS) + ";\n"
            "const leagueOf = name => LEAGUE_OF[name.slice(0, -8)];\n"
            "const standingsKey = name => leagueOf(name) + \"|\" + name.slice(-7);")


FLAGGED_ORIGINAL = """const flagged = name => name + (PROMOTION_SEASONS.includes(name.slice(-7)) ? " †" : "") +
  (name.slice(-7) === ADMIN_SEASON && /Eibar|Elche/.test(name) ? " ‡" : "");"""
FLAGGED_COMBINED = """const flagged = name => name + " (" + LEAGUE_CODES[leagueOf(name)] + ")" +
  (SPECIAL_SEASONS[leagueOf(name)].includes(name.slice(-7)) ? " †" : "") +
  ((INFERRED_SEASONS[leagueOf(name)] || []).includes(name.slice(-7)) ? " ‡" : "");"""

SEASONS_ORIGINAL = """[...new Set(Object.keys(DATA.trajectories.jornada).map(key => key.slice(-7)))]
  .sort().reverse()
  .forEach(season => seasonSelect.add(new Option(season, season)));"""
# Primero se elige liga; las temporadas y los equipos dependen de ella.
SEASONS_COMBINED = """const leagueSelect = document.getElementById("compareLeague");
function fillSeasons(league) {
  seasonSelect.length = 1;
  [...new Set(Object.keys(DATA.trajectories.jornada).filter(key => leagueOf(key) === league).map(key => key.slice(-7)))]
    .sort().reverse()
    .forEach(season => seasonSelect.add(new Option(season, season)));
  seasonSelect.disabled = !league;
}
Object.entries(LEAGUE_NAMES).forEach(([league, name]) => leagueSelect.add(new Option(name, league)));
fillSeasons("");
leagueSelect.addEventListener("change", () => {
  const hadTeam = teamSelect.value !== "";
  fillSeasons(leagueSelect.value);
  fillTeams("", "");
  if (hadTeam) teamSelect.dispatchEvent(new Event("change"));
});"""


def adapt_chart_page(html, merged):
    """Adaptaciones de la principal y de las dos páginas de retorno."""
    html = replace_exactly(html, FLAGGED_ORIGINAL, FLAGGED_COMBINED)
    html = replace_exactly(html, SEASONS_ORIGINAL, SEASONS_COMBINED)
    html = replace_exactly(html, '<select id="compareSeason">',
                           '<select id="compareLeague"><option value="" data-i18n="compare_league_none"></option></select>\n'
                           '      <select id="compareSeason">')
    html = replace_exactly(html, ".filter(key => key.endsWith(season))",
                           ".filter(key => key.endsWith(season) && leagueOf(key) === leagueSelect.value)")
    html = replace_exactly(html, '    seasonSelect.value = key ? key.slice(-7) : "";',
                           '    leagueSelect.value = key ? leagueOf(key) : "";\n'
                           '    fillSeasons(leagueSelect.value);\n'
                           '    seasonSelect.value = key ? key.slice(-7) : "";')
    # La clasificación emergente se busca por liga y temporada.
    html = replace_exactly(html, "!DATA.standings[season]", "!DATA.standings[standingsKey(name)]")
    html = replace_exactly(html, "const data = DATA.standings[season];",
                           'const data = DATA.standings[standingsKey(team + " " + season)];')
    html = replace_exactly(html, '["1988-89", "1989-90", "1990-91"].includes(season) ?', "false ?")
    html = replace_exactly(html, '["1997-98", "1998-99"].includes(season) ?',
                           'SPECIAL_SEASONS[leagueOf(team + " " + season)].includes(season) ?')
    html = replace_exactly(html, 'season === "2014-15" && data.teams && /Eibar/.test(data.teams.join())',
                           '(INFERRED_SEASONS[leagueOf(team + " " + season)] || []).includes(season)')
    for season_none, league_none in (("— temporada —", "— liga —"), ("— season —", "— league —")):
        html = replace_exactly(html, f'compare_season_none: "{season_none}",',
                               f'compare_season_none: "{season_none}", compare_league_none: "{league_none}",')
    html = adapt_texts(html, merged)
    return html


def with_league_constants(serialized_data, merged):
    return (serialized_data + ";\n" + league_constants()
            + "\nconst LEAGUE_OF = " + compact_json(merged["teamLeague"])
            + ";\nconst LEAGUE_NAMES = " + compact_json(LEAGUE_NAMES))


def crests_script(merged):
    import fetch_crests
    script = fetch_crests.SCRIPT_PATH.read_text(encoding="utf-8")
    script = script.replace("__CRESTS__", compact_json(merged["crests"]))
    replacement = "const SHORT_NAMES = " + compact_json(merged["shortNames"]) + ";"
    return re.sub(r"const SHORT_NAMES = \{.*?\};", lambda match: replacement, script, flags=re.DOTALL)


def finish_page(html, path, merged):
    """Menú sin páginas de temporada en curso, selector de liga y enlaces a las páginas informativas."""
    import league_pages
    import leagues
    import translations
    import two_points_pages

    replacement = "const TEAM_COLORS = " + compact_json(merged["colors"]) + ";"
    html = re.sub(r"const TEAM_COLORS = \{.*?\};", lambda match: replacement, html, flags=re.DOTALL)
    html = league_pages.without_season_pages(html)
    html = html.replace("compara el 17.º y el 18.º de cada año", "compara el 17.º y el 18.º de cada liga")
    html = html.replace("compares the 17th and the 18th of each year", "compares the 17th and the 18th of each league")
    information = "../" if "docs" in path.parent.parts else "../laliga/"
    for name in ("licencia", "privacidad", "acerca", "autor", "enlaces", "cerveza"):
        html = html.replace(f'href="{name}.html"', f'href="{information}{name}.html"')
    selector = league_pages.league_selector(path.name, path.parent, current=leagues.COMBINED_KEY)
    html = replace_exactly(html, league_pages.SELECTOR_ANCHOR, league_pages.SELECTOR_ANCHOR + selector)
    if "Primera División, " in html:
        raise ValueError(f"Quedan textos de la Primera División en {path}")
    html = translations.localise(html, leagues.COMBINED_KEY, path.name)
    html = two_points_pages.extend_texts(html, leagues.COMBINED_KEY)
    html = two_points_pages.add_toggle(html, path, leagues.COMBINED_KEY)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def output_targets():
    """(carpeta de salida, nombre del archivo principal) para la copia local y la publicada."""
    import leagues
    import two_points
    folder = two_points.SITE_FOLDER if leagues.TWO_POINTS else ""
    return ((leagues.REPOSITORY_ROOT / "output" / folder / leagues.COMBINED_KEY, "line_of_no_return.html"),
            (leagues.REPOSITORY_ROOT / "docs" / folder / leagues.COMBINED_KEY, "index.html"))


def write_pages(merged):
    import fetch_crests
    import plot_line
    import tracker_pages

    footer_html = plot_line.FOOTER_PATH.read_text(encoding="utf-8")
    main_template = plot_line.TEMPLATE_PATH.read_text(encoding="utf-8")
    dialog_script = plot_line.STANDINGS_JS_PATH.read_text(encoding="utf-8")
    dialog_css = plot_line.STANDINGS_CSS_PATH.read_text(encoding="utf-8").rstrip("\n")

    def with_dialog(template):
        return (template.replace("__FOOTER__", footer_html).replace("__STANDINGS_CSS__", dialog_css)
                .replace("__STANDINGS_JS__", crests_script(merged) + dialog_script))

    main_data = {
        "line": merged["line"], "trueLine": merged["trueLine"], "standings": merged["standings"],
        "trajectories": merged["trajectories"], "current": None,
    }
    pages_data = {
        "line": merged["line"]["jornada"], "trueLine": merged["trueLine"], "margins": merged["margins"],
        "movements": merged["movements"], "trajectories": {"jornada": merged["trajectories"]["jornada"]},
        "standings": merged["standings"], "current": None,
    }
    main_page = adapt_chart_page(
        with_dialog(main_template).replace("__DATA__", with_league_constants(compact_json(main_data), merged)), merged)
    threshold_template = adapt_chart_page(
        with_dialog(plot_line.PAGES_TEMPLATE_PATH.read_text(encoding="utf-8"))
        .replace("__DATA__", with_league_constants(compact_json(pages_data), merged)), merged)

    history_template = (SCRIPTS_DIRECTORY / "history_combined_template.html").read_text(encoding="utf-8")
    history_data = compact_json({"finals": merged["finals"], "names": LEAGUE_NAMES, "codes": LEAGUE_CODES,
                                 "special": SPECIAL_SEASONS})

    for directory, main_name in output_targets():
        finish_page(main_page, directory / main_name, merged)
        for page, file_name in (("min", "no_return.html"), ("max", "max_return.html")):
            html = threshold_template.replace("__PAGE__", page).replace("__MAIN_HREF__", main_name)
            finish_page(html, directory / file_name, merged)
        history_page = tracker_pages.build_page(
            main_template, footer_html, main_name, history_template, "nav_hist", "Historial", history_data)
        history_page = history_page.replace(fetch_crests.crests_script(), crests_script(merged))
        finish_page(adapt_texts(history_page, merged), directory / "historial.html", merged)


def main():
    if "--dump" in sys.argv:
        dump_league()
        return
    sys.stdout.reconfigure(encoding="utf-8")
    league_data = {key: read_league(key) for key in LEAGUE_KEYS}
    merged = combine(league_data)
    write_pages(merged)
    first, last, total = season_range(merged)
    print(f"{total} temporadas de {first} a {last}, {len(merged['teamLeague'])} equipos")


if __name__ == "__main__":
    main()
