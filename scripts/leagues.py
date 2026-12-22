"""Configuración de cada liga. La liga activa se elige con la variable de entorno PONR_LEAGUE.

Sin la variable, todo corresponde a la Primera División, como antes de que hubiera más ligas.

    python scripts/plot_line.py                      -> Primera División
    PONR_LEAGUE=premier python scripts/plot_line.py  -> Premier League
"""

import os
from dataclasses import dataclass
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class League:
    key: str
    name: str
    data_directory: Path
    raw_directory: Path
    output_directory: Path
    site_directory: Path
    first_start_year: int
    last_start_year: int
    football_data_division: str
    # Desempate por enfrentamientos directos (España) o solo por goles (Inglaterra).
    uses_head_to_head: bool
    # Temporadas en las que el 17.º podía descender por una promoción.
    promotion_playoff_seasons: frozenset
    # Calendario de openfootball de una temporada ({season}).
    openfootball_url: str
    # Horas de diferencia con el Reino Unido de la hora que se muestra en la web.
    hours_ahead_of_uk: int
    # En España, lo que football-data aún no trae sale de Wikipedia; en Inglaterra, de openfootball.
    supplements_from_wikipedia: bool
    # El calendario de openfootball de Inglaterra trae los horarios anunciados; el de España, no.
    calendar_times_are_announced: bool
    # Temporadas sueltas anteriores al tramo continuo (en Inglaterra, la First Division de 20 equipos).
    earlier_start_years: tuple = ()
    # Temporadas en las que solo descendieron dos.
    two_relegated_seasons: frozenset = frozenset()


LEAGUES = {
    "laliga": League(
        key="laliga",
        name="Primera División",
        data_directory=REPOSITORY_ROOT / "data" / "laliga",
        raw_directory=REPOSITORY_ROOT / "data" / "raw",
        output_directory=REPOSITORY_ROOT / "output" / "laliga",
        site_directory=REPOSITORY_ROOT / "docs",
        first_start_year=1997,
        last_start_year=2025,
        football_data_division="SP1",
        uses_head_to_head=True,
        promotion_playoff_seasons=frozenset({"1997-98", "1998-99"}),
        openfootball_url="https://raw.githubusercontent.com/openfootball/espana/master/{season}/1-liga.txt",
        hours_ahead_of_uk=1,
        supplements_from_wikipedia=True,
        calendar_times_are_announced=False,
    ),
    "premier": League(
        key="premier",
        name="Premier League",
        data_directory=REPOSITORY_ROOT / "data" / "premier",
        raw_directory=REPOSITORY_ROOT / "data" / "raw" / "premier",
        output_directory=REPOSITORY_ROOT / "output" / "premier",
        site_directory=REPOSITORY_ROOT / "docs" / "premier",
        first_start_year=1995,
        last_start_year=2025,
        football_data_division="E0",
        uses_head_to_head=False,
        promotion_playoff_seasons=frozenset(),
        openfootball_url="https://raw.githubusercontent.com/openfootball/england/master/{season}/1-premierleague.txt",
        hours_ahead_of_uk=0,
        supplements_from_wikipedia=False,
        calendar_times_are_announced=True,
        earlier_start_years=(1988, 1989, 1990),
        two_relegated_seasons=frozenset({"1990-91"}),
    ),
}

def relegated_places(season):
    """Cuántos equipos descienden esa temporada en la liga activa."""
    return 2 if season in ACTIVE.two_relegated_seasons else 3


ACTIVE = LEAGUES[os.environ.get("PONR_LEAGUE", "laliga")]
