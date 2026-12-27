# point-of-no-return

**Verlo en la web:** https://fermanpre.github.io/point-of-no-return/ (se actualiza solo tras cada jornada de la Primera División). Páginas aparte: [punto de no retorno](https://fermanpre.github.io/point-of-no-return/no_return.html) y [punto máximo de retorno](https://fermanpre.github.io/point-of-no-return/max_return.html).

Puntos acumulados de cada equipo en cada jornada, para dibujar la **línea de no retorno**: el mínimo de puntos, jornada a jornada, con el que algún equipo ha logrado salvarse del descenso.

Ejemplo de referencia: el West Brom de 2004-05 (la «Great Escape») tenía 10 puntos tras 19 jornadas y 13 tras 23, y se salvó.

## Estado

- **Primera División, 1997-98 a 2025-26** (29 temporadas, 20 equipos, tres puntos por victoria): datos, tablas y validación hechos.
- Otras ligas: previstas.

## Dos órdenes

Cada equipo se puede ver de dos formas, que solo coinciden mientras no haya aplazamientos:

| Orden | Significado |
|---|---|
| Por jornada oficial | Puntos tras sumar los partidos de las jornadas 1 a k, se hayan jugado cuando se hayan jugado |
| Por partidos jugados | Puntos tras su n-ésimo partido en orden cronológico real |

## Qué cuenta como descender

La web usa siempre el criterio deportivo: cuenta lo que pasó en el campo (descenso directo o play-off perdido). En la 2014-15 el Eibar, que quedó 18.º, cuenta como descendido y el Elche como salvado, aunque quien bajó por decisión administrativa fue el Elche; las páginas lo indican con ‡. Los CSV de `output/` conservan además las columnas con el criterio real (no bajar de categoría).

## Estructura

| Ruta | Contenido |
|---|---|
| `data/laliga/matches.csv` | Fuente de verdad: temporada, jornada, fecha, local, visitante, goles y origen de la jornada |
| `data/laliga/standings_final.csv` | Clasificación final oficial, para validar |
| `data/laliga/relegated.csv` | Descendidos de cada temporada y tipo de descenso |
| `data/laliga/adjustments.csv` | Sanciones de puntos (Racing 2003-04 y Almería 2014-15) |
| `data/laliga/team_aliases.csv` | Nombres de equipo de cada fuente y nombre canónico |
| `data/laliga/review_jornadas.csv` | Partidos con jornada inferida más dudosa |
| `output/laliga/points_by_matchday.csv` | Puntos acumulados por equipo y jornada oficial |
| `output/laliga/points_by_games_played.csv` | Puntos acumulados por equipo y partido jugado |
| `output/laliga/line_of_no_return.csv` | Mínimo de un salvado y máximo de un descendido (`max_relegated_*`), con ambos órdenes y ambos criterios |
| `output/laliga/margins.csv` | Tras cada jornada: máxima ventaja sobre el 18.º de un descendido y máxima desventaja respecto al 17.º de un salvado |
| `output/laliga/movements.csv` | Tras cada jornada: máxima ventaja de quien después cayó a los tres últimos y se salvó, y máxima desventaja de quien después salió de ellos y descendió |
| `output/laliga/standings_by_matchday.csv` | Clasificación completa de cada temporada tras cada jornada oficial (puesto, PJ, puntos, goles); la 38 es la final con ajustes, y las anteriores usan el desempate provisional |
| `output/laliga/true_line.csv` | Tras cada jornada (1 a 37): las líneas «true» y las recuperaciones máximas (ver «Las líneas true») |
| `output/laliga/no_return.html`, `max_return.html` | Páginas del punto de no retorno y del punto máximo de retorno (copias en `docs/`) |
| `output/laliga/line_of_no_return.html` | Gráfico interactivo de la línea, con comparación por equipo y temporada |

## Clasificación de cada jornada

