// pm-card-base.js (v2.0.0)
// - show_title: Kartentitel separat ein-/ausblendbar
// - icon_colors: pro-Icon-Farbe aus Config verwenden
// - FIX: Header-Title sicher quoten (")
import { t } from "./pm-i18n.js";

const ICONS = {
  moisture: "mdi:water-percent",
  temp: "mdi:thermometer",
  light: "mdi:white-balance-sunny",
  conduct: "mdi:leaf",
  battery: "mdi:battery",
};

if (!window.__PM_PLANT_BASE_LOGGED) {
  window.__PM_PLANT_BASE_LOGGED = true;
  // eslint-disable-next-line no-console
  console.info("%cpm-plant-card base v2.0.0", "color:#0b93ff;font-weight:700");
}

function fmt(hass, v, frac = 0) {
  const n = Number(v);
  if (!Number.isFinite(n)) return null;
  const loc = hass?.locale?.language || navigator.language || "en-US";
  try { return new Intl.NumberFormat(loc, { maximumFractionDigits: frac }).format(n); }
  catch { return String(n); }
}
function unitOf(hass, eid, fb) {
  return hass?.states?.[eid]?.attributes?.unit_of_measurement ?? fb ?? "";
}
function deriveFromBase(hass, base) {
  if (!base) return {};
  const SUF = {
    moisture: ["_moisture", "_soil_moisture", "_feuchte"],
    temp: ["_temp", "_temperature"],
    light: ["_light", "_illuminance", "_lux"],
    conduct: ["_conduct", "_conductivity", "_ec"],
    battery: ["_battery", "_batt", "_akku"],
  };
  let prefix = base;
  for (const arr of Object.values(SUF)) {
    for (const s of arr) {
      if (base.endsWith(s)) { prefix = base.slice(0, -s.length); break; }
    }
  }
  const out = {};
  for (const [k, arr] of Object.entries(SUF)) {
    for (const sfx of arr) {
      const id = `${prefix}${sfx}`;
      if (hass?.states?.[id]) { out[k] = id; break; }
    }
  }
  if (!out.moisture && hass?.states?.[base]) out.moisture = base;
  return out;
}

// Chevron-Level aus Entity-Attributen lesen (chevron_level: -2..2)
function chevronInfo(hass, eid) {
  const lvl = Number(hass?.states?.[eid]?.attributes?.chevron_level);
  if (!Number.isFinite(lvl) || lvl === 0) return null;
  const dir = lvl > 0 ? "up" : "down";
  const abs = Math.min(2, Math.abs(lvl));
  const icon =
    abs === 2
      ? (dir === "up" ? "mdi:chevron-double-up" : "mdi:chevron-double-down")
      : (dir === "up" ? "mdi:chevron-up" : "mdi:chevron-down");
  return { dir, level: abs, icon };
}

