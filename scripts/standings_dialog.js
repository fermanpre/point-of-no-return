// Clasificación propia: al pulsar un equipo en un recuadro de datos se abre un diálogo con la
// clasificación completa de esa temporada tras esa jornada oficial. Código compartido por las
// tres páginas (plot_line.py lo inserta donde pone __STANDINGS_JS__).
//
// Necesita de la página: DATA.standings, DATA.trajectories.jornada, la variable «language»,
// la función «flagged» y la función «hideTooltips».
const STANDINGS_TEXT = {
  es: {
    title: (matchday, season) => "Clasificación tras la jornada " + matchday + " · " + season,
    position: "Pos.", team: "Equipo", played: "PJ", points: "Pts", goals_for: "GF", goals_against: "GC", difference: "DG",
    won: "G", drawn: "E", lost: "P", form: "Últimos 5", form_of: team => "Últimos 5 partidos: " + team,
    form_note: "Racha por orden de jornada, del más antiguo (izquierda) al más reciente. Pulsa un equipo para ver sus partidos.",
    matchday_short: "J",
    previous: "Jornada anterior", next: "Jornada siguiente", close: "Cerrar",
    counted: "Sin jornada oficial: la «jornada N» es la tabla con cada equipo tras su N-ésimo partido.",
    cut: (seventeenth, eighteenth) => "El 17.º tiene " + seventeenth + " puntos y el 18.º, " + eighteenth + ".",
    provisional: "Orden provisional a mitad de temporada: entre equipos empatados a puntos se aplican los enfrentamientos directos solo si ya han jugado ida y vuelta; si no, decide la diferencia de goles. «PJ» cuenta los partidos de las jornadas hasta la elegida, así que un partido aplazado no suma hasta su jornada.",
    final: "Clasificación final, con los ajustes oficiales de puntos.",
    admin: "‡ 2014-15: la referencia del 18.º es el Eibar, que acabó en puesto de descenso en el campo, aunque quien bajó fue el Elche, por decisión administrativa.",
    promotion: "† 1997-98 y 1998-99: el 17.º podía descender por promoción y el 18.º salvarse; no lo hemos tenido en cuenta (descendidos = los tres últimos).",
    hint_mouse: "Clic para fijar el recuadro; luego, pulsa un equipo para ver su clasificación.",
    hint_touch: "Pulsa un equipo para ver su clasificación de esa jornada."
  },
  en: {
    title: (matchday, season) => "Standings after matchday " + matchday + " · " + season,
    position: "Pos", team: "Team", played: "MP", points: "Pts", goals_for: "GF", goals_against: "GA", difference: "GD",
    won: "W", drawn: "D", lost: "L", form: "Last 5", form_of: team => "Last 5 matches: " + team,
    form_note: "Form in matchday order, oldest on the left. Press a team to see its matches.",
    matchday_short: "MD",
    previous: "Previous matchday", next: "Next matchday", close: "Close",
    counted: "No official matchdays: “matchday N” is the table with every team after its Nth match.",
    cut: (seventeenth, eighteenth) => "17th place has " + seventeenth + " points and 18th, " + eighteenth + ".",
    provisional: "Provisional order mid-season: among teams level on points, head-to-head results count only if all of them have already played home and away; otherwise goal difference decides. “MP” counts the matches of the matchdays up to the chosen one, so a postponed match is not added until its own matchday.",
    final: "Final standings, with the official points adjustments.",
    admin: "‡ 2014-15: the 18th-placed reference is Eibar, which finished in the relegation places on the pitch, although Elche was the team sent down by administrative decision.",
    promotion: "† 1997-98 and 1998-99: the 17th could go down via play-off and the 18th survive; we have not taken that into account (relegated = the bottom three).",
    hint_mouse: "Click to pin the panel; then press a team to see its standings.",
    hint_touch: "Press a team to see its standings on that matchday."
  }
};
const standingsText = (key, ...args) => {
  const value = STANDINGS_TEXT[language][key];
  return typeof value === "function" ? value(...args) : value;
};

// Nombre de equipo clicable (si hay jornada oficial y clasificación de esa temporada); si no, texto plano.
function teamLink(name, matchday) {
  const season = name.slice(-7);
  if (!matchday || !DATA.standings || !DATA.standings[season]) return flagged(name);
  return '<a href="#" class="team-link" data-team="' + name + '" data-matchday="' + matchday + '">' + flagged(name) + "</a>";
}

