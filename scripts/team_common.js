// Código común de las páginas por equipo (Seguimiento, Próximo partido y Predictor): datos de la
// temporada en curso, comparación con la historia, gráfico de zonas y clasificación.
// Cada página define antes DATA, TEAM_COLORS y TEXT, y tiene en el HTML los elementos «svg»,
// «tooltip» (opcional), «team» y «criterion»; este código va después de page_common.js.
const TEAM_TEXT = {
  es: {
    team_label: "Equipo",
    pointsText: count => count + (count === 1 ? " punto" : " puntos"),
    match: "Partido",
    result_won: "G", result_drawn: "E", result_lost: "P",
    home: "L", away: "V",
    none: "—",
    zone_safe: range => "Con esos puntos está en la zona segura: nadie ha descendido con " + range + " o más.",
    zone_danger: (minimum, maximum) => "Está en la zona de peligro histórica, que iba de " + minimum + " a " + maximum + ".",
    zone_danger_early: maximum => "Está en la zona de peligro histórica: algún equipo ha descendido con hasta " + maximum + ".",
    zone_down: minimum => "Está por debajo de la zona de peligro: nadie se ha salvado con " + minimum + " o menos.",
    zone_name_safe: "Zona segura", zone_name_danger: "Zona de peligro", zone_name_down: "Nadie se ha salvado",
    legend_max: "Con esto o más, nadie ha descendido", legend_min: "Con esto o menos, nadie se ha salvado",
    outcome_salvado: "salvado", outcome_campo: "descendido", outcome_administrativo: "descendido administrativamente",
    outcome_salvado_administrativo: "salvado por vía administrativa", "outcome_play-off": "descendido en la promoción",
    league_title: "Clasificación de la temporada en curso",
    league_note: date => "Con todos los partidos jugados hasta el " + date + ". Desempate provisional: enfrentamientos directos solo si todos los empatados han jugado ida y vuelta; si no, diferencia de goles. En rojo, los tres últimos.",
    col_position: "Puesto", col_team: "Equipo", col_played: "PJ", col_won: "G", col_drawn: "E", col_lost: "P",
    col_goals_for: "GF", col_goals_against: "GC", col_goal_difference: "DG", col_points_total: "Pts",
    admin_tip: "‡ 2014-15: la referencia del 18.º es el Eibar, que acabó en puesto de descenso en el campo, aunque quien bajó fue el Elche, por decisión administrativa.",
    promotion_note: "† En 1997-98 y 1998-99 el 17.º clasificado también jugaba una promoción de descenso y podía bajar (y el 18.º podía salvarse), pero no lo hemos tenido en cuenta: contamos como descendidos solo a los tres últimos.",
    small_sample: "Muestra pequeña: conviene mirar también el intervalo.",
    no_current: "No hay datos de la temporada en curso."
  },
  en: {
    team_label: "Team",
    pointsText: count => count + (count === 1 ? " point" : " points"),
    match: "Match",
    result_won: "W", result_drawn: "D", result_lost: "L",
    home: "H", away: "A",
    none: "—",
    zone_safe: range => "With those points it is in the safe zone: no team has been relegated with " + range + " or more.",
    zone_danger: (minimum, maximum) => "It is in the historical danger zone, which ran from " + minimum + " to " + maximum + ".",
    zone_danger_early: maximum => "It is in the historical danger zone: some team has been relegated with up to " + maximum + ".",
    zone_down: minimum => "It is below the danger zone: no team has survived with " + minimum + " or fewer.",
    zone_name_safe: "Safe zone", zone_name_danger: "Danger zone", zone_name_down: "No one has survived",
    legend_max: "With this or more, nobody has been relegated", legend_min: "With this or fewer, nobody has survived",
    outcome_salvado: "survived", outcome_campo: "relegated", outcome_administrativo: "relegated administratively",
    outcome_salvado_administrativo: "saved administratively", "outcome_play-off": "relegated in the play-off",
    league_title: "Current season standings",
    league_note: date => "With all matches played up to " + date + ". Provisional tie-break: head-to-head only if all tied teams have played home and away; otherwise goal difference. The bottom three are in red.",
    col_position: "Pos", col_team: "Team", col_played: "MP", col_won: "W", col_drawn: "D", col_lost: "L",
    col_goals_for: "GF", col_goals_against: "GA", col_goal_difference: "GD", col_points_total: "Pts",
    admin_tip: "‡ 2014-15: the 18th-placed reference is Eibar, which finished in the relegation places on the pitch, although Elche was the team sent down by administrative decision.",
    promotion_note: "† In 1997-98 and 1998-99 the team finishing 17th also played a relegation play-off and could go down (and the 18th could survive), but we have not taken that into account: we count only the bottom three as relegated.",
    small_sample: "Small sample: it is worth looking at the range as well.",
    no_current: "There is no data for the current season."
  }
};
Object.keys(TEAM_TEXT).forEach(code => Object.assign(TEXT[code], TEAM_TEXT[code]));

