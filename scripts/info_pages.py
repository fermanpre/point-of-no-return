"""Páginas informativas del sitio (acerca, autor, cerveza, enlaces, privacidad, licencia).

Reutilizan la cabecera y los estilos de la página principal y el mismo pie que el resto.
Cada página es bilingüe: el texto en español va en span.i18n-es y el inglés en span.i18n-en.
"""

REPOSITORY_URL = "https://github.com/fermanpre/point-of-no-return"


def bilingual(spanish, english):
    return f'<span class="i18n-es">{spanish}</span><span class="i18n-en">{english}</span>'


def block(tag, spanish, english):
    """Un bloque (párrafo, título, elemento de lista) con las dos lenguas."""
    return f"<{tag}>{bilingual(spanish, english)}</{tag}>"


def link_item(url, spanish_label, english_label, spanish_note="", english_note=""):
    note = f"<span>{bilingual(spanish_note, english_note)}</span>" if spanish_note else ""
    external = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
    return f'<li><a href="{url}"{external}>{bilingual(spanish_label, english_label)}</a>{note}</li>'


def page_about():
    body = [
        block("h2", "Qué es", "What it is"),
        block("p",
              "Un proyecto personal que se pregunta, para la Primera División española, la Premier League inglesa, la Serie A italiana y la Ligue 1 francesa, desde qué punto de la temporada ya no hay vuelta atrás: cuántos puntos tenía como máximo un equipo que acabó descendiendo y cuántos como mínimo uno que acabó salvándose, jornada a jornada: en España de 1997-98 a hoy, en Inglaterra de 1995-96 a hoy en Italia de 2004-05 a hoy y en Francia de 2002-03 a 2022-23.",
              "A personal project that asks, for Spain's Primera División, England's Premier League, Italy's Serie A and France's Ligue 1, from which point of the season there is no way back: how many points a team that was eventually relegated had at most, and how many a team that eventually stayed up had at least, matchday by matchday: from 1997-98 in Spain, from 1995-96 in England from 2004-05 in Italy and from 2002-03 to 2022-23 in France."),
        block("h2", "Qué hay", "What is here"),
        "<ul>",
        block("li", "<b>Principal</b>: las dos líneas y la temporada en curso. La roja marca los puntos con los que, o con menos, nadie se ha salvado; la verde, los puntos con los que, o con más, nadie ha descendido.",
              "<b>Main</b>: the two lines and the current season. The red one marks the total with which, or with fewer, nobody has survived; the green one, the total with which, or with more, nobody has been relegated."),
        block("li", "<b>Punto de no retorno</b> y <b>punto máximo de retorno</b>: lo mismo por separado, con su versión «verdadera» (quién llegó a salir o a entrar en los tres últimos) y la recuperación máxima sin cruzar.",
              "<b>Point of no return</b> and <b>point of maximum return</b>: the same, separately, with their \"true\" version (who actually left or entered the bottom three) and the maximum recovery without crossing."),
        block("li", "<b>Seguimiento</b>: un equipo de la temporada en curso frente a la historia, con cuántos equipos con sus mismos puntos acabaron descendiendo.",
              "<b>Tracker</b>: a team of the current season against history, with how many teams on the same points went on to be relegated."),
        block("li", "<b>Próximo partido</b> y <b>Predictor</b>: el siguiente partido de un equipo con qué supondría cada resultado, y una calculadora de escenarios con los partidos que le quedan.",
              "<b>Next match</b> and <b>Predictor</b>: a team's next match with what each result would mean, and a scenario calculator with the matches it has left."),
        block("li", "<b>Historial</b>: los puntos del 17.º y del 18.º de cada temporada y sus récords.",
              "<b>History</b>: the points of the 17th and the 18th of each season, and their records."),
        block("li", "Al pulsar un equipo en el recuadro de datos se abre la clasificación completa de esa temporada tras esa jornada.",
              "Clicking a team in the data box opens the full standings of that season after that matchday."),
        block("li", "El interruptor de la cabecera añade las temporadas de 20 equipos y 2 puntos por victoria, desde 1905-06. No son homogéneas con las demás: un sistema de puntos diferente cambia los incentivos de los equipos. Para poder compararlas, sus puntos y descensos se recalculan con 3 puntos por victoria.",
              "The switch in the header adds the seasons with 20 teams and 2 points for a win, from 1905-06 on. They are not comparable like for like: a different points system changes the teams' incentives. So that they can be compared, their points and relegations are recalculated with 3 points for a win."),
        "</ul>",
        block("h2", "Cómo se mantiene", "How it is maintained"),
        block("p",
              "Una tarea automática actualiza la temporada en curso varias veces al día: baja los resultados nuevos (de football-data.co.uk y, mientras no los publica, de Wikipedia en España y de openfootball en Inglaterra; en Italia, de openfootball y de la Wikipedia en italiano), regenera las páginas y las publica. Las temporadas históricas se calculan una vez a partir de los resultados partido a partido.",
              "An automatic task updates the current season several times a day: it downloads the new results (from football-data.co.uk and, until it publishes them, from Wikipedia for Spain and openfootball for England; for Italy, from openfootball and the Italian Wikipedia), rebuilds the pages and publishes them. The historical seasons are computed once from match-by-match results."),
        block("h2", "Qué conviene tener presente", "Worth keeping in mind"),
        "<ul>",
        block("li", "En España, en 1997-98 y 1998-99 el 17.º podía descender por promoción y el 18.º salvarse; no se ha tenido en cuenta: descendido es acabar 18.º, 19.º o 20.º.",
              "In Spain, in 1997-98 and 1998-99 the 17th-placed team could be relegated through a play-off and the 18th could survive; this is not taken into account: relegated means finishing 18th, 19th or 20th."),
        block("li", "En Italia, en 2005-06 el Calciopoli envió a la Juventus al último puesto con la liga terminada; aquí cuenta la clasificación del campo, en la que desciende el Messina. Los desempates a partido por la salvación de 2004-05 y 2022-23 sí cuentan.",
              "In Italy, in 2005-06 Calciopoli moved Juventus to last place after the season had ended; the table on the pitch is used here, in which Messina goes down. The relegation play-offs of 2004-05 and 2022-23 do count."),
        block("li", "En Francia faltan 1995-96, sin una jornada fiable, y 2019-20, suspendida en la jornada 28; la jornada de 1988-89, 1994-95, 1996-97 y 2011-12 está inferida por las fechas. En 1994-95 el 18.º se libró del descenso, en 2017-18, 2018-19 y 2020-21 ganó una promoción, y en 1996-97 y 2022-23 bajaron cuatro: aquí descienden siempre los tres últimos.",
              "In France, 1995-96 is missing (no reliable matchdays), as is 2019-20, stopped after matchday 28; the matchdays of 1988-89, 1994-95, 1996-97 and 2011-12 are inferred from the dates. In 1994-95 the 18th was reprieved, in 2017-18, 2018-19 and 2020-21 it won a play-off, and four went down in 1996-97 and 2022-23: here the bottom three are always the relegated teams."),
        block("li", "El desempate de la clasificación entre jornadas es provisional. En España, enfrentamientos directos solo si todos los empatados han jugado ida y vuelta; si no, diferencia de goles. En Italia, como en España. En Inglaterra y Francia, diferencia de goles y después goles a favor.",
              "The tie-break in the table between matchdays is provisional. In Spain, head-to-head only if all tied teams have played home and away; otherwise goal difference. In Italy, as in Spain. In England and France, goal difference and then goals scored."),
        block("li", "Es un análisis histórico, no una predicción ni una recomendación de apuestas.",
              "This is a historical analysis, not a prediction or betting advice."),
        "</ul>",
        block("h2", "Datos y código", "Data and code"),
        block("p",
              f'Las fuentes están en <a href="enlaces.html">Enlaces</a>, la licencia en <a href="licencia.html">Licencia</a> y el código en <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">GitHub</a>.',
              f'The sources are listed in <a href="enlaces.html">Links</a>, the licence in <a href="licencia.html">Licence</a> and the code on <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">GitHub</a>.'),
    ]
    return ("Acerca de", "About", "Qué es este sitio y cómo se mantiene.", "What this site is and how it is maintained.", body)


