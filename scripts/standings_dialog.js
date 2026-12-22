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
    previous: "Jornada anterior", next: "Jornada siguiente", close: "Cerrar",
    cut_two: (last, first) => "El 18.º tiene " + last + " puntos y el 19.º, " + first + " (ese año bajaron dos).",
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
    previous: "Previous matchday", next: "Next matchday", close: "Close",
    cut_two: (last, first) => "18th place has " + last + " points and 19th, " + first + " (only two went down that season).",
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

let standingsDialog = null;
let standingsState = null;

function ensureStandingsDialog() {
  if (standingsDialog) return;
  standingsDialog = document.createElement("dialog");
  standingsDialog.className = "standings";
  standingsDialog.addEventListener("click", event => {
    if (event.target === standingsDialog) standingsDialog.close();
  });
  standingsDialog.addEventListener("click", event => {
    const button = event.target.closest("button[data-step]");
    if (!button) return;
    const step = Number(button.getAttribute("data-step"));
    if (step === 0) { standingsDialog.close(); return; }
    const next = standingsState.matchday + step;
    if (next >= 1 && next <= 38) { standingsState.matchday = next; renderStandings(); }
  });
  document.body.appendChild(standingsDialog);
}

function renderStandings() {
  const { season, matchday, team } = standingsState;
  const data = DATA.standings[season];
  const order = data.order[matchday - 1];
  const pointsOf = teamIndex => DATA.trajectories.jornada[data.teams[teamIndex] + " " + season].points[matchday - 1];
  // En 1990-91 (Inglaterra) solo bajaron dos; en 1988-91 no hay jornada oficial.
  const firstDown = season === "1990-91" ? 19 : 18;
  const rows = order.map((teamIndex, index) => {
    const name = data.teams[teamIndex];
    const goalsFor = data.goalsFor[teamIndex][matchday - 1];
    const goalsAgainst = data.goalsAgainst[teamIndex][matchday - 1];
    const difference = goalsFor - goalsAgainst;
    const classes = (name === team ? "selected " : "") + (index + 1 >= firstDown ? "relegation " : "") + (index + 1 === firstDown ? "cut" : "");
    return '<tr class="' + classes + '"><td>' + (index + 1) + '</td><td class="equipo">' + crest(name) + teamName(name) + "</td><td>" + data.played[teamIndex][matchday - 1] +
      "</td><td><b>" + pointsOf(teamIndex) + "</b></td><td>" + goalsFor + "</td><td>" + goalsAgainst + "</td><td>" +
      (difference > 0 ? "+" : "") + difference + "</td></tr>";
  });
  const seventeenth = pointsOf(order[firstDown - 2]);
  const eighteenth = pointsOf(order[firstDown - 1]);
  const counted = ["1988-89", "1989-90", "1990-91"].includes(season) ? "<p class=\"footnote\">" + standingsText("counted") + "</p>" : "";
  const promotion = ["1997-98", "1998-99"].includes(season) ? "<p class=\"footnote\">" + standingsText("promotion") + "</p>" : "";
  const administrative = season === "2014-15" && data.teams && /Eibar/.test(data.teams.join()) ? "<p class=\"footnote\">" + standingsText("admin") + "</p>" : "";
  standingsDialog.innerHTML =
    '<div class="standings-head"><h3>' + standingsText("title", matchday, season) + "</h3>" +
    '<span class="standings-buttons">' +
    '<button type="button" data-step="-1" aria-label="' + standingsText("previous") + '"' + (matchday === 1 ? " disabled" : "") + ">‹</button>" +
    '<button type="button" data-step="1" aria-label="' + standingsText("next") + '"' + (matchday === 38 ? " disabled" : "") + ">›</button>" +
    '<button type="button" data-step="0" aria-label="' + standingsText("close") + '">✕</button></span></div>' +
    '<table class="clasificacion"><tr><th>' + [standingsText("position"), standingsText("team"), standingsText("played"), standingsText("points"),
      standingsText("goals_for"), standingsText("goals_against"), standingsText("difference")].join("</th><th>") + "</th></tr>" +
    rows.join("") + "</table>" +
    '<p class="footnote">' + standingsText(firstDown === 19 ? "cut_two" : "cut", seventeenth, eighteenth) + " " + standingsText(matchday === 38 ? "final" : "provisional") + "</p>" + promotion + administrative + counted;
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
