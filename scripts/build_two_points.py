"""Genera data/con-2-puntos/<liga>/: los datos de cada liga más sus temporadas de 2 puntos.

- Resultados y fechas: engsoccerdata (GPL), en data/raw/two-points/.
- Sanciones y contraste de resultados: tablas de la Wikipedia en inglés, en data/raw/two-points/wiki/.
- Puntos y puesto final: recalculados con 3 puntos por victoria y los desempates del resto del sitio.
  Los equipos que así entran o salen de los tres últimos quedan en data/con-2-puntos/cambios.csv.
- Ninguna fuente dice la jornada: la de cada equipo es el número de partido que ha jugado.

Uso:
    python scripts/build_two_points.py
"""

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leagues
import standings
import two_points
from season_tables import write_csv

RAW_DIRECTORY = leagues.REPOSITORY_ROOT / "data" / "raw" / "two-points"
FILES = ("matches.csv", "standings_final.csv", "relegated.csv", "adjustments.csv")


def read_csv(path):
    with open(path, encoding="utf-8", newline="", errors="replace") as handle:
        reader = csv.DictReader(handle)
        return list(reader), reader.fieldnames


def build_matches(key, season, rows):
    season_rows = [row for row in rows if row["Season"] == season[:4] and row.get("tier", "1") in ("1", "NA")]
    if len(season_rows) != 380:
        raise ValueError(f"{key} {season}: {len(season_rows)} partidos")
    season_rows.sort(key=lambda row: (row["Date"], row["home"]))
    games_played = {}
    built = []
    for row in season_rows:
        home_team, away_team = (two_points.ALIASES.get(name, name) for name in (row["home"], row["visitor"]))
        for team in (home_team, away_team):
            games_played[team] = games_played.get(team, 0) + 1
        built.append({"season": season, "matchday": games_played[home_team], "away_matchday": games_played[away_team],
                      "date": row["Date"], "home_team": home_team, "away_team": away_team,
                      "home_goals": int(row["hgoal"]), "away_goals": int(row["vgoal"]), "matchday_source": "partidos"})
    if set(games_played.values()) != {38} or len(games_played) != 20:
        raise ValueError(f"{key} {season}: {len(games_played)} equipos, partidos {sorted(set(games_played.values()))}")
    return built


def records_from_matches(matches):
    """{equipo: [victorias, empates, derrotas, goles a favor, goles en contra]}."""
    records = {}
    for match in matches:
        for team, scored, conceded in ((match["home_team"], match["home_goals"], match["away_goals"]),
                                       (match["away_team"], match["away_goals"], match["home_goals"])):
            record = records.setdefault(team, [0, 0, 0, 0, 0])
            record[0 if scored > conceded else 1 if scored == conceded else 2] += 1
            record[3] += scored
            record[4] += conceded
    return records


def wikipedia_rows(key, season):
    """[(récord, sanción)] en el orden final de la primera tabla del artículo; None si no la hay."""
    text = (RAW_DIRECTORY / "wiki" / f"{key}_{season[:4]}.txt").read_text(encoding="utf-8", errors="replace")
    found = re.search(r"#invoke:\s*sports table", text, re.IGNORECASE)
    if not found:
        return None
    block = text[found.start():text.index("\n}}", found.start())]
    order = re.search(r"\|\s*team_order\s*=\s*([^\n|<]+)", block)
    if order:
        codes = [code.strip() for code in order.group(1).split(",") if code.strip()]
    else:
        numbered = re.findall(r"\|\s*team(\d+)\s*=\s*([^\s|<]+)", block)
        codes = [code for _, code in sorted(numbered, key=lambda item: int(item[0]))]
    rows = []
    for code in codes:
        def value(name):
            number = re.search(rf"\|\s*{name}_{re.escape(code)}\s*=\s*([−–+-]?\d+)", block)
            return int(number.group(1).replace("−", "-").replace("–", "-")) if number else 0
        rows.append(([value("win"), value("draw"), value("loss"), value("gf"), value("ga")], value("adjust_points")))
    return rows