def page_author():
    body = [
        block("p",
              "Me dedico al análisis de datos y la inteligencia de negocio: Power BI, DAX y Python, construyendo paneles y pipelines. Tengo la certificación Microsoft Power BI Data Analyst Associate (PL-300).",
              "I work in data analysis and business intelligence: Power BI, DAX and Python, building dashboards and pipelines. I hold the Microsoft Power BI Data Analyst Associate (PL-300) certification."),
        block("p",
              'Este sitio es ese mismo oficio aplicado a una afición personal: descarga, extracción, validación, cálculo y publicación automática. Es el tercero de este estilo, después de <a href="https://fermanpre.github.io/f1-stats/" target="_blank" rel="noopener">F1 Lap Times &amp; Gap Chart</a> y <a href="https://fermanpre.github.io/pondera/" target="_blank" rel="noopener">PONDERA</a>.',
              'This site is that same craft applied to a personal hobby: download, extraction, validation, calculation and automatic publication. It is the third of its kind, after <a href="https://fermanpre.github.io/f1-stats/" target="_blank" rel="noopener">F1 Lap Times &amp; Gap Chart</a> and <a href="https://fermanpre.github.io/pondera/" target="_blank" rel="noopener">PONDERA</a>.'),
        block("h2", "Dónde encontrarme", "Where to find me"),
        '<ul class="lista-enlaces">',
        link_item("https://github.com/fermanpre", "GitHub: @fermanpre", "GitHub: @fermanpre"),
        link_item("https://www.linkedin.com/in/fernandomanzanarespreciado/", "LinkedIn: Fernando Manzanares Preciado", "LinkedIn: Fernando Manzanares Preciado"),
        link_item("cerveza.html", "Invítame a una cerveza", "Buy me a beer"),
        "</ul>",
    ]
    return ("Sobre el autor", "About the author", "Fernando Manzanares Preciado.", "Fernando Manzanares Preciado.", body)