// En el móvil el dibujo se hace casi a tamaño real (340 unidades de ancho), para que se lea.
const narrowScreen = window.matchMedia("(max-width:600px)");
let WIDTH, HEIGHT, LEFT, RIGHT;
function setChartSize() {
  [WIDTH, HEIGHT, LEFT, RIGHT] = narrowScreen.matches ? [340, 420, 26, 14] : [1100, 520, 36, 40];
}
setChartSize();
// En pantalla estrecha solo se rotulan algunas marcas del eje horizontal.
const showTick = (number, total) => !narrowScreen.matches || number === 1 || number === total || (number % 5 === 0 && total - number >= 3);
narrowScreen.addEventListener("change", () => { setChartSize(); render(); });
const TOP = 16, BOTTOM = 40;
const SEASON_GAMES = 38;
// La curva del mínimo no se dibuja antes de este partido: hasta entonces la fijan demasiados equipos a cero puntos.
const FIRST_POSITION_SHOWN = 5;
const RECENT_MATCHES = 5;
// Por debajo de este número de equipos comparables, la muestra es pequeña.
const SMALL_SAMPLE = 8;
const BAND_MARGIN = 1;
const PROMOTION_SEASONS = ["1997-98", "1998-99"];

const teamColor = team => TEAM_COLORS[team] || "var(--compare)";
const teamSelect = document.getElementById("team");
// Qué cuenta como descender: lo que pasó en el campo.
const criterion = () => "deportivo";
const matchPoints = (goalsFor, goalsAgainst) => goalsFor > goalsAgainst ? 3 : (goalsFor === goalsAgainst ? 1 : 0);
const isRelegated = outcome => DATA.relegatedKinds[criterion()].includes(outcome);
// En la 2014-15 bajó el Elche por decisión administrativa; aquí cuenta lo del campo (bajaba el Eibar).
const ADMIN_SEASON = "2014-15";
const flagged = (text, season) => text + (PROMOTION_SEASONS.includes(season) ? " †" : "") +
  (season === ADMIN_SEASON && /Eibar|Elche/.test(text) ? " ‡" : "");
const outcomeLabel = outcome => TEXT[language]["outcome_" + outcome] || outcome.replaceAll("_", " ");
const percentOf = (count, total) => Math.round(100 * count / total);

// Línea roja (con esto o menos nadie se ha salvado; -1 si no la hay) y verde (con esto o más
// nadie ha descendido) tras «game» partidos.
function lineAt(game) {
  const [minimum, maximum] = DATA.line[criterion()][game - 1];
  return { minimum, maximum };
}

// Zona de unos puntos tras «game» partidos: "safe", "danger" o "down".
function zoneOf(game, points) {
  const { minimum, maximum } = lineAt(game);
  if (points >= maximum) return "safe";
  if (game >= FIRST_POSITION_SHOWN && points <= minimum) return "down";
  return "danger";
}