En los recuadros de datos de las tres páginas, los equipos son enlaces: con el ratón, un clic fija el recuadro y luego se pulsa el equipo; con el dedo basta tocarlo. Se abre un diálogo con la clasificación completa de esa temporada tras esa jornada oficial, con el 18.º al 20.º sombreados, botones para pasar de jornada y el aviso del desempate provisional. BDFutbol no admite enlazar una jornada concreta, así que la clasificación se calcula aquí (`build_standings_rows`) y viaja dentro de cada HTML (`scripts/standings_dialog.js` y `.css`, compartidos por las tres plantillas). Los enlaces solo existen con el orden «por jornada oficial» y para las temporadas históricas. La clasificación incluye victorias, empates, derrotas y la racha de los cinco últimos partidos por orden de jornada; al pulsar un equipo se detallan debajo. En el móvil se ocultan PJ, GF y GC.

## Las líneas «true»

Las líneas clásicas miran cómo **acabó** cada equipo. Las «true» miran si **llegó a cambiar de lado** de los tres últimos en alguna jornada posterior (basta una), acabara como acabara. La pertenencia a los tres últimos tras cada jornada sale de la clasificación provisional de `build_tables.bottom_three_by_matchday`, que desempata de forma determinista (orden alfabético si todo empata).

| Columna de `true_line.csv` | Significado |
|---|---|
| `true_min` | Mínimo de puntos tras la jornada J de un equipo que estaba entre los tres últimos y salió de ellos más adelante («true point of no return»); nunca supera a la línea clásica |
| `true_max` | Máximo de puntos de un equipo que estaba fuera de los tres últimos y entró en ellos más adelante («true point of maximum return»); nunca es menor que la línea clásica |
| `recovery_stuck` | Entre los que estaban en el pozo y no salieron nunca, la mayor distancia al 17.º que recuperaron |
| `slip_without_entering` | Entre los que estaban fuera y no entraron nunca, la mayor ventaja sobre el 18.º que perdieron |

En la jornada 38 no queda un «después», así que esas columnas van vacías. Solo se calcula por jornada oficial.

## Cómo reproducirlo

Crea un entorno virtual (mejor fuera de la carpeta del proyecto) e instala `requirements.txt`; después, con ese Python:

```
python scripts\fetch_sources.py          # descarga resultados y jornadas
python scripts\build_matches.py          # data/laliga/matches.csv
python scripts\fetch_relegations.py      # descendidos (Wikipedia)
python scripts\build_standings_final.py  # clasificación oficial y sanciones
python scripts\build_tables.py           # output/laliga/
python scripts\plot_line.py              # output/laliga/line_of_no_return.html
python scripts\update_current_season.py  # temporada en curso, gráfico, volcado a P:, commit y push
python scripts\validate.py               # sale con 1 si algo falla
```

## Temporada en curso

`data/laliga/current_season.csv` guarda la 2026-27 y no entra en las curvas históricas. La jornada sale del calendario de openfootball y el resultado, de football-data.co.uk. La tarea de Windows «point-of-no-return: temporada en curso» ejecuta `update_current_season.py` cada tres horas, hace commit y push de los datos y el gráfico, y deja su registro en `..\_point_of_no_return_update.log`. Al cambiar de temporada hay que actualizar `CURRENT_START_YEAR`, añadir los alias de los equipos nuevos e incorporar la anterior al histórico.

football-data publica con días de retraso, así que los partidos que todavía no trae se toman de la página de la temporada en Wikipedia en español (`scripts/wikipedia_results.py`): la tabla cruzada y las tablas por jornada. Si las dos se contradicen en un partido, no se toma. En cuanto football-data lo publica, manda su resultado, y las diferencias quedan anotadas en el registro. La tarea se ejecuta cada tres horas desde las 10:00, mientras CASH esté encendido.

## Qué gráfico va en cada página

