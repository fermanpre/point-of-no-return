"""Obtiene los equipos descendidos de cada temporada de Primera División y los guarda en
data/laliga/relegated.csv.

Fuente: campo «relegated» de la ficha de cada temporada en Wikipedia (en inglés).
Se guardan solo hechos (equipo y motivo), no texto. Las páginas crudas se cachean
en data/wikipedia_cache/ (ignorada por git).

Uso:
    .venv\\Scripts\\python scripts\\fetch_relegations.py
"""

import csv
import re
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laliga_sources as sources

CACHE_DIRECTORY = sources.REPOSITORY_ROOT / "data" / "wikipedia_cache"
OUTPUT_PATH = sources.REPOSITORY_ROOT / "data" / "laliga" / "relegated.csv"
PAGE_URL = "https://en.wikipedia.org/w/index.php?title={title}&action=raw"
USER_AGENT = "point-of-no-return/0.1 (personal research; facts check)"
PAUSE_BETWEEN_DOWNLOADS_SECONDS = 3.0

# Nombres de Wikipedia que no coinciden con el nombre canónico del repositorio.
WIKIPEDIA_TO_CANONICAL = {
    "Barcelona": "FC Barcelona",
    "Athletic Bilbao": "Athletic Club",
    "Sporting Gijón": "Sporting de Gijón",
    "Mérida": "Mérida",
    "Deportivo La Coruña": "Deportivo de La Coruña",
    "Deportivo de La Coruña": "Deportivo de La Coruña",
    "Racing Santander": "Racing de Santander",
    "Racing de Santander": "Racing de Santander",
    "Racing": "Racing de Santander",
    "RC Deportivo": "Deportivo de La Coruña",
    "Celta": "Celta de Vigo",
    "Real Murcia": "Real Murcia",
    "Murcia": "Real Murcia",
    "Recreativo": "Recreativo de Huelva",
    "Recreativo Huelva": "Recreativo de Huelva",
    "Recreativo de Huelva": "Recreativo de Huelva",
    "Salamanca": "UD Salamanca",
    "UD Salamanca": "UD Salamanca",
    "Gimnàstic": "Gimnàstic de Tarragona",
    "Gimnàstic de Tarragona": "Gimnàstic de Tarragona",
    "Celta Vigo": "Celta de Vigo",
    "Celta de Vigo": "Celta de Vigo",
    "Atlético Madrid": "Atlético de Madrid",
    "Atlético de Madrid": "Atlético de Madrid",
    "Espanyol": "Espanyol",
    "Real Oviedo": "Real Oviedo",
    "Oviedo": "Real Oviedo",
    "Real Valladolid": "Real Valladolid",
    "Valladolid": "Real Valladolid",
    "Real Zaragoza": "Real Zaragoza",
    "Zaragoza": "Real Zaragoza",
    "Rayo Vallecano": "Rayo Vallecano",
    "Real Betis": "Real Betis",
    "Betis": "Real Betis",
    "Hércules": "Hércules",
    "Numancia": "Numancia",
    "Las Palmas": "Las Palmas",
    "UD Las Palmas": "Las Palmas",
    "Leganés": "Leganés",
    "Alavés": "Alavés",
    "Deportivo Alavés": "Alavés",
    "Málaga": "Málaga",
    "Cádiz": "Cádiz",
    "Córdoba": "Córdoba",
    "Elche": "Elche",
    "Almería": "Almería",
}


# Descensos administrativos: el equipo estaba a salvo en el campo, pero bajó de categoría.
ADMINISTRATIVELY_RELEGATED = {("2014-15", "Elche")}
# Equipos que bajaban en el campo y se quedaron por un descenso administrativo ajeno.
SAVED_ADMINISTRATIVELY = {
    ("2014-15", "Eibar"): "Bajaba en el campo (18.º) y mantuvo la categoría por el descenso administrativo del Elche",
}
KIND_NOTES = {
    "campo": "Descenso deportivo",
    "play-off": "Perdió el play-off de descenso",
    "administrativo": "Descenso administrativo; estaba a salvo en el campo",
}


