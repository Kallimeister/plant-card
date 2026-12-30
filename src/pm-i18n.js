// pm-i18n.js (v2.0.0) – Deutsch/Englisch, Sprache aus dem HA-Profil
import LANGUAGES from "../languages.json";

// All texts live in /languages.json (one block per language).
const STR = Object.fromEntries(Object.entries(LANGUAGES).map(([lang, block]) => [lang, block.card || {}]));

// Language order: current HA profile language → HA's localStorage key → browser → "en".
// Resolved on every call, because "hass" may not exist yet when the module loads.
function _supported(raw) {
  // HA stores the value JSON-encoded ("\"de\""), so quotes are removed.
  const lang = String(raw || "").replace(/"/g, "").toLowerCase().split("-")[0];
  return STR[lang] ? lang : null;
}

function _resolveLanguage() {
  try {
    const hass = document.querySelector("home-assistant")?.hass;
    const lang = _supported(hass?.locale?.language || hass?.language);
    if (lang) return lang;
  } catch (_) { /* no document */ }
  try {
    const lang = _supported(localStorage.getItem("selectedLanguage"));
    if (lang) return lang;
  } catch (_) { /* localStorage unavailable */ }
  try {
    const lang = _supported(navigator.language);
    if (lang) return lang;
  } catch (_) { /* navigator unavailable */ }
  return "en";
}

export function t(key) {
  return STR[_resolveLanguage()]?.[key] ?? STR.en[key] ?? key;
}
