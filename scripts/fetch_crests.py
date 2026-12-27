"""Busca en TheSportsDB la dirección del escudo de cada equipo y la guarda en data/laliga/crests.csv.

La web no consulta la API: solo enlaza las imágenes que quedan en ese fichero. Los escudos
son marcas de sus clubes y no se copian al repositorio. Se ejecuta a mano cuando aparece un
equipo nuevo; los que ya están en el fichero no se vuelven a buscar.

Uso:
    python scripts\\fetch_crests.py
"""

import csv
import json
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

import fetch_sources
import laliga_sources as sources
import leagues

CRESTS_PATH = leagues.ACTIVE.data_directory / "crests.csv"
# País (o países) de los clubes de cada liga en TheSportsDB.
COUNTRIES = {"laliga": ("Spain",), "premier": ("England", "Wales"), "serie-a": ("Italy",), "ligue-1": ("France", "Monaco")}
SCRIPT_PATH = sources.REPOSITORY_ROOT / "scripts" / "crests.js"
SEARCH_URL = "https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t={name}"
COLUMNS = ["team", "thesportsdb_id", "thesportsdb_name", "crest_url"]
# La versión gratuita admite 30 consultas por minuto.
SECONDS_BETWEEN_REQUESTS = 2.5

# Equipos cuyo nombre en TheSportsDB no es el nuestro.
SEARCH_NAMES = {
    "Alavés": "Deportivo Alaves",
    "Celta de Vigo": "Celta Vigo",
    "Athletic Club": "Athletic Bilbao",
    "Deportivo de La Coruña": "Deportivo La Coruna",
    "FC Barcelona": "Barcelona",
    "Brighton": "Brighton and Hove Albion",
    "Inter": "Inter Milan",
    "Milan": "AC Milan",
    "Lyon": "Olympique Lyonnais",
    "Lille": "Lille OSC",
    "Reims": "Stade de Reims",
    "Arles-Avignon": "Arles Avignon",
    "Racing Paris": "Racing Club de France", "Toulon": "SC Toulon", "Martigues": "FC Martigues",
    "Laval": "Stade Lavallois",
    "Saint-Étienne": "St Etienne",
    "Nîmes": "Nimes",
    "Evian": "Evian",
    "Gazélec Ajaccio": "Gazelec Ajaccio",
}


def load_crests():
    if not CRESTS_PATH.exists():
        return {}
    with open(CRESTS_PATH, encoding="utf-8", newline="") as handle:
        return {row["team"]: row for row in csv.DictReader(handle)}


def crests_script():
    """Código de los escudos (crests.js) con las direcciones guardadas, para insertar en las páginas."""
    addresses = {team: row["crest_url"] for team, row in load_crests().items()}
    serialized = json.dumps(addresses, ensure_ascii=False, separators=(",", ":"))
    return SCRIPT_PATH.read_text(encoding="utf-8").replace("__CRESTS__", serialized)


def all_team_names():
    return sorted(set(sources.load_aliases().values()))


def search_team(name):
    """Devuelve la ficha del equipo de fútbol de la liga que casa con el nombre, o None."""
    request = Request(SEARCH_URL.format(name=quote(name)), headers={"User-Agent": fetch_sources.USER_AGENT})
    while True:
        try:
            with urlopen(request, timeout=30) as response:
                found = json.load(response).get("teams") or []
            break
        except HTTPError as error:
            if error.code != 429:
                raise
            print("Límite de peticiones: espero un minuto", flush=True)
            time.sleep(61)
    for team in found:
        is_league_football = team.get("strCountry") in COUNTRIES[leagues.ACTIVE.key] and team.get("strSport") == "Soccer"
        if is_league_football and team.get("strGender") != "Female" and team.get("strBadge"):
            return team
    return None


def main():
    crests = load_crests()
    missing = []
    for name in all_team_names():
        if name in crests:
            continue
        team = search_team(SEARCH_NAMES.get(name, name))
        time.sleep(SECONDS_BETWEEN_REQUESTS)
        if team is None:
            missing.append(name)
            continue
        crests[name] = {"team": name, "thesportsdb_id": team["idTeam"],
                        "thesportsdb_name": team["strTeam"], "crest_url": team["strBadge"]}
        print(f"{name} -> {team['strTeam']}")
    with open(CRESTS_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(crests[name] for name in sorted(crests))
    print(f"{len(crests)} escudos; sin encontrar: {missing}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
