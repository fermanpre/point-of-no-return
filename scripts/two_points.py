"""Temporadas de 20 equipos y 2 puntos por victoria: cuáles son y cómo se llaman sus equipos.

Se publican en una copia del sitio (docs/con-2-puntos) a la que se llega con el interruptor de la
cabecera. Fuera quedan: Francia 1973-74 a 1975-76 (punto extra por goles) y Francia e Italia
1946-47 (la fuente no trae todos los partidos).
"""

SITE_FOLDER = "con-2-puntos"


def labels(start_years):
    return frozenset(f"{year}-{(year + 1) % 100:02d}" for year in start_years)


START_YEARS = {
    "laliga": tuple(range(1987, 1995)),
    "premier": tuple(range(1905, 1915)),
    "serie-a": tuple(range(1948, 1952)),
    "ligue-1": (*range(1958, 1963), *range(1965, 1968), *range(1970, 1973), *range(1976, 1988), *range(1989, 1994)),
}
SEASONS = {key: labels(years) for key, years in START_YEARS.items()}
COUNTRIES = {"laliga": "spain", "premier": "england", "serie-a": "italy", "ligue-1": "france"}

# Nombre en engsoccerdata -> nombre que usa el sitio. Los que no figuran se quedan como están.
ALIASES = {
    "Athletic Bilbao": "Athletic Club", "Atletico Madrid": "Atlético de Madrid", "CA Osasuna": "Osasuna",
    "CD Castellon": "Castellón", "CD Logrones": "Logroñés", "CD Malaga": "Málaga", "CD Tenerife": "Tenerife",
    "CE Sabadell": "Sabadell", "Cadiz CF": "Cádiz", "Celta Vigo": "Celta de Vigo",
    "Deportivo La Coruna": "Deportivo de La Coruña", "Elche CF": "Elche", "Espanyol Barcelona": "Espanyol",
    "RCD Mallorca": "Mallorca", "Racing Santander": "Racing de Santander", "SD Compostela": "Compostela",
    "Sevilla FC": "Sevilla", "Sporting Gijon": "Sporting de Gijón", "UD Las Palmas": "Las Palmas",
    "UE Lleida": "Lleida", "Valencia CF": "Valencia",
    "AC Milan": "Milan", "AC Venezia": "Venezia", "ACF Fiorentina": "Fiorentina", "AS Bari": "Bari",
    "AS Roma": "Roma", "Bologna FC": "Bologna", "Calcio Padova": "Padova", "Como Calcio": "Como",
    "Genoa CFC": "Genoa", "Lazio Roma": "Lazio", "Modena FC": "Modena", "Novara Calcio": "Novara",
    "SPAL 1907 Ferrara": "SPAL", "SSC Napoli": "Napoli", "Torino FC": "Torino", "US Livorno": "Livorno",
    "US Palermo": "Palermo", "Udinese Calcio": "Udinese", "Unione Triestina": "Triestina",
    "AC Ajaccio": "Ajaccio", "AJ Auxerre": "Auxerre", "AS Aixoise": "Aix", "AS Angouleme": "Angoulême",
    "AS Cannes": "Cannes", "AS Monaco": "Monaco", "AS Nancy": "Nancy", "AS Saint-Etienne": "Saint-Étienne",
    "AS Troyes-Savinienne": "Troyes", "Troyes AF": "Troyes", "Angers SCO": "Angers",
    "Brest Armorique FC": "Brest", "Stade Brest": "Brest", "CS Sedan": "Sedan", "UA Sedan-Torcy": "Sedan",
    "Chamois Niortais": "Niort", "FC Martigues": "Martigues", "FC Metz": "Metz", "FC Mulhouse": "Mulhouse",
    "FC Nantes": "Nantes", "FC Rouen": "Rouen", "FC Sochaux": "Sochaux", "Girondins Bordeaux": "Bordeaux",
    "Grenoble Foot 38": "Grenoble", "Le Havre AC": "Le Havre", "Lille OSC": "Lille", "Limoges FC": "Limoges",
    "Matra Racing": "Racing Paris", "Racing Club de France": "Racing Paris", "Montpellier HSC": "Montpellier",
    "Montpellier La Paillade SC": "Montpellier", "Stade Olympique Montpellierain": "Montpellier",
    "Nimes Olympique": "Nîmes", "OGC Nice": "Nice", "Olympique Ales": "Alès", "Olympique Lyon": "Lyon",
    "Olympique Marseille": "Marseille", "Paris Saint-Germain": "Paris SG", "RC Lens": "Lens",
    "RC Strasbourg": "Strasbourg", "Red Star FC": "Red Star", "SC Bastia": "Bastia", "SM Caen": "Caen",
    "Sporting Toulon Var": "Toulon", "Stade Francais FC": "Stade Français", "Stade Laval": "Laval",
    "Stade Reims": "Reims", "Stade Rennes": "Rennes", "Stade de Paris FC": "Stade de Paris",
    "Toulouse FC": "Toulouse", "Tours FC": "Tours", "US Valenciennes-Anzin": "Valenciennes",
}
