"""Descarga los ficheros crudos de la Premier League a data/raw/premier/ (caché local, fuera de git).

Fuentes:
- football-data.co.uk (E0): fecha y resultado, de 1995-96 a hoy.
- footballcsv/england (CC0): jornada, de 1995-96 a 1999-00.
- openfootball/england (CC0): jornada, de 2000-01 a hoy, y calendario de la temporada en curso.
- Wikipedia en inglés (CC BY-SA 4.0): wikitexto de cada temporada (clasificación y sanciones).

Uso:
    python scripts/fetch_premier.py
"""

from urllib.parse import quote

import fetch_sources

RAW_DIRECTORY = fetch_sources.REPOSITORY_ROOT / "data" / "raw" / "premier"

FOOTBALL_DATA_URL = "https://www.football-data.co.uk/mmz4281/{code}/E0.csv"
FOOTBALLCSV_URL = "https://raw.githubusercontent.com/footballcsv/england/master/{decade}/{season}/eng.1.csv"
OPENFOOTBALL_URL = "https://raw.githubusercontent.com/openfootball/england/master/{season}/1-premierleague.txt"
WIKIPEDIA_URL = "https://en.wikipedia.org/w/index.php?title={title}&action=raw"

FIRST_START_YEAR = 1995
LAST_START_YEAR = 2025
FOOTBALLCSV_LAST_START_YEAR = 1999


def wikipedia_title(start_year):
    """1995 -> '1995–96_FA_Premier_League'; desde 2007 el artículo se llama «Premier League»."""
    if start_year == 1999:
        years = "1999–2000"
    else:
        years = f"{start_year}–{(start_year + 1) % 100:02d}"
    competition = "FA_Premier_League" if start_year <= 2006 else "Premier_League"
    return f"{years}_{competition}"


def main():
    for start_year in range(FIRST_START_YEAR, LAST_START_YEAR + 1):
        label = fetch_sources.season_label(start_year)
        downloads = [
            (FOOTBALL_DATA_URL.format(code=fetch_sources.football_data_code(start_year)),
             RAW_DIRECTORY / "footballdata" / f"{label}.csv"),
            (WIKIPEDIA_URL.format(title=quote(wikipedia_title(start_year))),
             RAW_DIRECTORY / "wikipedia" / f"{label}.txt"),
        ]
        if start_year <= FOOTBALLCSV_LAST_START_YEAR:
            downloads.append((FOOTBALLCSV_URL.format(decade=fetch_sources.decade_folder(start_year), season=label),
                              RAW_DIRECTORY / "footballcsv" / f"{label}.csv"))
        else:
            downloads.append((OPENFOOTBALL_URL.format(season=label),
                              RAW_DIRECTORY / "openfootball" / f"{label}.txt"))
        for url, destination in downloads:
            if fetch_sources.download_if_missing(url, destination):
                print("descargado", destination.relative_to(RAW_DIRECTORY), flush=True)


if __name__ == "__main__":
    main()