def strip_accents(text):
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(char for char in decomposed if unicodedata.category(char) != "Mn")


def wikipedia_title(season):
    """'1997-98' -> '1997–98 La Liga'; '1999-00' -> '1999–2000 La Liga'."""
    start_year = int(season[:4])
    end_year = start_year + 1
    end_text = str(end_year) if end_year % 100 == 0 else f"{end_year % 100:02d}"
    return f"{start_year}–{end_text} La Liga"


def download_page(season):
    destination = CACHE_DIRECTORY / f"{season}.wiki"
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    CACHE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    url = PAGE_URL.format(title=quote(wikipedia_title(season).replace(" ", "_")))
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=60) as response:
        destination.write_bytes(response.read())
    time.sleep(PAUSE_BETWEEN_DOWNLOADS_SECONDS)
    return destination


def canonical_lookup():
    names = set()
    with open(sources.ALIASES_PATH, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            names.add(row["canonical_name"])
    lookup = {strip_accents(name).lower(): name for name in names}
    for wikipedia_name, canonical_name in WIKIPEDIA_TO_CANONICAL.items():
        lookup[strip_accents(wikipedia_name).lower()] = canonical_name
    return lookup


def extract_relegated_field(wikitext):
    """Texto del campo «relegated» de la ficha, que puede ocupar varias líneas."""
    found = re.search(r"^\|\s*relegated\s*=\s*(?P<value>.*?)(?=^\|\s*\w+\s*=|\n\}\})", wikitext,
                      flags=re.S | re.M)
    return found["value"] if found else ""


def parse_relegated_entries(field_text):
    """Devuelve [(nombre_en_wikipedia, nota)] a partir del campo."""
    entries = []
    for part in re.split(r"<br\s*/?>", field_text):
        link = re.search(r"\[\[(?P<page>[^\]|]+)(?:\|(?P<label>[^\]]+))?\]\]", part)
        if not link:
            continue
        name = (link["label"] or link["page"]).strip()
        note_match = re.search(r"\((?P<note>[^)]*)\)", part.replace("&nbsp;", " "))
        note = note_match["note"].strip() if note_match else ""
        entries.append((name, note))
    return entries


def main():
    lookup = canonical_lookup()
    rows = []
    for season in sources.all_season_labels():
        try:
            page_path = download_page(season)
        except OSError as error:
            print(f"{season}: no se pudo descargar ({error})")
            continue
        wikitext = page_path.read_text(encoding="utf-8", errors="replace")
        entries = parse_relegated_entries(extract_relegated_field(wikitext))
        names_for_print = []
        for wikipedia_name, note in entries:
            canonical_name = lookup.get(strip_accents(wikipedia_name).lower())
            if canonical_name is None:
                print(f"{season}: nombre sin alias: {wikipedia_name!r}")
                canonical_name = wikipedia_name
            kind = "play-off" if "playoff" in note.lower() else "campo"
            if (season, canonical_name) in ADMINISTRATIVELY_RELEGATED:
                kind = "administrativo"
            rows.append({"season": season, "team": canonical_name, "kind": kind,
                         "note": KIND_NOTES[kind]})
            names_for_print.append(f"{canonical_name} [{kind}]")
        for (extra_season, extra_team), extra_note in SAVED_ADMINISTRATIVELY.items():
            if extra_season == season:
                rows.append({"season": season, "team": extra_team,
                             "kind": "salvado_administrativo", "note": extra_note})
                names_for_print.append(f"{extra_team} [salvado_administrativo]")
        print(f"{season}: {len(entries)} descendidos: {', '.join(names_for_print)}")

    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["season", "team", "kind", "note"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Escritas {len(rows)} filas en {OUTPUT_PATH.name}")


if __name__ == "__main__":
    main()
