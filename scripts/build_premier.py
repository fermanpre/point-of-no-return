"""Genera los datos de la Premier League en data/premier/ a partir de data/raw/premier/.

- matches.csv: resultados y fechas de football-data.co.uk; jornada de footballcsv (1995-96 a
  1999-00) y openfootball (2000-01 en adelante).
- standings_final.csv, relegated.csv y adjustments.csv: de la clasificación de cada temporada
  en la Wikipedia en inglés.
- team_aliases.csv: cómo llama cada fuente a cada equipo.

Uso:
    python scripts/fetch_premier.py
    python scripts/build_premier.py
"""

import csv
import os
import re
import sys
from pathlib import Path

os.environ["PONR_LEAGUE"] = "premier"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources
import leagues

DATA_DIRECTORY = leagues.ACTIVE.data_directory
RAW_DIRECTORY = leagues.ACTIVE.raw_directory
FIRST_OPENFOOTBALL_START_YEAR = 2000

# Nombre canónico de cada equipo y las formas en que aparece en las fuentes (sin «FC» ni «AFC»).
TEAM_NAMES = {
    "Arsenal": [], "Aston Villa": [], "Barnsley": [], "Birmingham City": ["Birmingham"],
    "Blackburn Rovers": ["Blackburn"], "Blackpool": [], "Bolton Wanderers": ["Bolton"], "Bournemouth": [],
    "Bradford City": ["Bradford"], "Brentford": [], "Brighton": ["Brighton & Hove Albion"], "Burnley": [],
    "Cardiff City": ["Cardiff"], "Charlton Athletic": ["Charlton"], "Chelsea": [], "Coventry City": ["Coventry"],
    "Crystal Palace": [], "Derby County": ["Derby"], "Everton": [], "Fulham": [],
    "Huddersfield Town": ["Huddersfield"], "Hull City": ["Hull"], "Ipswich Town": ["Ipswich"],
    "Leeds United": ["Leeds"], "Leicester City": ["Leicester"], "Liverpool": [], "Luton Town": ["Luton"],
    "Manchester City": ["Man City"], "Manchester United": ["Man United"], "Middlesbrough": [],
    "Newcastle United": ["Newcastle"], "Norwich City": ["Norwich"], "Nottingham Forest": ["Nott'm Forest"],
    "Portsmouth": [], "Queens Park Rangers": ["QPR"], "Reading": [], "Sheffield United": [],
    "Sheffield Wednesday": ["Sheffield Weds"], "Southampton": [], "Stoke City": ["Stoke"], "Sunderland": [],
    "Swansea City": ["Swansea"], "Tottenham Hotspur": ["Tottenham"], "Watford": [],
    "West Bromwich Albion": ["West Brom"], "West Ham United": ["West Ham"], "Wigan Athletic": ["Wigan"],
    "Wimbledon": [], "Wolverhampton Wanderers": ["Wolves"], "Millwall": [],
}

CANONICAL_BY_NAME = {}
for canonical_name, other_names in TEAM_NAMES.items():
    for name in [canonical_name] + other_names:
        CANONICAL_BY_NAME[name] = canonical_name


