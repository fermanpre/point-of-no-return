"""Descarga los ficheros crudos de Primera División a data/raw/ (caché local, fuera de git).

Fuentes:
- footballcsv/espana (CC0): jornada y fecha, de 2012-13 a 2020-21.
- football-data.co.uk: fecha y resultado, de 1997-98 a 2025-26, sin jornada.
- openfootball/espana (dominio público): jornada oficial, incluidos los partidos
  aplazados bajo su jornada real, de 2012-13 a 2025-26.

Uso:
    python scripts/fetch_sources.py
"""

import time
from pathlib import Path
from urllib.request import Request, urlopen

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
RAW_DIRECTORY = REPOSITORY_ROOT / "data" / "raw"

PAUSE_BETWEEN_DOWNLOADS_SECONDS = 1.0
USER_AGENT = "point-of-no-return/0.1 (personal research)"

FOOTBALLCSV_URL = (
    "https://raw.githubusercontent.com/footballcsv/espana/master/{decade}/{season}/es.1.csv"
)
OPENFOOTBALL_URL = "https://raw.githubusercontent.com/openfootball/espana/master/{season}/1-liga.txt"
FOOTBALL_DATA_URL = "https://www.football-data.co.uk/mmz4281/{code}/SP1.csv"
# Próxima jornada de todas las ligas, con fecha y hora (del Reino Unido).
FOOTBALL_DATA_FIXTURES_URL = "https://www.football-data.co.uk/fixtures.csv"

FIRST_START_YEAR = 1997
LAST_START_YEAR = 2025
FOOTBALLCSV_FIRST_START_YEAR = 2012
FOOTBALLCSV_LAST_START_YEAR = 2020
OPENFOOTBALL_FIRST_START_YEAR = 2012


def season_label(start_year):
    """1997 -> '1997-98'."""
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def football_data_code(start_year):
    """1997 -> '9798'; 2025 -> '2526'."""
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def decade_folder(start_year):
    """2013 -> '2010s'."""
    return f"{start_year // 10 * 10}s"


def download_if_missing(url, destination):
    """Descarga url en destination salvo que ya exista. Devuelve True si descargó."""
    if destination.exists() and destination.stat().st_size > 0:
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=60) as response:
        content = response.read()
    destination.write_bytes(content)
    time.sleep(PAUSE_BETWEEN_DOWNLOADS_SECONDS)
    return True


def main():
    for start_year in range(FIRST_START_YEAR, LAST_START_YEAR + 1):
        label = season_label(start_year)

        football_data_destination = RAW_DIRECTORY / "footballdata" / f"{label}.csv"
        url = FOOTBALL_DATA_URL.format(code=football_data_code(start_year))
        downloaded = download_if_missing(url, football_data_destination)
        print(f"football-data {label}: {'descargado' if downloaded else 'ya estaba'}")

        if FOOTBALLCSV_FIRST_START_YEAR <= start_year <= FOOTBALLCSV_LAST_START_YEAR:
            footballcsv_destination = RAW_DIRECTORY / "footballcsv" / f"{label}.csv"
            url = FOOTBALLCSV_URL.format(decade=decade_folder(start_year), season=label)
            downloaded = download_if_missing(url, footballcsv_destination)
            print(f"footballcsv   {label}: {'descargado' if downloaded else 'ya estaba'}")

        if start_year >= OPENFOOTBALL_FIRST_START_YEAR:
            openfootball_destination = RAW_DIRECTORY / "openfootball" / f"{label}.txt"
            url = OPENFOOTBALL_URL.format(season=label)
            downloaded = download_if_missing(url, openfootball_destination)
            print(f"openfootball  {label}: {'descargado' if downloaded else 'ya estaba'}")


if __name__ == "__main__":
    main()