function zoneSentence(game, points) {
  const { minimum, maximum } = lineAt(game);
  const zone = zoneOf(game, points);
  if (zone === "safe") return t("zone_safe", t("pointsText", maximum));
  if (zone === "down") return t("zone_down", t("pointsText", minimum));
  if (game >= FIRST_POSITION_SHOWN) return t("zone_danger", minimum + 1, t("pointsText", maximum - 1));
  return t("zone_danger_early", t("pointsText", maximum - 1));
}

// Partidos jugados de un equipo en orden y sus puntos acumulados.
function teamData(team) {
  const matches = DATA.current.teams[team];
  let runningTotal = 0;
  const cumulative = matches.map(match => { runningTotal += matchPoints(match[4], match[5]); return runningTotal; });
  return { matches, cumulative };
}

// Equipos históricos con una cantidad de puntos entre «low» y «high» tras «game» partidos.
function comparableTeams(game, low, high) {
  return DATA.teamSeasons.filter(row => row[4][game - 1] >= low && row[4][game - 1] <= high);
}

function summarize(rows) {
  const relegated = rows.filter(row => isRelegated(row[2])).length;
  return { total: rows.length, relegated, saved: rows.length - relegated };
}

// Resultado de un partido jugado visto por un equipo: "won", "drawn" o "lost".
const resultOf = (goalsFor, goalsAgainst) => goalsFor > goalsAgainst ? "won" : (goalsFor === goalsAgainst ? "drawn" : "lost");

// Los últimos partidos como fichas G/E/P.
function recentChips(matches) {
  return matches.slice(-RECENT_MATCHES).map(match => {
    const result = resultOf(match[4], match[5]);
    return '<span class="chip ' + result + '">' + t("result_" + result) + "</span>";
  }).join("");
}

function positionOf(team) {
  return DATA.current.table.findIndex(entry => entry.team === team) + 1;
}

function svgElement(name, attributes, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [attribute, value] of Object.entries(attributes)) node.setAttribute(attribute, value);
  if (text !== undefined) node.textContent = text;
  document.getElementById("svg").appendChild(node);
  return node;
}

// Mueve el nombre de cada zona al primer hueco de su lista en el que no tape el rótulo del equipo,
// las alternativas del partido siguiente ni los puntos de su línea. Si en todos choca, se queda el primero.
function placeZoneNames(svg, zoneNames, xOf) {
  const zoneNodes = zoneNames.map(zone => zone.node);
  const obstacles = [...svg.querySelectorAll("text.label, circle")].filter(node => !zoneNodes.includes(node)).map(node => node.getBBox());
  const overlaps = (first, second) => first.x < second.x + second.width && second.x < first.x + first.width &&
                                      first.y < second.y + second.height && second.y < first.y + first.height;
  zoneNames.forEach(zone => {
    const moveTo = position => { zone.node.setAttribute("x", xOf(position.game)); zone.node.setAttribute("y", position.y); };
    const free = zone.positions.find(position => { moveTo(position); const box = zone.node.getBBox(); return !obstacles.some(other => overlaps(box, other)); });
    moveTo(free || zone.positions[0]);
  });
}