def penalties(key, season, matches, warnings):
    """{equipo: sanción de puntos} según Wikipedia, que además sirve para contrastar los resultados."""
    records = records_from_matches(matches)
    rows = wikipedia_rows(key, season)
    if rows is None or len(rows) != 20:
        warnings.append(f"{key} {season}: sin tabla de Wikipedia para contrastar")
        return {}
    pending = dict(records)
    adjustments = {}
    for record, adjustment in rows:
        # El equipo cuyo récord se parece más: cero diferencias salvo errores de una de las fuentes.
        team = min(pending, key=lambda name: sum(abs(a - b) for a, b in zip(pending[name], record)))
        if pending[team] != record:
            warnings.append(f"{key} {season} {team}: resultados {records[team]}, Wikipedia {record}")
        del pending[team]
        if adjustment:
            adjustments[team] = adjustment
    return adjustments


def final_table(key, season, matches, adjustments):
    """Clasificación final con 3 puntos por victoria y los desempates actuales de la liga."""
    records = records_from_matches(matches)
    # Los desempates dependen de la liga activa.
    leagues.ACTIVE = leagues.LEAGUES[key]
    table = []
    for position, row in enumerate(standings.final_standings(matches, adjustments), start=1):
        team = row[0]
        won, drawn, lost, scored, conceded = records[team]
        table.append({"season": season, "position": position, "team": team, "played": 38, "won": won, "drawn": drawn,
                      "lost": lost, "goals_for": scored, "goals_against": conceded,
                      "adjustment": adjustments.get(team, 0), "points": 3 * won + drawn + adjustments.get(team, 0),
                      "status": ""})
    return table


def bottom_three_with_two_points(table):
    """Los tres últimos con el recuento original, para señalar qué cambia."""
    def original_key(row):
        return (2 * row["won"] + row["drawn"] + row["adjustment"], row["goals_for"] - row["goals_against"], row["goals_for"])
    return {row["team"] for row in sorted(table, key=original_key)[:3]}


def main():
    warnings = []
    changes = []
    for key, start_years in two_points.START_YEARS.items():
        base_directory = leagues.LEAGUES[key].data_directory
        target_directory = leagues.REPOSITORY_ROOT / "data" / two_points.SITE_FOLDER / key
        base = {name: read_csv(base_directory / name) for name in FILES}
        rows = {name: list(base[name][0]) for name in FILES}
        source_rows, _ = read_csv(RAW_DIRECTORY / f"{two_points.COUNTRIES[key]}.csv")
        for year in start_years:
            season = f"{year}-{(year + 1) % 100:02d}"
            matches = build_matches(key, season, source_rows)
            table = final_table(key, season, matches, penalties(key, season, matches, warnings))
            original = bottom_three_with_two_points(table)
            recalculated = {row["team"] for row in table[-3:]}
            if original != recalculated:
                changes.append({"league": key, "season": season, "before": " / ".join(sorted(original - recalculated)),
                                "after": " / ".join(sorted(recalculated - original))})
            rows["matches.csv"].extend(matches)
            rows["standings_final.csv"].extend(table)
            # Como en el resto del sitio: descienden siempre los tres últimos.
            rows["relegated.csv"].extend({"season": season, "team": row["team"], "kind": "campo",
                                          "note": "Descenso deportivo"} for row in table[-3:])
            rows["adjustments.csv"].extend({"season": season, "team": row["team"], "points": row["adjustment"],
                                            "reason": f"Sanción de puntos ({row['adjustment']})"}
                                           for row in table if row["adjustment"])
        for name in FILES:
            columns = list(base[name][1])
            if name == "matches.csv" and "away_matchday" not in columns:
                columns.insert(columns.index("matchday") + 1, "away_matchday")
            write_csv(target_directory / name, columns, rows[name])
        print(f"{key}: {len(start_years)} temporadas añadidas")
    write_csv(leagues.REPOSITORY_ROOT / "data" / two_points.SITE_FOLDER / "cambios.csv",
              ["league", "season", "before", "after"], changes)
    print(f"temporadas en las que cambia algún descenso: {len(changes)}")
    for warning in warnings:
        print("aviso:", warning)


if __name__ == "__main__":
    main()