def canonical(source_name):
    """'AFC Bournemouth' -> 'Bournemouth'; 'Sunderland A.F.C.' -> 'Sunderland'."""
    cleaned = source_name.strip().replace("A.F.C.", "AFC").replace("F.C.", "FC")
    cleaned = re.sub(r"^AFC\s+|\s+(?:FC|AFC)$", "", cleaned).strip()
    return CANONICAL_BY_NAME[cleaned]


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def collect_aliases(seasons):
    """Recorre las fuentes y devuelve {(fuente, nombre): canónico} con los nombres que usan."""
    aliases = {}

    def add(source, name):
        aliases[(source, name.strip())] = canonical(name)

    for season in seasons:
        if is_earlier_season(season):
            continue
        with open(RAW_DIRECTORY / "footballdata" / f"{season}.csv", encoding="utf-8-sig",
                  errors="replace", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("HomeTeam"):
                    add("football-data", row["HomeTeam"])
                    add("football-data", row["AwayTeam"])
        if season in sources.footballcsv_seasons():
            with open(RAW_DIRECTORY / "footballcsv" / f"{season}.csv", encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    add("footballcsv", row["Team 1"])
                    add("footballcsv", row["Team 2"])
        if season in sources.openfootball_seasons():
            for match in sources.load_openfootball_season(season, {}, resolve_names=False):
                add("openfootball", match["home_team"])
                add("openfootball", match["away_team"])
    return aliases


def is_earlier_season(season):
    return int(season[:4]) in leagues.ACTIVE.earlier_start_years


# Se cuentan siempre los tres últimos. En 1990-91 solo bajaron dos (la liga pasaba a 22 equipos):
# el 18.º se salvó en la realidad, pero aquí cuenta como descendido.
RELEGATION_PLACES = 3

def build_earlier_matches(season):
    """Partidos de 1988-89 a 1990-91 (engsoccerdata). No hay jornada oficial.

    La «jornada» de cada equipo es el número de partido que ha jugado, por orden de fecha: por eso
    el local lleva la suya en «matchday» y el visitante en «away_matchday».
    """
    with open(RAW_DIRECTORY / "engsoccerdata" / "england.csv", encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["tier"] == "1" and row["Season"] == season[:4]]
    if len(rows) != sources.MATCHES_PER_SEASON:
        raise ValueError(f"{season}: engsoccerdata trae {len(rows)} partidos")
    rows.sort(key=lambda row: (row["Date"], row["home"]))
    games_played = {}
    built = []
    for row in rows:
        home_team, away_team = canonical(row["home"]), canonical(row["visitor"])
        for team in (home_team, away_team):
            games_played[team] = games_played.get(team, 0) + 1
        built.append({"season": season, "matchday": games_played[home_team],
                      "away_matchday": games_played[away_team], "date": row["Date"],
                      "home_team": home_team, "away_team": away_team, "home_goals": int(row["hgoal"]),
                      "away_goals": int(row["vgoal"]), "matchday_source": "partidos"})
    built.sort(key=lambda match: (match["matchday"], match["date"], match["home_team"]))
    return built


def build_matches(season, aliases, warnings):
    """Partidos de una temporada con su jornada. La fecha y el resultado salen de football-data."""
    results = sources.load_football_data_season(season, aliases)
    if int(season[:4]) >= FIRST_OPENFOOTBALL_START_YEAR:
        source_name = "openfootball"
        calendar = sources.load_openfootball_season(season, aliases)
    else:
        source_name = "footballcsv"
        calendar = sources.load_footballcsv_season(season, aliases)
    by_pair = {(match["home_team"], match["away_team"]): match for match in calendar}
    built = []
    for match in results:
        other = by_pair[(match["home_team"], match["away_team"])]
        if (other["home_goals"], other["away_goals"]) != (match["home_goals"], match["away_goals"]):
            warnings.append(f"{season} {match['home_team']}-{match['away_team']}: football-data "
                            f"{match['home_goals']}-{match['away_goals']}, {source_name} "
                            f"{other['home_goals']}-{other['away_goals']}")
        built.append(dict(match, matchday=other["matchday"], date=match["date"].isoformat(),
                          matchday_source=source_name))
    built.sort(key=lambda match: (match["matchday"], match["date"], match["home_team"]))
    return built


def read_wikipedia_table(season):
    """Clasificación final según la plantilla {{#invoke:Sports table}} del artículo de la temporada."""
    text = (RAW_DIRECTORY / "wikipedia" / f"{season}.txt").read_text(encoding="utf-8")
    start = re.search(r"#invoke:\s*sports table", text, re.IGNORECASE).start()
    end = text.index("\n}}", start)
    block = text[start:end]
    order = re.search(r"\|\s*team_order\s*=\s*([A-Z0-9_, ]+)", block)
    if order:
        codes = [code.strip() for code in order.group(1).split(",") if code.strip()]
    else:
        numbered = re.findall(r"\|\s*team(\d+)\s*=\s*([A-Z0-9_]+)", block)
        codes = [code for _, code in sorted(numbered, key=lambda item: int(item[0]))]

    def value(name, code, default=None):
        found = re.search(rf"\|\s*{name}_{code}\s*=\s*([−–+-]?\d+)", block)
        if found is None:
            return default
        return int(found.group(1).replace("−", "-").replace("–", "-"))

    table = []
    for position, code in enumerate(codes, start=1):
        link = re.search(rf"\|\s*name_{code}\s*=\s*\[\[(?:[^\]|]*\|)?([^\]|]+)\]\]", block)
        won, drawn, lost = value("win", code), value("draw", code), value("loss", code)
        adjustment = value("adjust_points", code, 0)
        table.append({
            "season": season, "position": position, "team": canonical(link.group(1)),
            "played": won + drawn + lost, "won": won, "drawn": drawn, "lost": lost,
            "goals_for": value("gf", code), "goals_against": value("ga", code),
            "adjustment": adjustment, "points": 3 * won + drawn + adjustment, "status": "",
        })
    if len(table) != sources.TEAMS_PER_SEASON:
        raise ValueError(f"{season}: la clasificación de Wikipedia tiene {len(table)} equipos")
    return table


def main():
    seasons = sources.all_season_labels()
    aliases = collect_aliases(seasons)
    # Además, las variantes habituales de cada equipo: la temporada en curso puede traer ascendidos.
    for team, other_names in TEAM_NAMES.items():
        for name in [team] + other_names:
            aliases.setdefault(("football-data", name), team)
            for variant in (name, name + " FC", name + " AFC", "AFC " + name):
                aliases.setdefault(("openfootball", variant), team)
    alias_rows = [{"source": source, "source_name": name, "canonical_name": team}
                  for (source, name), team in sorted(aliases.items())]
    write_csv(DATA_DIRECTORY / "team_aliases.csv", ["source", "source_name", "canonical_name"], alias_rows)

    matches, standings_rows, relegated_rows, adjustment_rows, warnings = [], [], [], [], []
    for season in seasons:
        if is_earlier_season(season):
            matches.extend(build_earlier_matches(season))
        else:
            matches.extend(build_matches(season, aliases, warnings))
        table = read_wikipedia_table(season)
        standings_rows.extend(table)
        for row in table:
            if row["position"] > sources.TEAMS_PER_SEASON - RELEGATION_PLACES:
                relegated_rows.append({"season": season, "team": row["team"], "kind": "campo",
                                       "note": "Descenso deportivo"})
            if row["adjustment"]:
                adjustment_rows.append({"season": season, "team": row["team"], "points": row["adjustment"],
                                        "reason": f"Sanción de puntos ({row['adjustment']})"})

    write_csv(DATA_DIRECTORY / "matches.csv",
              ["season", "matchday", "away_matchday", "date", "home_team", "away_team", "home_goals",
               "away_goals", "matchday_source"], matches)
    write_csv(DATA_DIRECTORY / "standings_final.csv", list(standings_rows[0]), standings_rows)
    write_csv(DATA_DIRECTORY / "relegated.csv", ["season", "team", "kind", "note"], relegated_rows)
    write_csv(DATA_DIRECTORY / "adjustments.csv", ["season", "team", "points", "reason"], adjustment_rows)
    print(f"{len(matches)} partidos de {len(seasons)} temporadas")
    print("Sanciones:", [(row["season"], row["team"], row["points"]) for row in adjustment_rows])
    for warning in warnings:
        print("aviso:", warning)


if __name__ == "__main__":
    main()