// Dibuja el gráfico de zonas con la línea de un equipo. Opciones:
//   team, cumulative (puntos tras cada partido jugado), shownGame (partido destacado),
//   projection (puntos tras los partidos siguientes, en trazo discontinuo; opcional),
//   branches (alternativas para el partido siguiente: [{points, label}]; opcional).
// Devuelve funciones para convertir un evento del puntero en un partido y las zonas sensibles.
function drawZoneChart(options) {
  const svg = document.getElementById("svg");
  const { team, cumulative, shownGame } = options;
  const projection = options.projection || [];
  const branches = options.branches || [];
  const line = DATA.line[criterion()];
  const played = cumulative.length;
  const highest = Math.max(...line.map(item => item[1]), ...cumulative, ...projection, ...branches.map(branch => branch.points));
  const yMax = Math.ceil((highest + 2) / 10) * 10;
  const xOf = game => LEFT + (game - 1) * (WIDTH - LEFT - RIGHT) / (SEASON_GAMES - 1);
  const yOf = points => HEIGHT - BOTTOM - points * (HEIGHT - TOP - BOTTOM) / yMax;
  const lowerBound = game => game >= FIRST_POSITION_SHOWN ? Math.max(0, line[game - 1][0]) : 0;
  const color = teamColor(team);

  svg.setAttribute("viewBox", "0 0 " + WIDTH + " " + HEIGHT);
  svg.textContent = "";
  for (let points = 0; points <= yMax; points += 5) {
    svgElement("line", { x1:LEFT, x2:WIDTH - RIGHT, y1:yOf(points), y2:yOf(points), stroke:points ? "var(--grid)" : "var(--axis)" });
    svgElement("text", { x:LEFT - 8, y:yOf(points) + 4, "text-anchor":"end" }, points);
  }
  for (let game = 1; game <= SEASON_GAMES; game++) if (showTick(game, SEASON_GAMES)) svgElement("text", { x:xOf(game), y:HEIGHT - BOTTOM + 18, "text-anchor":"middle" }, game);
  svgElement("text", { x:(LEFT + WIDTH - RIGHT) / 2, y:HEIGHT - 4, "text-anchor":"middle" }, t("match"));

  // Zonas: segura (por encima del máximo de los descendidos), de peligro y «nadie se ha salvado».
  const games = Array.from({ length: SEASON_GAMES }, (unused, index) => index + 1);
  const topEdge = games.map(game => xOf(game) + " " + yOf(line[game - 1][1]));
  const bottomEdgeReversed = games.slice().reverse().map(game => xOf(game) + " " + yOf(lowerBound(game)));
  svgElement("path", { d:"M" + topEdge.join("L") + "L" + xOf(SEASON_GAMES) + " " + yOf(yMax) + "L" + xOf(1) + " " + yOf(yMax) + "Z",
                       fill:"color-mix(in srgb, var(--maximum-line) 13%, transparent)" });
  svgElement("path", { d:"M" + topEdge.join("L") + "L" + bottomEdgeReversed.join("L") + "Z",
                       fill:"color-mix(in srgb, var(--maximum) 16%, transparent)" });
  const downGames = games.filter(game => game >= FIRST_POSITION_SHOWN && line[game - 1][0] >= 0);
  svgElement("path", { d:"M" + downGames.map(game => xOf(game) + " " + yOf(line[game - 1][0])).join("L") + "L" + xOf(SEASON_GAMES) + " " + yOf(0) + "L" + xOf(downGames[0]) + " " + yOf(0) + "Z",
                       fill:"color-mix(in srgb, var(--minimum-line) 12%, transparent)" });
  svgElement("path", { d:"M" + games.map(game => xOf(game) + " " + yOf(line[game - 1][1])).join("L"), fill:"none", stroke:"var(--maximum-line)", "stroke-width":2 });
  svgElement("path", { d:"M" + downGames.map(game => xOf(game) + " " + yOf(line[game - 1][0])).join("L"), fill:"none", stroke:"var(--minimum-line)", "stroke-width":2, "stroke-dasharray":"7 5" });

  // Los nombres de las zonas se crean aquí, para quedar por debajo de la línea del equipo, y se colocan
  // al final, cuando ya se sabe dónde caen el equipo y sus rótulos. Cada uno prueba varios partidos, en orden.
  // Cada candidato es [partido, altura]. En la zona de peligro la altura es la fracción entre sus dos líneas.
  const dangerY = (game, fraction) => yOf(lowerBound(game) + (line[game - 1][1] - lowerBound(game)) * fraction) + 4;
  const candidates = (games, heights, yAt) => heights.flatMap(height => games.map(game => ({ game, y: yAt(game, height) })));
  const zoneNames = [
    { key: "zone_name_safe", positions: candidates([33, 26, 19, 12, 6, 30, 23, 16], [22, 44, 66, 9], (game, above) => Math.max(TOP + 14, yOf(line[game - 1][1]) - above)) },
    { key: "zone_name_danger", positions: candidates([25, 31, 34, 19, 13], [0.5, 0.75, 0.25, 0.85, 0.15], dangerY) }
  ];
  if (line[29][0] >= 6) zoneNames.push({ key: "zone_name_down", positions: candidates([30, 35, 25, 20], [0.5, 0.25], (game, fraction) => yOf(Math.max(0, line[game - 1][0]) * fraction) + 4) });
  zoneNames.forEach(zone => {
    zone.node = svgElement("text", { x:xOf(zone.positions[0].game), y:zone.positions[0].y, "text-anchor":"middle", class:"label" }, t(zone.key));
  });

  // Línea del equipo, con un borde del color del fondo para separarla de las curvas.
  const teamPath = "M" + cumulative.map((points, index) => xOf(index + 1) + " " + yOf(points)).join("L");
  svgElement("path", { d:teamPath, fill:"none", stroke:"var(--surface)", "stroke-width":7, "stroke-linejoin":"round" });
  svgElement("path", { d:teamPath, fill:"none", stroke:color, "stroke-width":3, "stroke-linejoin":"round" });
  cumulative.forEach((points, index) => svgElement("circle", { cx:xOf(index + 1), cy:yOf(points), r:3.5, fill:color, stroke:"var(--surface)", "stroke-width":2 }));

  // Proyección: trazo discontinuo desde el último partido jugado, con aros en lugar de puntos.
  if (projection.length) {
    const projectedPath = "M" + [cumulative[played - 1], ...projection].map((points, index) => xOf(played + index) + " " + yOf(points)).join("L");
    svgElement("path", { d:projectedPath, fill:"none", stroke:"var(--surface)", "stroke-width":6, "stroke-linejoin":"round" });
    svgElement("path", { d:projectedPath, fill:"none", stroke:color, "stroke-width":2.5, "stroke-dasharray":"6 5", "stroke-linejoin":"round" });
    projection.forEach((points, index) => svgElement("circle", { cx:xOf(played + index + 1), cy:yOf(points), r:3.5, fill:"var(--surface)", stroke:color, "stroke-width":2 }));
  }
  // Alternativas para el partido siguiente (ganar, empatar o perder).
  // Los rótulos se separan al menos «LABEL_GAP» píxeles para que no se pisen cuando los puntos están juntos.
  const LABEL_GAP = 14;
  let previousLabelY = -Infinity;
  branches.slice().sort((first, second) => second.points - first.points).forEach(branch => {
    svgElement("line", { x1:xOf(played), y1:yOf(cumulative[played - 1]), x2:xOf(played + 1), y2:yOf(branch.points), stroke:color, "stroke-width":1.5, "stroke-dasharray":"3 4" });
    svgElement("circle", { cx:xOf(played + 1), cy:yOf(branch.points), r:6, fill:"var(--surface)", stroke:color, "stroke-width":2 });
    const labelY = Math.max(yOf(branch.points) + 4, previousLabelY + LABEL_GAP);
    previousLabelY = labelY;
    svgElement("text", { x:xOf(played + 1) + 12, y:labelY, class:"label" }, branch.label);
  });

  // Partido destacado: línea vertical punteada y punto grande.
  const shownPoints = options.shownPoints !== undefined ? options.shownPoints : cumulative[shownGame - 1];
  svgElement("line", { x1:xOf(shownGame), x2:xOf(shownGame), y1:TOP, y2:HEIGHT - BOTTOM, stroke:"var(--muted)", "stroke-dasharray":"2 4" });
  svgElement("circle", { cx:xOf(shownGame), cy:yOf(shownPoints), r:8, fill:color, stroke:"var(--surface)", "stroke-width":3 });
  const labelX = xOf(shownGame);
  // Con alternativas a la derecha, el nombre va a la izquierda del punto para no pisarlas.
  const labelAnchor = branches.length ? "end" : (labelX < 120 ? "start" : (labelX > WIDTH - 150 ? "end" : "middle"));
  svgElement("text", { x:branches.length ? labelX - 12 : labelX, y:yOf(shownPoints) - (branches.length ? 8 : 16), "text-anchor":labelAnchor, class:"label", style:"font-weight:700" }, team + " " + shownPoints);

  placeZoneNames(svg, zoneNames, xOf);

  const crosshair = svgElement("line", { y1:TOP, y2:HEIGHT - BOTTOM, stroke:"var(--axis)", visibility:"hidden" });
  const hitArea = svgElement("rect", { x:LEFT - 10, y:TOP, width:WIDTH - LEFT - RIGHT + 20, height:HEIGHT - TOP - BOTTOM, fill:"transparent", style:"touch-action:pan-y" });
  const gameAt = event => {
    const box = svg.getBoundingClientRect();
    const scale = box.width / WIDTH;
    const step = (WIDTH - LEFT - RIGHT) / (SEASON_GAMES - 1);
    return Math.max(1, Math.min(SEASON_GAMES, Math.round(((event.clientX - box.left) / scale - LEFT) / step + 1)));
  };
  // Coloca el recuadro de datos junto al partido «game».
  const placeTooltip = (panel, game, html) => {
    const box = svg.getBoundingClientRect();
    const scale = box.width / WIDTH;
    crosshair.setAttribute("x1", xOf(game));
    crosshair.setAttribute("x2", xOf(game));
    crosshair.setAttribute("visibility", "visible");
    panel.innerHTML = html;
    panel.style.display = "block";
    const left = xOf(game) * scale;
    panel.style.left = Math.max(0, Math.min(box.width - panel.offsetWidth, left > box.width / 2 ? left - panel.offsetWidth - 12 : left + 12)) + "px";
    panel.style.top = "12px";
  };
  const hide = panel => { panel.style.display = "none"; crosshair.setAttribute("visibility", "hidden"); };
  return { hitArea, gameAt, placeTooltip, hide };
}

