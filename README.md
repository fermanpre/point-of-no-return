# point-of-no-return

Puntos acumulados de cada equipo en cada jornada, para dibujar la **línea de no retorno**: el mínimo de puntos, jornada a jornada, con el que algún equipo ha logrado salvarse del descenso.

Ejemplo de referencia: el West Brom de 2004-05 (la «Great Escape») tenía 10 puntos tras 19 jornadas y 13 tras 23, y se salvó.

## Dos órdenes

Cada equipo se puede ver de dos formas, que solo coinciden mientras no haya aplazamientos:

| Orden | Significado |
|---|---|
| Por jornada oficial | Puntos tras su partido de la jornada k |
| Por partidos jugados | Puntos tras su n-ésimo partido en orden cronológico real |

## Estructura

| Ruta | Contenido |
|---|---|
| `data/<liga>/matches.csv` | Fuente de verdad: temporada, jornada, fecha, local, visitante, goles, fuente |
| `data/<liga>/adjustments.csv` | Sanciones de puntos y descensos administrativos |
| `data/<liga>/standings_final.csv` | Clasificación oficial final, para validar |
| `data/<liga>/review_jornadas.csv` | Partidos con jornada inferida dudosa |
| `scripts/` | Descarga, inferencia de jornada, generación de tablas y validación |
| `output/<liga>/` | Tablas generadas |

## Estado

- LaLiga: desde 1997-98 (tres puntos y veinte equipos), en construcción.
- Otras ligas: previstas.

## Fuentes

- footballcsv/espana (CC0): jornada y fecha desde 2012-13.
- football-data.co.uk: resultados y fechas, sin jornada.
- Jornada oficial de las temporadas anteriores: inferida por la estructura del calendario y contrastada con otra fuente.