const HTML_CHARS = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => HTML_CHARS[c]);
// Quotes, brackets, spaces and backslashes would end the url('…') in the style.
const cssUrl = (v) => String(v).replace(/["'()\\\s]/g, (c) => `%${c.charCodeAt(0).toString(16).padStart(2, "0")}`);

// A picture uploaded in the integration always wins, so replacing it there is enough.
// Otherwise the picture set in the card, then the one of the plant.
function pictureOf(plant, fromPlant) {
  if (fromPlant?.startsWith("/api/image/serve/")) return fromPlant;
  return plant.image || (fromPlant || "").replace(/^\/config\/www\//, "/local/");
}

export class PMPlantCard extends HTMLElement {
  static getConfigElement() { return document.createElement("pm-plant-card-editor"); }
  static getStubConfig() {
    return {
      title: "Plants",
      show_title: true,
      show_header: true,
      show_images: true,
      hide_empty: true,
      show_location: true,
      show_species: false,
      icon_colors: {},
      plants: [{ entity: "" }]
    };
  }

  constructor() { super(); this._config = undefined; this._hass = undefined; }

  setConfig(cfg) {
    this._config = {
      title: cfg?.title ?? "Plants",
      show_title: cfg?.show_title !== false,
      show_header: cfg?.show_header !== false,
      show_images: cfg?.show_images !== false,
      hide_empty: !!cfg?.hide_empty,
      show_location: cfg?.show_location !== false,
      show_species: !!cfg?.show_species,
      icon_colors: cfg?.icon_colors || {},
      plants: Array.isArray(cfg?.plants) ? cfg.plants : [],
    };
    this._render();
  }
  set hass(hass) { this._hass = hass; this._render(); }
  getCardSize() { return Math.max(1, (this._config?.plants?.length || 1)); }

  _iconColor(key) {
    return esc((this._config.icon_colors && this._config.icon_colors[key]) || "var(--primary-color)");
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const rows = [];
    for (const p of this._config.plants) {
      const base = (p.entity || "").trim();
      const auto = deriveFromBase(this._hass, base);
      const ids = {
        moisture: p.moisture || auto.moisture,
        temp:     p.temp     || auto.temp,
        light:    p.light    || auto.light,
        conduct:  p.conduct  || auto.conduct,
        battery:  p.battery  || auto.battery,
      };
      const known = Object.values(ids).filter(Boolean);
      if (this._config.hide_empty && known.length === 0) continue;

      const firstE = known.find(e => !!e);
      const stFirst = firstE ? this._hass.states[firstE] : undefined;

      const name = p.name || (base ? base.split(".").pop() : t("plant"));
      const img  = pictureOf(p, known.map((e) => this._hass.states[e]?.attributes?.image_path).find(Boolean));
      const loc  = p.location || "";
      const species = p.species || stFirst?.attributes?.species || "";

      const mkCell = (eid, unitFallback, frac = 0) => {
        const st = eid && this._hass.states[eid];
        const num = st ? fmt(this._hass, st.state, frac) : null;
        const unit = eid ? unitOf(this._hass, eid, unitFallback) : unitFallback;
        return `
          <div class="val" data-entity="${esc(eid)}">
            <div class="num">${esc(num ?? "—")}</div>
            <div class="unit">${esc(unit)}</div>
          </div>`;
      };

      const mkChev = (eid) => {
        const info = eid && chevronInfo(this._hass, eid);
        if (!info) return `<div class="chev-cell"></div>`;
        const lvlCls = info.level === 2 ? "chev--lvl2" : "chev--lvl1";
        const dirCls = info.dir === "up" ? "chev--up" : "chev--down";
        return `<div class="chev-cell"><ha-icon class="chev ${lvlCls} ${dirCls}" icon="${esc(info.icon)}"></ha-icon></div>`;
      };

      rows.push(`
        <div class="plant">
          <div class="title-row">
            <div class="title-block">
              <div class="name">${esc(name)}</div>
              ${this._config.show_species && species ? `<div class="species">${esc(species)}</div>` : ``}
            </div>
            ${this._config.show_location && loc ? `<div class="loc">${esc(loc)}</div>` : ``}
          </div>
          <div class="row2 ${this._config.show_images !== false ? "with-thumb" : "no-thumb"}">
            ${this._config.show_images !== false ? `<div class="thumb ${img ? "" : "thumb--empty"}" ${img ? `style="background-image:url('${esc(cssUrl(img))}')" data-image="${esc(img)}"` : ""}></div>` : ``}
            <div class="metrics">
              <div class="icons5">
                <div class="ico"><ha-icon style="color:${this._iconColor("moisture")}" icon="${ICONS.moisture}"></ha-icon></div>
                <div class="ico"><ha-icon style="color:${this._iconColor("temp")}"     icon="${ICONS.temp}"></ha-icon></div>
                <div class="ico"><ha-icon style="color:${this._iconColor("light")}"    icon="${ICONS.light}"></ha-icon></div>
                <div class="ico"><ha-icon style="color:${this._iconColor("conduct")}"  icon="${ICONS.conduct}"></ha-icon></div>
                <div class="ico"><ha-icon style="color:${this._iconColor("battery")}"  icon="${ICONS.battery}"></ha-icon></div>
              </div>
              <div class="vals5">
                ${mkCell(ids.moisture, "%")}
                ${mkCell(ids.temp,     "°C", 1)}
                ${mkCell(ids.light,    "lx")}
                ${mkCell(ids.conduct,  "µS/cm")}
                ${mkCell(ids.battery,  "%")}
              </div>
              <div class="chevs5">
                ${mkChev(ids.moisture)}
                ${mkChev(ids.temp)}
                ${mkChev(ids.light)}
                ${mkChev(ids.conduct)}
                ${mkChev(ids.battery)}
              </div>
            </div>
          </div>
        </div>`);
    }

    const style = `
      <style>
        :host { --thumb-size: 84px; }
        .wrap { padding: 6px 10px 10px; color: var(--primary-text-color); }
        .hdr5 { display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:0 8px; text-align:center; font-weight:600; opacity:.85; margin-bottom:2px; }
        .icons5 { display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:2px 8px; text-align:center; }
        .icons5 ha-icon { --mdc-icon-size:22px; } /* Farbe pro Icon inline */
        .plant { padding:8px 0; border-bottom:1px solid var(--divider-color,#e0e0e0); }
        .plant:last-child { border-bottom:0; }
        .title-row { display:flex; align-items:flex-start; gap:8px; margin-bottom:4px; }
        .title-block { display:flex; flex-direction:column; gap:2px; }
        .title-row .name { font-weight:600; }
        .species { font-size:.9em; color: var(--secondary-text-color); opacity:.9; }
        .title-row .loc { margin-left:auto; font-size:.9em; color: var(--secondary-text-color); opacity:.9; }
        .row2.with-thumb { display:grid; grid-template-columns: var(--thumb-size) 1fr; gap: 8px; align-items: stretch; }
        .row2.no-thumb { display:block; }
        .thumb { width: var(--thumb-size); height: var(--thumb-size); border-radius: 8px; background-size: cover; background-position: center; background-color: transparent; }
        .thumb.thumb--empty { background: none; }
        .vals5 { display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:2px 8px; text-align:center; }
        .val { display:flex; flex-direction:column; align-items:center; gap:2px; cursor: pointer; }
        .val .num { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
        .val .unit { font-size:.85em; color: var(--secondary-text-color); opacity:.9; line-height:1; }

        /* Chevron-Zeile */
        .chevs5 { display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:0 8px; text-align:center; margin-top:1px; }
        .chev-cell { min-height: 18px; display:flex; align-items:center; justify-content:center; }
        .chev { --mdc-icon-size:18px; }
        .chev--lvl1 { color: var(--warning-color, #ffa000); }
        .chev--lvl2 { color: var(--error-color, #ff5252); }
      </style>`;

    const headerBlock = this._config.show_header !== false ? `
      <div class="hdr5">
        <div>${t("hdr_moisture")}</div>
        <div>${t("hdr_temp")}</div>
        <div>${t("hdr_light")}</div>
        <div>${t("hdr_conduct")}</div>
        <div>${t("hdr_battery")}</div>
      </div>
      <div class="icons5" style="margin-bottom:4px;">
        <div class="ico"><ha-icon style="color:${this._iconColor("moisture")}" icon="${ICONS.moisture}"></ha-icon></div>
        <div class="ico"><ha-icon style="color:${this._iconColor("temp")}"     icon="${ICONS.temp}"></ha-icon></div>
        <div class="ico"><ha-icon style="color:${this._iconColor("light")}"    icon="${ICONS.light}"></ha-icon></div>
        <div class="ico"><ha-icon style="color:${this._iconColor("conduct")}"  icon="${ICONS.conduct}"></ha-icon></div>
        <div class="ico"><ha-icon style="color:${this._iconColor("battery")}"  icon="${ICONS.battery}"></ha-icon></div>
      </div>` : ``;

    const headerAttr = (this._config.show_title !== false) ? `header="${esc(this._config.title || "Plants")}"` : ``;

    this.shadowRoot.innerHTML = `
      ${style}
      <ha-card ${headerAttr}>
        <div class="wrap" id="wrap">
          ${headerBlock}
          ${rows.join("")}
        </div>
      </ha-card>`;

    this.shadowRoot.getElementById("wrap")?.addEventListener("click", (ev) => {
      const el = ev.composedPath().find((n) => n?.classList?.contains?.("val"));
      if (!el) return;
      const eid = el.getAttribute("data-entity");
      if (!eid) return;
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: eid } }));
    }, { passive: true });
  }
}