// Leyenda del gráfico de zonas (línea del máximo, línea del mínimo y equipo).
function zoneLegendHtml(team, extra) {
  return '<span><span class="key" style="background:var(--maximum-line)"></span>' + t("legend_max") + "</span>" +
    '<span><span class="key dashed" style="border-top-color:var(--minimum-line)"></span>' + t("legend_min") + "</span>" +
    '<span><span class="key" style="background:' + teamColor(team) + ';height:3px"></span>' + team + "</span>" + (extra || "");
}

// Clasificación de la temporada en curso con los equipos «highlighted» resaltados. Los nombres son botones.
function leagueHtml(highlighted) {
  const table = DATA.current.table;
  const header = [responsive(t("col_position"), "#"), t("col_team"), t("col_played"), t("col_won"), t("col_drawn"), t("col_lost"),
                  t("col_goals_for"), t("col_goals_against"), t("col_goal_difference"), t("col_points_total")];
  return "<h2>" + t("league_title") + '</h2><p class="footnote">' + t("league_note", dateText(DATA.current.lastDate)) + "</p>" +
    '<div class="tabla-ancha"><table class="clasificacion"><tr><th>' + header.join("</th><th>") + "</th></tr>" +
    table.map((entry, index) => {
      const classes = (highlighted.includes(entry.team) ? "propio " : "") + (index >= table.length - 3 ? "descenso" : "");
      const difference = entry.goalsFor - entry.goalsAgainst;
      return '<tr class="' + classes.trim() + '"><td>' + (index + 1) + '</td><td class="equipo"><button type="button" class="boton-equipo" data-team="' + entry.team + '">' + crest(entry.team) + teamName(entry.team) + "</button></td><td>" +
        [entry.played, entry.won, entry.drawn, entry.lost, entry.goalsFor, entry.goalsAgainst, (difference > 0 ? "+" : "") + difference, entry.points].join("</td><td>") + "</td></tr>";
    }).join("") + "</table></div>";
}