| Página | Gráficos |
|---|---|
| Principal | La línea general (mínimo de un salvado y máximo de un descendido), la comparación con un equipo y la temporada en curso |
| Seguimiento | Un equipo de la temporada en curso frente a la historia: sus puntos por partido jugado sobre las zonas segura, de peligro y «nadie se ha salvado», con la perspectiva histórica («de N equipos con esos puntos, k descendieron») y la clasificación actual |
| Próximo partido | El siguiente partido de un equipo (jornada, fecha y hora), el frente a frente con el rival, el historial entre ambos, y qué supondría ganar, empatar o perder: puntos, zona y cuántos equipos con ese total acabaron descendiendo |
| Predictor | Elegir un resultado para cada partido que le queda a un equipo, ver los puntos proyectados y qué les pasó a los equipos con esos puntos; y qué haría falta para llegar a una cifra de puntos |
| Historial | Los puntos del 17.º y del 18.º de cada temporada, la diferencia entre ambos y los récords |
| Punto de no retorno | La línea con su versión «verdadera», «Se salvaron estando hundidos», «Recuperaron mucho y no salieron» y «Sacaron la cabeza y descendieron» |
| Punto máximo de retorno | La línea con su versión «verdadera», «Descendieron teniendo colchón», «Perdieron mucho y no entraron» y «Cayeron con colchón y se salvaron» |

Las dos páginas de las líneas llevan la comparación con un equipo. Cada una abre con un índice con enlaces a sus gráficos.

### Calendario (próximo partido y predictor)

`data/laliga/fixtures_current.csv` guarda los partidos que faltan de la temporada en curso. La fecha y la hora anunciadas salen de football-data.co.uk y, para lo que este no trae, de las tablas por jornada de Wikipedia en español. Lo regenera la tarea automática (`scripts/current_fixtures.py`): el calendario de openfootball/espana trae la jornada de los 380 partidos, pero una sola fecha orientativa por jornada y, en las jornadas lejanas, sin hora; la fecha y la hora reales de la próxima jornada salen de `fixtures.csv` de football-data.co.uk, que da la hora del Reino Unido, y se pasa a la hora peninsular sumando una hora (los dos países cambian de hora el mismo día). La columna `exact` vale 1 cuando fecha y hora vienen de football-data. Si esa descarga falla, se conservan las horas ya conocidas. Los enfrentamientos directos salen de `matches.csv` y de la temporada en curso, para los equipos de la 2026-27.

El predictor no es un modelo: suma los puntos de los resultados que elige el usuario y cuenta a los equipos históricos con exactamente esos puntos. El estado de sus elecciones va en la dirección (`#equipo=Getafe&p=WD-L`, con `-` para un partido sin elegir) para poder compartirlo.

### Seguimiento e Historial

Se generan con `scripts/tracker_pages.py` desde `tracker_template.html`, `next_template.html`, `predictor_template.html` y `history_template.html`; el código común de idioma y tema está en `page_common.js` y el de las tres páginas por equipo (zonas, comparables, clasificación) en `team_common.js` y `team_common.css`. En el seguimiento, la perspectiva histórica cuenta los equipos de las 29 temporadas con exactamente los mismos puntos tras los mismos partidos jugados, y cada equipo cuenta una vez por temporada. Se muestra siempre el recuento y también el intervalo de ±1 punto, porque con puntos exactos la muestra suele ser pequeña. El resultado final de cada equipo depende del selector «Salvarse». La clasificación actual usa el desempate provisional de siempre. El historial usa la clasificación final en el campo, sin las vías administrativas.

## Pie y páginas informativas

Todas las páginas llevan el mismo pie que PONDERA y F1-stats (Licencia, Privacidad, Acerca de, Sobre el autor, Enlaces, Invítame a una cerveza y GitHub). Se genera desde `scripts/footer_fragment.html`; las seis páginas informativas (`acerca`, `autor`, `cerveza`, `enlaces`, `privacidad`, `licencia`) salen de `scripts/info_pages.py`, en cuatro idiomas y con la cabecera de la principal. No hay cookies; las visitas se cuentan con GoatCounter, y la página de privacidad lo dice así.

## Equipos ya decididos matemáticamente

En las curvas de recuperación («recuperación máxima sin salir» y «ventaja perdida sin entrar») no cuentan los equipos cuyo destino ya estaba decidido en esa jornada: en la ventaja perdida, los que ya no podían descender; en la recuperación, los que ya no podían salvarse. Se mide con el caso más desfavorable (el equipo no suma más y los demás suman todo) y los empates a puntos cuentan como posible rival por encima, porque el desempate no se conoce. Sin esta regla, en la jornada 37 empataban a 3 puntos de «ventaja perdida» 39 equipos, entre ellos campeones.

