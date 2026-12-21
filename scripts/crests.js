// Escudos enlazados desde TheSportsDB (no se copian al repositorio). plot_line.py rellena
// __CRESTS__ con data/laliga/crests.csv e inserta este código en todas las páginas con equipos.
const CRESTS = __CRESTS__;
document.head.insertAdjacentHTML("beforeend", "<style>" +
  ".escudo { width:18px; height:18px; object-fit:contain; vertical-align:-4px; margin-right:6px; }" +
  ".escudo.grande { display:block; width:52px; height:52px; margin:0 auto 4px; }" +
  ".escudo.del-selector { width:32px; height:32px; vertical-align:middle; }" +
  "</style>");

// Imagen del escudo de un equipo; cadena vacía si no lo tenemos. Si no carga, desaparece.
function crest(team, className) {
  const address = CRESTS[team];
  if (!address) return "";
  return '<img class="escudo ' + (className || "") + '" src="' + address + (className ? "/small" : "/tiny") +
    '" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">';
}