def page_beer():
    body = [
        block("p",
              "Este sitio no lleva anuncios, no vende tus datos y no tiene intención de cobrar nada por nada. Lo hago porque me gusta, y seguiría haciéndolo igual aunque nadie donara un euro. Dicho esto, he pensado que estaría bien habilitar una opción para que quien quiera invitarme a algo lo pueda hacer.",
              "This site has no ads, does not sell your data and has no intention of charging for anything. I do it because I enjoy it, and I would keep doing it even if nobody gave a cent. That said, I thought it would be nice to offer an option for anyone who wants to buy me something."),
        '<p><a href="https://github.com/sponsors/fermanpre" target="_blank" rel="noopener">GitHub Sponsors</a></p>',
        block("p", "Con eso, o sin eso, gracias por pasarte por aquí.", "With or without that, thanks for stopping by."),
    ]
    return ("Invítame a una cerveza", "Buy me a beer", "Sin expectativas, solo una opción para quien le apetezca.", "No expectations, just an option for anyone who feels like it.", body)


def page_links():
    body = [
        block("h2", "Fuentes de los datos", "Data sources"),
        block("p", "La Primera División y la Premier League usan football-data.co.uk; todas las ligas, TheSportsDB.", "The Primera División and the Premier League use football-data.co.uk; all leagues use TheSportsDB."),
        '<ul class="lista-enlaces">',
        link_item("https://www.football-data.co.uk/data.php", "football-data.co.uk", "football-data.co.uk",
                  "Resultados y fechas de los partidos.", "Match results and dates."),
        link_item("https://www.thesportsdb.com/", "TheSportsDB", "TheSportsDB",
                  "Escudos de los equipos, enlazados desde su servidor. Los escudos son marcas de sus clubes.",
                  "Club crests, linked from its server. The crests are trademarks of their clubs."),
        link_item("https://github.com/openfootball/espana", "openfootball/espana", "openfootball/espana",
                  "Jornada oficial de 2012-13 a hoy (dominio público).", "Official matchday from 2012-13 onwards (public domain)."),
        link_item("https://github.com/footballcsv/es-espana", "footballcsv/es-espana", "footballcsv/es-espana",
                  "Contraste de la jornada (CC0).", "Matchday cross-check (CC0)."),
        link_item("https://es.wikipedia.org/wiki/Primera_Divisi%C3%B3n_de_Espa%C3%B1a", "Wikipedia: Primera División de España", "Wikipedia: Primera División de España",
                  "Descendidos, clasificaciones finales y contraste de 2011-12 (CC BY-SA 4.0).", "Relegated teams, final standings and the 2011-12 cross-check (CC BY-SA 4.0)."),
        link_item("https://www.elmundo.es/elmundodeporte/especiales/2005/08/liga/primeradivision/calendario/", "El Mundo: calendario 2005-06", "El Mundo: 2005-06 calendar",
                  "Solo el número de jornada de cada partido.", "Only the matchday number of each match."),
        link_item("https://as.com/futbol/2011/07/06/mas_futbol/1309903248_850215.html", "AS: calendario 2011-12", "AS: 2011-12 calendar",
                  "Solo el número de jornada de cada partido.", "Only the matchday number of each match."),
        "</ul>",
        block("h2", "Serie A", "Serie A"),
        '<ul class="lista-enlaces">',
        link_item("https://github.com/openfootball/italy", "openfootball/italy", "openfootball/italy",
                  "Resultados y jornada desde 2013-14, y calendario (dominio público).", "Results and matchday from 2013-14, and fixtures (public domain)."),
        link_item("https://github.com/footballcsv/france", "footballcsv", "footballcsv",
                  "Resultados de 2004-05 a 2012-13 (CC0).", "Results from 2004-05 to 2012-13 (CC0)."),
        link_item("https://it.wikipedia.org/wiki/Serie_A", "Wikipedia en italiano: Serie A", "Italian Wikipedia: Serie A",
                  "Jornada de 2004-05 a 2012-13 y resultados de la temporada en curso (CC BY-SA 4.0).", "Matchday from 2004-05 to 2012-13 and current season results (CC BY-SA 4.0)."),
        link_item("https://en.wikipedia.org/wiki/Serie_A", "Wikipedia en inglés: Serie A", "English Wikipedia: Serie A",
                  "Clasificaciones finales y sanciones (CC BY-SA 4.0).", "Final standings and points deductions (CC BY-SA 4.0)."),
        "</ul>",
        block("h2", "Ligue 1", "Ligue 1"),
        '<ul class="lista-enlaces">',
        link_item("https://github.com/footballcsv/france", "footballcsv/france", "footballcsv/france",
                  "Resultados hasta 2013-14 (CC0).", "Results up to 2013-14 (CC0)."),
        link_item("https://github.com/openfootball/europe", "openfootball/europe", "openfootball/europe",
                  "Resultados y jornada desde 2014-15 (dominio público).", "Results and matchday from 2014-15 (public domain)."),
        link_item("https://www.rsssf.org/tablesf/franhist.html", "RSSSF: Francia", "RSSSF: France",
                  "Jornada de 2002-03 a 2013-14, salvo 2011-12; copia permitida citando a sus autores.", "Matchday from 2002-03 to 2013-14 except 2011-12; copying is allowed with acknowledgement to its authors."),
        link_item("https://en.wikipedia.org/wiki/Ligue_1", "Wikipedia en inglés: Ligue 1", "English Wikipedia: Ligue 1",
                  "Clasificaciones finales y sanciones (CC BY-SA 4.0).", "Final standings and points deductions (CC BY-SA 4.0)."),
        "</ul>",
        block("h2", "Premier League", "Premier League"),
        '<ul class="lista-enlaces">',
        link_item("https://github.com/openfootball/england", "openfootball/england", "openfootball/england",
                  "Jornada oficial de 2000-01 a hoy y calendario (dominio público).", "Official matchday from 2000-01 onwards and fixtures (public domain)."),
        link_item("https://github.com/footballcsv/england", "footballcsv/england", "footballcsv/england",
                  "Jornada de 1995-96 a 1999-00 (CC0).", "Matchday from 1995-96 to 1999-00 (CC0)."),
        link_item("https://github.com/jalapic/engsoccerdata", "jalapic/engsoccerdata", "jalapic/engsoccerdata",
                  "Resultados de la First Division de 1988-89 a 1990-91 y de las temporadas de 2 puntos de las cuatro ligas (GPL).", "First Division results from 1988-89 to 1990-91 and the two-point seasons of all four leagues (GPL)."),
        link_item("https://en.wikipedia.org/wiki/Premier_League", "Wikipedia: Premier League", "Wikipedia: Premier League",
                  "Clasificaciones finales, descendidos, sanciones de puntos y estadios (CC BY-SA 4.0).", "Final standings, relegated teams, points deductions and stadiums (CC BY-SA 4.0)."),
        "</ul>",
        block("h2", "Código", "Code"),
        '<ul class="lista-enlaces">',
        link_item(REPOSITORY_URL, "github.com/fermanpre/point-of-no-return", "github.com/fermanpre/point-of-no-return",
                  "Repositorio del sitio, con los datos, los scripts y la actualización automática.", "The site's repository, with the data, the scripts and the automatic update."),
        "</ul>",
        block("h2", "Otros proyectos del autor", "Other projects by the author"),
        '<ul class="lista-enlaces">',
        link_item("https://fermanpre.github.io/f1-stats/", "F1 Lap Times & Gap Chart", "F1 Lap Times & Gap Chart",
                  "Tiempos por vuelta y diferencias con el líder de las carreras de Fórmula 1.", "Lap times and gaps to the leader of Formula 1 races."),
        link_item("https://fermanpre.github.io/pondera/", "PONDERA", "PONDERA",
                  "Promedio de encuestas y previsión de las elecciones generales de España de 2026.", "Poll average and forecast for Spain's 2026 general election."),
        link_item("https://github.com/fermanpre", "GitHub: @fermanpre", "GitHub: @fermanpre"),
        link_item("https://www.linkedin.com/in/fernandomanzanarespreciado/", "LinkedIn", "LinkedIn"),
        "</ul>",
    ]
    return ("Enlaces", "Links", "Las fuentes de los datos y otros sitios relacionados.", "The data sources and related sites.", body)