## Escudos

`python scripts\fetch_crests.py` busca en TheSportsDB el escudo de cada equipo y guarda su dirección en `data/laliga/crests.csv`; las páginas lo enlazan desde allí. Solo hace falta ejecutarlo cuando aparece un equipo nuevo. Los escudos son marcas de sus clubes y no se copian al repositorio.

## Licencia

Código bajo licencia MIT (`LICENSE`); datos, tablas y páginas generadas bajo CC BY-SA 4.0 (`LICENSE-DATA.md`, con las condiciones de cada fuente).

## De dónde sale cada cosa

| Dato | Fuente |
|---|---|
| Resultados y fechas | football-data.co.uk |
| Jornada oficial, 2012-13 a 2025-26 (con partidos aplazados bajo su jornada real) | openfootball/espana (dominio público), contrastada con footballcsv/espana (CC0) |
| Jornada, 1997-98 a 2011-12 | Inferida por la estructura del calendario (script `infer_matchday.py`), comprobada con BDFutbol |
| Jornada en 2005-06 | Calendario de la Liga 2005-06 de elmundo.es (solo el número de jornada de cada partido), porque la inferencia falla en las jornadas 9 a 11 |
| Jornada en 2011-12 | Calendario oficial publicado por as.com (jornadas 1 a 19 y su espejo en 20 a 38), contrastado con las tablas «Jornada N» de la Wikipedia en español (CC BY-SA 4.0); la inferencia falla porque las dos primeras jornadas se aplazaron |
| Descendidos y clasificaciones finales | Wikipedia (solo hechos: equipos, posiciones, partidos y goles) |

## Cómo se infiere la jornada

Cada mitad de la temporada es una liga completa y cada equipo juega una vez por jornada. Para cada mitad se resuelve un problema de asignación entera que minimiza la distancia a la fecha típica de cada jornada. Contra las 14 temporadas con jornada real conocida acierta el 100% en 12 y falla en 2020-21 y 2025-26, que tienen aplazamientos fuertes. Por eso la inferencia se aplica solo antes de 2012-13, donde BDFutbol confirma el 100% de las 13 temporadas inferidas.

## Avisos

- **Jornada de 2005-06 y 2011-12:** viene de calendarios públicos (`scripts/fetch_matchdays_external.py`; `matchday_source` = `elmundo` o `as`). Solo se guarda el número de jornada de cada partido; las páginas descargadas quedan en una caché fuera del repositorio. Las tres fuentes coinciden al 100% con la jornada que había antes (de BDFutbol) en las 760 filas. **BDFutbol** no permite redistribuir sus datos: el comprobador `scripts/check_with_bdfutbol.py` solo compara y no guarda datos suyos (su caché local queda fuera de la carpeta del proyecto, `..\\_point_of_no_return_cache_bdfutbol`). El historial de git de este repositorio conserva una versión antigua de `matches.csv` con la jornada de BDFutbol en esas dos temporadas.
- **Promoción de descenso en 1997-98 y 1998-99:** en esas dos temporadas el 17.º clasificado también jugaba una promoción y podía bajar, y el 18.º podía salvarse. No se tiene en cuenta: descendido = acabar 18.º, 19.º o 20.º, y salvado = el resto (`apply_final_position_rule` en `build_tables.py`). Compostela 1997-98 y Extremadura 1998-99 (17.º, descendidos por la promoción) pasan a salvados, y Real Oviedo 1997-98 (18.º, salvado por la promoción) pasa a descendido; Villarreal 1998-99 (18.º) ya contaba como descendido. Con ello el máximo con el que alguien desciende en la jornada 38 es 43 (Deportivo de La Coruña 2010-11) y no 44. Los gráficos marcan con † a esos equipos y enseñan una nota al pie cuando aparecen.
- **Sanciones de puntos:** se aplican solo en la última jornada de la temporada, porque no se conoce con precisión en qué momento se aplicaron.
- **Errores de Wikipedia detectados:** en 2000-01 su tabla da al Espanyol 15 victorias y 7 empates (los resultados dan 14 y 8) y en 2006-07 difiere en goles de cuatro equipos, sin efecto en puntos ni en el orden. Los resultados se contrastaron entre football-data y BDFutbol.
- **Jornada inferida:** 13 temporadas (1997-98 a 2010-11) tienen jornada inferida y confirmada por BDFutbol, pero la comprobación no es oficial.
- **Fechas:** algunas fechas difieren en un día entre fuentes; no afectan a la jornada.