// Rellena el desplegable de equipos con los de la temporada en curso y elige el del enlace (#equipo=...).
function fillTeamSelect() {
  if (!DATA.current) return;
  Object.keys(DATA.current.teams).sort((first, second) => first.localeCompare(second, "es"))
    .forEach(team => teamSelect.add(new Option(team, team)));
  const requested = new URLSearchParams(location.hash.slice(1)).get("equipo");
  if (requested && DATA.current.teams[requested]) teamSelect.value = requested;
  // Escudo del equipo elegido, delante del desplegable.
  const holder = document.createElement("span");
  teamSelect.parentNode.insertBefore(holder, teamSelect);
  const showCrest = () => { holder.innerHTML = crest(teamSelect.value, "del-selector"); };
  teamSelect.addEventListener("change", showCrest);
  showCrest();
}

// Fecha larga («sábado, 19 de diciembre de 2026») de una fecha ISO, sin depender de la zona horaria.
function longDateText(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Intl.DateTimeFormat(language, { timeZone: "UTC", weekday: "long", day: "numeric", month: "long", year: "numeric" })
    .format(new Date(Date.UTC(year, month - 1, day)));
}

// Primer partido pendiente de un equipo: [jornada, fecha, hora, local, visitante, exacto] o null.
function nextFixtureOf(team) {
  return DATA.fixtures.find(fixture => fixture[3] === team || fixture[4] === team) || null;
}