def page_privacy():
    body = [
        block("h2", "Qué datos recoge este sitio", "What data this site collects"),
        block("p", "Es un proyecto personal sin cuentas, formularios ni publicidad. La web no te pide ni guarda datos personales.",
              "It is a personal project with no accounts, forms or ads. The site neither asks for nor stores personal data."),
        block("h2", "Almacenamiento en tu navegador", "Storage in your browser"),
        block("p",
              "La web guarda en tu navegador, sin enviarlos a nadie, dos preferencias: el tema claro u oscuro (<code>ponr-tema</code>) y el idioma (<code>ponr-idioma</code>). Son necesarias para el funcionamiento de la página y no requieren consentimiento.",
              "The site stores two preferences in your browser, without sending them to anyone: the light or dark theme (<code>ponr-tema</code>) and the language (<code>ponr-idioma</code>). They are needed for the page to work and do not require consent."),
        block("h2", "Cookies y analítica", "Cookies and analytics"),
        block("p", 'Esta web no usa cookies. Para contar las visitas usa <a href="https://www.goatcounter.com/help/privacy" target="_blank" rel="noopener">GoatCounter</a>, un contador que no guarda cookies ni identificadores en tu navegador: registra la página vista, la web desde la que llegas y datos generales como el navegador, el sistema, el tamaño de pantalla y el país. Los otros recursos externos son los escudos de los equipos, que tu navegador pide a <a href="https://www.thesportsdb.com/" target="_blank" rel="noopener">TheSportsDB</a>; ese servicio recibe tu dirección IP y los datos técnicos habituales de cualquier petición web.',
              'This site uses no cookies. To count visits it uses <a href="https://www.goatcounter.com/help/privacy" target="_blank" rel="noopener">GoatCounter</a>, a counter that stores no cookies or identifiers in your browser: it records the page viewed, the site you came from and general data such as browser, system, screen size and country. The other external resources are the club crests, which your browser requests from <a href="https://www.thesportsdb.com/" target="_blank" rel="noopener">TheSportsDB</a>; that service receives your IP address and the usual technical data of any web request.'),
        block("h2", "Alojamiento", "Hosting"),
        block("p",
              "El sitio se aloja en GitHub Pages (GitHub, Inc.), que puede registrar datos técnicos de las visitas, como la dirección IP, según su propia política de privacidad. Este proyecto no tiene acceso a esos registros.",
              "The site is hosted on GitHub Pages (GitHub, Inc.), which may log technical data about visits, such as the IP address, under its own privacy policy. This project has no access to those logs."),
        block("h2", "Contacto", "Contact"),
        block("p",
              f'Para cualquier duda, consulta <a href="autor.html">Sobre el autor</a> o abre una incidencia en el <a href="{REPOSITORY_URL}/issues" target="_blank" rel="noopener">repositorio</a>.',
              f'For any question, see <a href="autor.html">About the author</a> or open an issue in the <a href="{REPOSITORY_URL}/issues" target="_blank" rel="noopener">repository</a>.'),
    ]
    return ("Privacidad", "Privacy", "Qué datos guarda esta web y cómo puedes controlarlos.", "What data this site stores and how you can control it.", body)


