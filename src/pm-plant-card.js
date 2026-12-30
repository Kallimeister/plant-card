// pm-plant-card.js (v2.0.0)
import { PMPlantCard } from "./pm-card-base.js";
import { PMPlantCardEditor } from "./pm-card-editor.js";

const VERSION = "2.0.0";
if (!window.__PM_PLANT_CARD_VER || window.__PM_PLANT_CARD_VER !== VERSION) {
  window.__PM_PLANT_CARD_VER = VERSION;
  // einmalige Version in Konsole
  // eslint-disable-next-line no-console
  console.info(
    `%cPlant Manager Card %c${VERSION}`,
    "color:#5c6bc0;font-weight:700", "color:#8e99f3"
  );
}

// Guarded, so a second copy of the card (e.g. /local/ and HACS) does not break loading
if (!customElements.get("pm-plant-card")) customElements.define("pm-plant-card", PMPlantCard);
if (!customElements.get("pm-plant-card-editor")) customElements.define("pm-plant-card-editor", PMPlantCardEditor);

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "pm-plant-card")) {
  window.customCards.push({
    type: "pm-plant-card",
    name: "Plant Manager Card",
    description:
      "Display virtual plants (moisture/temp/light/conductivity/battery) with optional auto-derive.",
    preview: true,
    icon: "mdi:sprout",
  });
}