**Cambio de temporada:** revisar en `scripts/team_common.js` las listas `AWAY_VENUES` (estadio de cada equipo, sin nombres publicitarios; en español se usa en los partidos fuera de casa) y `SPOKEN_NAMES` (cómo se nombra cada equipo en una frase: «el Betis», «la Real Sociedad»).

**Corte de las líneas en las páginas:** se dibujan un punto más allá del último caso observado. La roja es el mínimo de un salvado menos uno (con esto o menos, nadie se ha salvado) y la verde el máximo de un descendido más uno (con esto o más, nadie ha descendido); igual las líneas «verdaderas». Los CSV de `output/laliga/` conservan los valores observados: el desplazamiento se aplica al cargarlos en `scripts/plot_line.py`.

## Premier League

Web en `docs/premier/`, con las 34 temporadas de 20 equipos y tres puntos: 1988-89 a 1990-91 (First Division) y 1995-96 a 2025-26, más la temporada en curso. De 1991-92 a 1994-95 fueron 22 equipos.

- **Configuración:** `scripts/leagues.py`. La liga activa se elige con la variable de entorno `PONR_LEAGUE` (`laliga` por defecto, `premier`).
- **Datos:** `python scripts\fetch_premier.py`, `python scripts\build_premier.py`; después, con `PONR_LEAGUE=premier`, `build_tables.py`, `validate.py` y `plot_line.py`.
- **Páginas:** las plantillas son las mismas; `scripts/league_pages.py` cambia textos, colores, nombres y estadios al escribirlas y falla si queda algún resto de la Primera División.
- **Desempate:** puntos, diferencia de goles y goles a favor. **Sanciones:** Middlesbrough 1996-97, Portsmouth 2009-10, Everton y Nottingham Forest 2023-24, y Arsenal y Manchester United 1990-91.
- **1988-89 a 1990-91:** resultados de engsoccerdata. No hay jornada oficial: la «jornada» de cada equipo es su número de partido (`away_matchday` en `matches.csv`). En 1990-91 solo bajaron dos (la liga pasaba a 22 equipos), pero se cuentan siempre los tres últimos: Luton Town, 18.º, figura como descendido, con una nota al pie.
- **Cambio de temporada:** revisar `PREMIER_TEAM_COLORS`, `PREMIER_SHORT_NAMES`, `PREMIER_AWAY_VENUES` y los escudos (`fetch_crests.py`).
- **Actualización:** `update_current_season.py` recorre las dos ligas y hace un único commit.

## Serie A

Temporadas de 20 equipos y 3 puntos: 2004-05 a 2025-26, más la 2026-27 en curso. Solo fuentes que permiten compartir los datos (ver `LICENSE-DATA.md`).

```
python scripts/build_serie_a.py
PONR_LEAGUE=serie-a python scripts/build_tables.py
PONR_LEAGUE=serie-a python scripts/validate.py
PONR_LEAGUE=serie-a python scripts/plot_line.py
```

- Jornada: calendario de la Wikipedia en italiano hasta 2012-13 y openfootball desde 2013-14.
- 2005-06: clasificación del campo, sin las sanciones del Calciopoli.
- 2004-05 y 2022-23: cuentan los desempates a partido por la salvación.
- Los 8.360 resultados de 2004-05 a 2025-26 se contrastaron con football-data.co.uk: solo difiere Hellas Verona–Roma 2020-21, dado por perdido a la Roma (3-0).

## Ligue 1

19 temporadas de 20 equipos y 3 puntos entre 2002-03 y 2022-23. Sin temporada en curso (ahora juegan 18).

```
python scripts/build_ligue_1.py
PONR_LEAGUE=ligue-1 python scripts/build_tables.py
PONR_LEAGUE=ligue-1 python scripts/validate.py
PONR_LEAGUE=ligue-1 python scripts/plot_line.py
```