def page_licence():
    body = [
        block("p",
              "El <b>código</b> (carpeta <code>scripts/</code>) se distribuye con la licencia MIT.",
              "The <b>code</b> (<code>scripts/</code> folder) is released under the MIT licence."),
        block("p",
              'Los <b>datos</b>, las tablas de salida y las páginas generadas se distribuyen con la licencia <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.es" target="_blank" rel="noopener">Creative Commons Atribución-CompartirIgual 4.0 Internacional (CC BY-SA 4.0)</a>, porque parte de los hechos recogidos (descendidos, clasificaciones finales) proceden de Wikipedia, que exige compartir igual.',
              'The <b>data</b>, the output tables and the generated pages are released under the <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)</a> licence, because part of the facts collected (relegated teams, final standings) come from Wikipedia, which requires share-alike.'),
        block("p",
              f'Atribución sugerida: «Point of no return», <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">fermanpre/point-of-no-return</a>.',
              f'Suggested attribution: "Point of no return", <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">fermanpre/point-of-no-return</a>.'),
        block("p",
              f'Los textos completos y las condiciones de cada fuente están en <a href="{REPOSITORY_URL}/blob/main/LICENSE" target="_blank" rel="noopener">LICENSE</a> y <a href="{REPOSITORY_URL}/blob/main/LICENSE-DATA.md" target="_blank" rel="noopener">LICENSE-DATA.md</a>.',
              f'The full texts and the terms of each source are in <a href="{REPOSITORY_URL}/blob/main/LICENSE" target="_blank" rel="noopener">LICENSE</a> and <a href="{REPOSITORY_URL}/blob/main/LICENSE-DATA.md" target="_blank" rel="noopener">LICENSE-DATA.md</a>.'),
    ]
    return ("Licencia", "Licence", "Qué puedes hacer con el código y con los datos.", "What you can do with the code and the data.", body)