// Estadio de cada equipo en la 2026-27, sin nombres publicitarios (tabla de estadios de Wikipedia).
// Hay que revisarlo cada temporada; si falta un equipo, se escribe «(fuera)».
const AWAY_VENUES = {
  "Alavés": "en Mendizorroza",
  "Athletic Club": "en San Mamés",
  "Atlético de Madrid": "en el Metropolitano",
  "Celta de Vigo": "en Balaídos",
  "Deportivo de La Coruña": "en Riazor",
  "Elche": "en el Martínez Valero",
  "Espanyol": "en Cornellà-El Prat",
  "FC Barcelona": "en el Camp Nou",
  "Getafe": "en el Coliseum",
  "Levante": "en el Ciudad de Valencia",
  "Málaga": "en La Rosaleda",
  "Osasuna": "en El Sadar",
  "Racing de Santander": "en El Sardinero",
  "Rayo Vallecano": "en Vallecas",
  "Real Betis": "en La Cartuja",
  "Real Madrid": "en el Bernabéu",
  "Real Sociedad": "en Anoeta",
  "Sevilla": "en el Sánchez-Pizjuán",
  "Valencia": "en Mestalla",
  "Villarreal": "en La Cerámica"
};

function awayVenue(opponent) {
  return AWAY_VENUES[opponent] || "(fuera)";
}

// Cómo se nombra cada equipo dentro de una frase en español (temporada 2026-27).
const SPOKEN_NAMES = {
  "Alavés": "el Alavés",
  "Athletic Club": "el Athletic",
  "Atlético de Madrid": "el Atlético",
  "Celta de Vigo": "el Celta",
  "Deportivo de La Coruña": "el Deportivo",
  "Elche": "el Elche",
  "Espanyol": "el Espanyol",
  "FC Barcelona": "el Barcelona",
  "Getafe": "el Getafe",
  "Levante": "el Levante",
  "Málaga": "el Málaga",
  "Osasuna": "el Osasuna",
  "Racing de Santander": "el Racing",
  "Rayo Vallecano": "el Rayo",
  "Real Betis": "el Betis",
  "Real Madrid": "el Real Madrid",
  "Real Sociedad": "la Real Sociedad",
  "Sevilla": "el Sevilla",
  "Valencia": "el Valencia",
  "Villarreal": "el Villarreal"
};

// «el Betis», para el interior de una frase.
function spokenName(team) {
  return SPOKEN_NAMES[team] || team;
}

// «El Betis», para el principio de una frase.
function sentenceStart(team) {
  const spoken = spokenName(team);
  return spoken.charAt(0).toUpperCase() + spoken.slice(1);
}

// «del Betis», «de la Real Sociedad».
function ofTeam(team) {
  const spoken = spokenName(team);
  return spoken.startsWith("el ") ? "del " + spoken.slice(3) : "de " + spoken;
}