// Añade al pie del recuadro la indicación de que los nombres se pueden pulsar.
function addLinkHint(panel, pointerType) {
  if (!panel.querySelector(".team-link")) return;
  const key = pointerType === "mouse" && !panel.classList.contains("pinned") ? "hint_mouse" : "hint_touch";
  panel.insertAdjacentHTML("beforeend", '<span class="tipnote">' + standingsText(key) + "</span>");
}

// Conecta una zona sensible con su recuadro: con el ratón el recuadro sigue al cursor y un clic
// lo fija (para poder pulsar un equipo); con el dedo se queda al tocar.
function wireTooltip(hitArea, panel, show) {
  const render = event => { show(event); addLinkHint(panel, event.pointerType); };
  hitArea.addEventListener("pointermove", event => {
    if (!panel.classList.contains("pinned")) render(event);
  });
  hitArea.addEventListener("pointerdown", event => {
    const isMouse = event.pointerType === "mouse";
    panel.classList.toggle("touch", !isMouse);
    if (isMouse) panel.classList.add("pinned");
    render(event);
  });
  hitArea.addEventListener("pointerleave", event => {
    if (event.pointerType === "mouse" && !panel.classList.contains("pinned")) hideTooltips();
  });
}

// Partidos de cada equipo que cuentan tras la jornada dada, en orden de jornada.
function resultsByTeam(data, matchday) {
  const results = data.teams.map(() => []);
  data.matches.forEach(([home, away, homeGoals, awayGoals, homeMatchday, awayMatchday]) => {
    const match = { home, away, homeGoals, awayGoals };
    if (homeMatchday <= matchday) {
      results[home].push({ ...match, matchday: homeMatchday, outcome: homeGoals > awayGoals ? "won" : homeGoals === awayGoals ? "drawn" : "lost" });
    }
    if (awayMatchday <= matchday) {
      results[away].push({ ...match, matchday: awayMatchday, outcome: awayGoals > homeGoals ? "won" : homeGoals === awayGoals ? "drawn" : "lost" });
    }
  });
  results.forEach(list => list.sort((first, second) => first.matchday - second.matchday));
  return results;
}

const scoreText = (data, match) => data.teams[match.home] + " " + match.homeGoals + "-" + match.awayGoals + " " + data.teams[match.away];
const resultChip = (data, match) => '<span class="result ' + match.outcome + '" title="' + standingsText("matchday_short") + match.matchday +
  ": " + scoreText(data, match) + '">' + standingsText(match.outcome) + "</span>";

let standingsDialog = null;
let standingsState = null;

function ensureStandingsDialog() {
  if (standingsDialog) return;
  standingsDialog = document.createElement("dialog");
  standingsDialog.className = "standings";
  standingsDialog.addEventListener("click", event => {
    if (event.target === standingsDialog) standingsDialog.close();
  });
  // Pulsar una fila cambia el equipo cuyos últimos partidos se detallan debajo de la tabla.
  standingsDialog.addEventListener("click", event => {
    const row = event.target.closest("tr[data-team]");
    if (!row) return;
    standingsState.team = row.getAttribute("data-team");
    renderStandings();
  });
  standingsDialog.addEventListener("click", event => {
    const button = event.target.closest("button[data-step]");
    if (!button) return;
    const step = Number(button.getAttribute("data-step"));
    if (step === 0) { standingsDialog.close(); return; }
    const next = standingsState.matchday + step;
    if (next >= 1 && next <= DATA.standings[standingsState.season].order.length) { standingsState.matchday = next; renderStandings(); }
  });
  document.body.appendChild(standingsDialog);
}