PAGES = {
    "acerca.html": page_about,
    "autor.html": page_author,
    "cerveza.html": page_beer,
    "enlaces.html": page_links,
    "privacidad.html": page_privacy,
    "licencia.html": page_licence,
}

EXTRA_CSS = """
  .prosa { max-width:760px; line-height:1.55; }
  .prosa h2 { font-size:17px; margin:24px 0 6px; }
  .prosa p, .prosa li { color:var(--ink-2); }
  .prosa a { color:var(--line); }
  .prosa code { background:var(--grid); padding:1px 5px; border-radius:4px; }
  .prosa ul.lista-enlaces { list-style:none; padding:0; }
  .prosa ul.lista-enlaces li { margin:8px 0; }
  .prosa ul.lista-enlaces li > span { display:block; font-size:13px; color:var(--muted); }
"""

PAGE_SCRIPT = """
<script>
const SITE_TEXT = {
  es: { title: "La línea de no retorno", breadcrumb: "Primera División, Premier League, Serie A y Ligue 1", nav_main: "Principal", nav_track: "Seguimiento", nav_next: "Próximo partido", nav_pred: "Predictor", nav_hist: "Historial", nav_min: "Punto de no retorno", nav_max: "Punto máximo de retorno", theme_button: "Claro / oscuro" },
  en: { title: "The point of no return", breadcrumb: "Primera División, Premier League, Serie A and Ligue 1", nav_main: "Main", nav_track: "Tracker", nav_next: "Next match", nav_pred: "Predictor", nav_hist: "History", nav_min: "Point of no return", nav_max: "Point of maximum return", theme_button: "Light / Dark" }
};
function applyLanguage(language) {
  document.documentElement.setAttribute("lang", language);
  document.documentElement.setAttribute("data-lang", language);
  document.title = document.body.getAttribute("data-title-" + language);
  document.querySelectorAll("[data-i18n]").forEach(node => { node.textContent = SITE_TEXT[language][node.getAttribute("data-i18n")]; });
  document.querySelectorAll(".opcion-idioma").forEach(button => {
    button.classList.toggle("activa", button.getAttribute("data-lang-opcion") === language);
  });
}
document.querySelectorAll(".opcion-idioma").forEach(button => {
  button.addEventListener("click", () => {
    const chosen = button.getAttribute("data-lang-opcion");
    try { localStorage.setItem("ponr-idioma", chosen); } catch (error) { /* sin almacenamiento */ }
    applyLanguage(chosen);
  });
});
document.querySelector(".boton-tema").addEventListener("click", () => {
  const explicit = document.documentElement.getAttribute("data-theme");
  const isDark = explicit ? explicit === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  const next = isDark ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  try { localStorage.setItem("ponr-tema", next); } catch (error) { /* sin almacenamiento */ }
});
let savedLanguage = null;
try { savedLanguage = localStorage.getItem("ponr-idioma"); } catch (error) { /* sin almacenamiento */ }
applyLanguage(savedLanguage === "es" || savedLanguage === "en" ? savedLanguage : (navigator.language || "es").toLowerCase().startsWith("es") ? "es" : "en");
</script>
"""


