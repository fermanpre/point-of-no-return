// Escudos enlazados desde TheSportsDB (no se copian al repositorio). plot_line.py rellena
// __CRESTS__ con data/laliga/crests.csv e inserta este código en todas las páginas con equipos.
const CRESTS = __CRESTS__;
document.head.insertAdjacentHTML("beforeend", "<style>" +
  ".escudo { width:18px; height:18px; object-fit:contain; vertical-align:-4px; margin-right:6px; }" +
  ".escudo.grande { display:block; width:52px; height:52px; margin:0 auto 4px; }" +
  ".escudo.del-selector { width:32px; height:32px; vertical-align:middle; }" +
  // Clasificaciones en el móvil: nombre corto, en una línea, y columnas más juntas.
  ".solo-estrecho { display:none; }" +
  "td.equipo, .boton-equipo { white-space:nowrap; }" +
  "@media (max-width:600px) {" +
  " .solo-ancho { display:none; }" +
  " .solo-estrecho { display:inline; }" +
  " table.clasificacion th, table.clasificacion td, dialog table.clasificacion th, dialog table.clasificacion td { padding-left:2px; padding-right:4px; font-size:13px; }" +
  " table.clasificacion .escudo { width:16px; height:16px; margin-right:4px; }" +
  "}" +
  "</style>");

// Nombres para las pantallas estrechas; los equipos que no están aquí ya son cortos.
const SHORT_NAMES = {
  "Athletic Club": "Athletic", "Atlético de Madrid": "Atlético", "Celta de Vigo": "Celta",
  "Deportivo de La Coruña": "Deportivo", "FC Barcelona": "Barcelona", "Gimnàstic de Tarragona": "Nàstic",
  "Racing de Santander": "Racing", "Rayo Vallecano": "Rayo", "Real Betis": "Betis", "Real Madrid": "R. Madrid",
  "Real Murcia": "Murcia", "Real Oviedo": "Oviedo", "Real Sociedad": "R. Sociedad", "Real Valladolid": "Valladolid",
  "Real Zaragoza": "Zaragoza", "Recreativo de Huelva": "Recreativo", "Sporting de Gijón": "Sporting"
};

// Texto que cambia según el ancho de la pantalla.
function responsive(long, short) {
  return '<span class="solo-ancho">' + long + '</span><span class="solo-estrecho">' + short + "</span>";
}

function teamName(team) {
  return SHORT_NAMES[team] ? responsive(team, SHORT_NAMES[team]) : team;
}

// Imagen del escudo de un equipo; cadena vacía si no lo tenemos. Si no carga, desaparece.
function crest(team, className) {
  const address = CRESTS[team];
  if (!address) return "";
  return '<img class="escudo ' + (className || "") + '" src="' + address + (className ? "/small" : "/tiny") +
    '" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">';
}