function renderStandings() {
  const { season, matchday, team } = standingsState;
  const data = DATA.standings[season];
  const order = data.order[matchday - 1];
  const pointsOf = teamIndex => DATA.trajectories.jornada[data.teams[teamIndex] + " " + season].points[matchday - 1];
  const firstDown = 18;
  const results = resultsByTeam(data, matchday);
  const rows = order.map((teamIndex, index) => {
    const name = data.teams[teamIndex];
    const goalsFor = data.goalsFor[teamIndex][matchday - 1];
    const goalsAgainst = data.goalsAgainst[teamIndex][matchday - 1];
    const difference = goalsFor - goalsAgainst;
    const classes = (name === team ? "selected " : "") + (index + 1 >= firstDown ? "relegation " : "") + (index + 1 === firstDown ? "cut" : "");
    const count = outcome => results[teamIndex].filter(match => match.outcome === outcome).length;
    return '<tr class="' + classes + '" data-team="' + name + '"><td>' + (index + 1) + '</td><td class="equipo"><button type="button">' + crest(name) + teamName(name) + "</button></td>" +
      '<td class="opcional">' + data.played[teamIndex][matchday - 1] + "</td><td><b>" + pointsOf(teamIndex) + "</b></td>" +
      "<td>" + count("won") + "</td><td>" + count("drawn") + "</td><td>" + count("lost") + "</td>" +
      '<td class="opcional">' + goalsFor + '</td><td class="opcional">' + goalsAgainst + "</td><td>" +
      (difference > 0 ? "+" : "") + difference + '</td><td class="racha">' +
      results[teamIndex].slice(-5).map(match => resultChip(data, match)).join("") + "</td></tr>";
  });
  const seventeenth = pointsOf(order[firstDown - 2]);
  const eighteenth = pointsOf(order[firstDown - 1]);
  const counted = ["1988-89", "1989-90", "1990-91"].includes(season) ? "<p class=\"footnote\">" + standingsText("counted") + "</p>" : "";
  const promotion = ["1997-98", "1998-99"].includes(season) ? "<p class=\"footnote\">" + standingsText("promotion") + "</p>" : "";
  const administrative = season === "2014-15" && data.teams && /Eibar/.test(data.teams.join()) ? "<p class=\"footnote\">" + standingsText("admin") + "</p>" : "";
  const chosen = data.teams.indexOf(team);
  const recent = chosen < 0 ? "" : '<h4>' + standingsText("form_of", team) + '</h4><ul class="ultimos">' +
    results[chosen].slice(-5).reverse().map(match => "<li>" + resultChip(data, match) + " <span>" +
      standingsText("matchday_short") + match.matchday + "</span> " + scoreText(data, match) + "</li>").join("") + "</ul>";
  const headings = ["position", "team", "played", "points", "won", "drawn", "lost", "goals_for", "goals_against", "difference", "form"];
  const optional = ["played", "goals_for", "goals_against"];
  standingsDialog.innerHTML =
    '<div class="standings-head"><h3>' + standingsText("title", matchday, season) + "</h3>" +
    '<span class="standings-buttons">' +
    '<button type="button" data-step="-1" aria-label="' + standingsText("previous") + '"' + (matchday === 1 ? " disabled" : "") + ">‹</button>" +
    '<button type="button" data-step="1" aria-label="' + standingsText("next") + '"' + (matchday === data.order.length ? " disabled" : "") + ">›</button>" +
    '<button type="button" data-step="0" aria-label="' + standingsText("close") + '">✕</button></span></div>' +
    '<table class="clasificacion"><tr>' + headings.map(key => "<th" + (optional.includes(key) ? ' class="opcional"' : "") + ">" + standingsText(key) + "</th>").join("") + "</tr>" +
    rows.join("") + "</table>" + '<p class="footnote">' + standingsText("form_note") + "</p>" + recent +
    '<p class="footnote">' + standingsText("cut", seventeenth, eighteenth) + " " + standingsText(matchday === 38 ? "final" : "provisional") + "</p>" + promotion + administrative + counted;
}

function openStandings(team, matchday) {
  ensureStandingsDialog();
  standingsState = { season: team.slice(-7), matchday, team: team.slice(0, -8) };
  renderStandings();
  if (!standingsDialog.open) standingsDialog.showModal();
}

// Al cambiar de idioma con el diálogo abierto se vuelve a dibujar en el idioma nuevo.
function refreshStandingsLanguage() {
  if (standingsDialog && standingsDialog.open) renderStandings();
}

document.addEventListener("click", event => {
  const link = event.target.closest("a.team-link");
  if (!link) return;
  event.preventDefault();
  openStandings(link.getAttribute("data-team"), Number(link.getAttribute("data-matchday")));
});
document.addEventListener("keydown", event => { if (event.key === "Escape") hideTooltips(); });