def build_info_page(main_template, footer_html, builder, main_href):
    """Monta una página informativa con la cabecera y los estilos de la principal."""
    title_es, title_en, subtitle_es, subtitle_en, body = builder()
    header_end = main_template.index("</header>") + len("</header>")
    head_and_header = main_template[:header_end]
    head_and_header = head_and_header.replace("__STANDINGS_CSS__", EXTRA_CSS)
    start = head_and_header.index("<title>")
    end = head_and_header.index("</title>") + len("</title>")
    head_and_header = head_and_header[:start] + f"<title>{title_es} · La línea de no retorno</title>" + head_and_header[end:]
    head_and_header = head_and_header.replace(
        '<a href="#" aria-current="page" data-i18n="nav_main">', f'<a href="{main_href}" data-i18n="nav_main">')
    head_and_header = head_and_header.replace("<body>", (
        f'<body data-title-es="{title_es} · La línea de no retorno" '
        f'data-title-en="{title_en} · The point of no return">'))
    main_html = (
        "\n<main>\n"
        f'  <h1>{bilingual(title_es, title_en)}</h1>\n'
        f'  <p class="subtitulo" style="color:var(--ink-2)">{bilingual(subtitle_es, subtitle_en)}</p>\n'
        '  <div class="prosa">\n    ' + "\n    ".join(body) + "\n  </div>\n</main>\n")
    return head_and_header + main_html + footer_html + PAGE_SCRIPT + "</body>\n</html>\n"
