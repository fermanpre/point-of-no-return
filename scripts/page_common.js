// Código común de las páginas de seguimiento e historial: idioma, tema y cabecera.
// Cada página define antes su constante TEXT ({es: {...}, en: {...}}) y una función render()
// que dibuja el contenido; al final de su script llama a initPage().
const HEADER_TEXT = {
  es: {
    title: "La línea de no retorno",
    breadcrumb: "Primera División, de 1997-98 a hoy",
    nav_main: "Principal", nav_track: "Seguimiento", nav_next: "Próximo partido", nav_pred: "Predictor", nav_hist: "Historial",
    nav_min: "Punto de no retorno", nav_max: "Punto de máximo retorno",
    theme_button: "Claro / oscuro"
  },
  en: {
    title: "The point of no return",
    breadcrumb: "Primera División, from 1997-98 to date",
    nav_main: "Main", nav_track: "Tracker", nav_next: "Next match", nav_pred: "Predictor", nav_hist: "History",
    nav_min: "Point of no return", nav_max: "Point of maximum return",
    theme_button: "Light / Dark"
  }
};
Object.keys(HEADER_TEXT).forEach(code => Object.assign(TEXT[code], HEADER_TEXT[code]));

let language = "es";
const t = (key, ...args) => {
  const value = TEXT[language][key];
  return typeof value === "function" ? value(...args) : value;
};

// Ordinal de un puesto: «14.º» en español y «14th» en inglés.
function ordinal(position) {
  if (language === "es") return position + ".º";
  const lastTwo = position % 100;
  if (lastTwo >= 11 && lastTwo <= 13) return position + "th";
  const suffix = { 1: "st", 2: "nd", 3: "rd" }[position % 10] || "th";
  return position + suffix;
}

// Un decimal con coma en español y con punto en inglés.
function decimalText(value, digits) {
  const text = value.toFixed(digits);
  return language === "es" ? text.replace(".", ",") : text;
}

// 2026-12-14 → 14/12/2026
function dateText(isoDate) {
  return isoDate.split("-").reverse().join("/");
}

function applyLanguage(newLanguage) {
  language = newLanguage;
  document.documentElement.setAttribute("lang", language);
  document.documentElement.setAttribute("data-lang", language);
  document.title = t("doc_title");
  document.querySelectorAll("[data-i18n]").forEach(node => { node.textContent = t(node.getAttribute("data-i18n")); });
  document.querySelectorAll("[data-i18n-aria]").forEach(node => { node.setAttribute("aria-label", t(node.getAttribute("data-i18n-aria"))); });
  document.querySelectorAll(".opcion-idioma").forEach(button => {
    button.classList.toggle("activa", button.getAttribute("data-lang-opcion") === language);
  });
  render();
}

function initPage() {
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
  const browserIsSpanish = (navigator.language || "es").toLowerCase().startsWith("es");
  applyLanguage(savedLanguage === "es" || savedLanguage === "en" ? savedLanguage : (browserIsSpanish ? "es" : "en"));
}
