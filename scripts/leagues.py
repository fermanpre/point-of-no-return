"""Configuración de cada liga. La liga activa se elige con la variable de entorno PONR_LEAGUE.

Sin la variable, todo corresponde a la Primera División, como antes de que hubiera más ligas.

    python scripts/plot_line.py                      -> Primera División
    PONR_LEAGUE=premier python scripts/plot_line.py  -> Premier League
"""

import os
from dataclasses import dataclass, replace
from pathlib import Path

import two_points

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
    # Perdedores de un desempate a partido por la salvación: (temporada, equipo). Los criterios de
    # la liga regular no los reproducen, y en la clasificación final quedan por detrás del empatado.
    playoff_losers: frozenset = frozenset()
    # La Serie A solo publica datos compartibles: nada de football-data en la temporada en curso.
    current_from_football_data: bool = True
    # Temporadas sueltas cuando no forman un tramo continuo; si está, sustituye a first/last_start_year.
    season_start_years: tuple = ()
    # La Ligue 1 juega ahora con 18 equipos: solo historia, sin páginas de la temporada en curso.
    has_current_season: bool = True
    # Carpeta de partidos, clasificaciones y descensos históricos cuando no es «data_directory».
    extended_history_directory: Path = None

    @property
    def history_directory(self):
        return self.extended_history_directory or self.data_directory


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
    ),
    "serie-a": League(
        key="serie-a",
        name="Serie A",
        data_directory=REPOSITORY_ROOT / "data" / "serie-a",
        raw_directory=REPOSITORY_ROOT / "data" / "raw" / "serie-a",
        output_directory=REPOSITORY_ROOT / "output" / "serie-a",
        site_directory=REPOSITORY_ROOT / "docs" / "serie-a",
        first_start_year=2004,
        last_start_year=2025,
        football_data_division="I1",
        uses_head_to_head=True,
        promotion_playoff_seasons=frozenset(),
        openfootball_url="https://raw.githubusercontent.com/openfootball/italy/master/{season}/1-seriea.txt",
        hours_ahead_of_uk=1,
        supplements_from_wikipedia=False,
        calendar_times_are_announced=True,
        current_from_football_data=False,
        playoff_losers=frozenset({("2004-05", "Bologna"), ("2022-23", "Spezia")}),
    ),
    "ligue-1": League(
        key="ligue-1",
        name="Ligue 1",
        data_directory=REPOSITORY_ROOT / "data" / "ligue-1",
        raw_directory=REPOSITORY_ROOT / "data" / "raw" / "ligue-1",
        output_directory=REPOSITORY_ROOT / "output" / "ligue-1",
        site_directory=REPOSITORY_ROOT / "docs" / "ligue-1",
        first_start_year=1988,
        last_start_year=2022,
        # Temporadas de 20 equipos y 3 puntos. Fuera 1995-96 (sin jornada fiable) y 2019-20 (suspendida en la 28).
        season_start_years=(1988, 1994, 1996) + tuple(year for year in range(2002, 2023) if year != 2019),
        has_current_season=False,
        football_data_division="F1",
        uses_head_to_head=False,
        promotion_playoff_seasons=frozenset(),
        openfootball_url="https://raw.githubusercontent.com/openfootball/europe/master/france/{season}_fr1.txt",
        hours_ahead_of_uk=1,
        supplements_from_wikipedia=False,
        calendar_times_are_announced=True,
    ),
}


# Página agregada de las cuatro ligas (build_combined.py): carpeta y nombre en el selector.
COMBINED_KEY = "europa"
COMBINED_NAME = '<span class="i18n-es">Las cuatro</span><span class="i18n-en">All four</span>'


# Copia del sitio con las temporadas de 2 puntos (PONR_TWO_POINTS=1).
TWO_POINTS = os.environ.get("PONR_TWO_POINTS") == "1"


def with_two_point_seasons(league):
    site_directory = REPOSITORY_ROOT / "docs" / two_points.SITE_FOLDER
    return replace(
        league,
        extended_history_directory=REPOSITORY_ROOT / "data" / two_points.SITE_FOLDER / league.key,
        output_directory=REPOSITORY_ROOT / "output" / two_points.SITE_FOLDER / league.key,
        site_directory=site_directory if league.key == "laliga" else site_directory / league.key,
    )


if TWO_POINTS:
    LEAGUES = {key: with_two_point_seasons(league) for key, league in LEAGUES.items()}


ACTIVE = LEAGUES[os.environ.get("PONR_LEAGUE", "laliga")]