- Jornada: RSSSF hasta 2013-14 (4 partidos que omite se deducen de la única jornada libre de ambos equipos) y openfootball desde 2014-15.
- Con la jornada inferida por las fechas (`matchday_source` = `inferida`): 1988-89, 1994-95, 1996-97 y 2011-12. Contra las 11 temporadas conocidas, `infer_matchday.py` acierta el 96% (entre el 81% y el 100%); los 17 partidos más dudosos de esas cuatro están en `data/ligue-1/review_jornadas.csv`. En las páginas llevan la marca ‡.
- Fuera: 1995-96 (13 partidos dudosos) y 2019-20 (suspendida en la jornada 28).
- Tres partidos dados por ganados en los despachos cuentan con sus puntos oficiales y el marcador del campo.
- Los 7.220 resultados se contrastaron con football-data.co.uk: solo difieren dos de esos partidos.

## Las cuatro ligas juntas

```
python scripts/build_combined.py
```

Escribe en `docs/europa/` el gráfico principal, las dos páginas de retorno y el historial de las cuatro ligas. No recalcula nada: toma, jornada a jornada, el valor más extremo de los de cada liga, con sus equipos (108 temporadas de 1988-89 a 2025-26, sin temporada en curso). Hay que volver a ejecutarlo si cambian los datos históricos o las plantillas; la tarea programada no lo necesita.

## Idiomas

Español, inglés, francés e italiano. Las plantillas solo tienen español e inglés; `scripts/translations.py` añade francés e italiano a cada página ya generada:

- `scripts/i18n/fr.js` e `it.js`: textos de la interfaz.
- `scripts/i18n/html_texts.py`: textos del HTML (pie y páginas informativas), con el inglés como clave. La generación se detiene si falta alguno.
- Los datos de cada liga (alcance, número de temporadas y notas al pie) están en `translations.py`. **Al añadir una temporada o cambiar una nota hay que actualizarlos ahí.**

Al cambiar un texto de interfaz hay que cambiarlo también en `fr.js` e `it.js`: nada avisa si se quedan atrás.

## Temporadas de 2 puntos por victoria

50 temporadas de 20 equipos: Inglaterra 1905-06 a 1914-15, España 1987-88 a 1994-95, Italia 1948-49 a 1951-52 y 28 de Francia entre 1958-59 y 1993-94. Fuera quedan Francia 1973-74 a 1975-76 (punto extra por goles) y Francia e Italia 1946-47 (faltan partidos en la fuente).

No son homogéneas con las demás, así que van en una copia del sitio, `docs/con-2-puntos/`, a la que se llega con el interruptor de la cabecera (apagado por defecto). En ellas la jornada de cada equipo es su número de partido (ninguna fuente da la jornada) y descienden siempre los tres últimos.

```
python scripts/build_two_points.py                      # data/con-2-puntos/ (necesita data/raw/two-points/)
PONR_TWO_POINTS=1 PONR_LEAGUE=premier python scripts/build_tables.py
PONR_TWO_POINTS=1 PONR_LEAGUE=premier python scripts/plot_line.py
PONR_TWO_POINTS=1 python scripts/build_combined.py
```

Para que sean comparables, sus puntos, clasificaciones y descensos se **recalculan con 3 puntos por victoria** y los desempates actuales de cada liga: descienden los tres últimos de esa tabla, aunque entonces bajaran otros. Las temporadas en las que cambia algún equipo están en `data/con-2-puntos/cambios.csv` y la copia del sitio las enseña en un desplegable.

Los resultados salen de `jalapic/engsoccerdata`; las sanciones y el contraste, de las tablas de la Wikipedia en inglés. Difieren en 10 filas (algún gol y tres resultados); `build_two_points.py` las lista. Francia 1991-92 no tiene una tabla legible para contrastar. `engsoccerdata` no se descarga solo: los CSV `england`, `spain`, `italy` y `france` de `data-raw/` van en `data/raw/two-points/`, y los artículos de cada temporada en su subcarpeta `wiki/`.

