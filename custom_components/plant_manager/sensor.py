# custom_components/plant_manager/sensor.py
from __future__ import annotations
from typing import Any, Dict

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.util import slugify

from .const import DOMAIN, ID_VERSION, KEYS, SENSOR_KINDS, SUBENTRY_PLANT
from .storage import make_uid


async def async_setup_entry(
    hass: HomeAssistant, entry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    profiles = hass.data[DOMAIN]["profiles"]["profiles"]
    for plant in entry.subentries.values():
        if plant.subentry_type != SUBENTRY_PLANT:
            continue
        limits = profiles.get(plant.data.get("species"), {})
        async_add_entities(
            [
                PlantValue(hass, entry.entry_id, plant.unique_id, plant.data, kind, limits)
                for kind in SENSOR_KINDS
            ],
            config_subentry_id=plant.subentry_id,
        )


class PlantValue(SensorEntity):
    """One entity per metric of a virtual plant. Computes per-sensor chevrons."""

    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT  # Langzeitstatistik
    _attr_has_entity_name = True  # Anzeigename = Pflanze + übersetzter Messwert

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        plant_id: str,
        plant: Dict[str, Any],
        kind: str,
        limits: Dict[str, Any],
    ):
        self.hass = hass
        self._entry_id = entry_id
        self._plant_id = plant_id
        self._plant = plant
        self._kind = kind

        # Species thresholds for this metric (may be empty)
        self._limits = limits.get(kind) or {}

        # --- global battery_warn fallback (from merged DB meta) ---
        if kind == "battery" and not self._limits:
            try:
                warn = float(self.hass.data[DOMAIN]["profiles"].get("meta", {}).get("battery_warn"))
            except (TypeError, ValueError):
                warn = None
            if warn is not None:
                # Interpret: warn below 'warn', OK up to 100%
                self._limits = {"min": warn, "max": 100.0}
        # ----------------------------------------------------------

        meta = KEYS[kind]
        self._attr_unique_id = make_uid(entry_id, plant_id, kind, ID_VERSION)
        self._attr_translation_key = kind
        # entity_id sprachunabhängig halten: Karte und Blueprint erkennen *_moisture usw.
        self.entity_id = f"sensor.{slugify(plant['name'])}_{kind}"
        self._attr_icon = meta["icon"]

        self._attr_device_class = SensorDeviceClass(meta["device_class"])
        self._attr_native_unit_of_measurement = meta["unit"]

        # Source mapping (entity_id of a real sensor), may be None
        self._src = (plant.get("sources") or {}).get(kind)

        # Attributes exposed to the frontend/card
        self._attr_extra_state_attributes = {
            "species": plant.get("species"),
            "image_path": plant.get("image_path"),
            "location_note": plant.get("location_note"),
            "limits": self._limits,         # min/max used for chevrons (or low1/low2/high1/high2)
            "chevron_level": 0,             # -2..+2
            "source_entity": self._src,     # for debugging / linking
        }

        # Virtual device groups all plant metrics under one device
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}:{plant_id}")},
            name=plant.get("name"),
            manufacturer="Plant Manager",
            model="Virtual Plant",
        )

    async def async_added_to_hass(self) -> None:
        # Initial state
        self._update_from_source()

        # Live updates when the real source changes
        if self._src:
            @callback
            def _cb(event) -> None:
                # Wir hören ohnehin nur auf self._src – direkt updaten
                self._update_from_source()

            self.async_on_remove(
                async_track_state_change_event(
                    self.hass,
                    [self._src],   # nur dieses Entity
                    _cb            # echtes Event-Objekt; kein Dict mehr!
                )
            )

    # Read/convert the source value, compute chevron level, publish state
    @callback
    def _update_from_source(self) -> None:
        val = None
        st = None

        if self._src:
            st = self.hass.states.get(self._src)
            if st and st.state not in ("unknown", "unavailable", None):
                try:
                    val = float(st.state)
                except ValueError:
                    try:
                        val = float(st.attributes.get("value"))
                    except Exception:
                        val = None

        # Write numeric state
        self._attr_native_value = val

        # Compute chevron level — single calculation, result written directly.
        level = chevron(val, self._limits)

        # Update attributes atomically
        self._attr_extra_state_attributes = {
            **self._attr_extra_state_attributes,
            "chevron_level": level,
            "source_entity": self._src,
        }

        # Push state
        self.async_write_ha_state()


def chevron(v, limits):
    if v is None or not limits:
        return 0

    lo1 = limits.get("low1");  lo2 = limits.get("low2")
    hi1 = limits.get("high1"); hi2 = limits.get("high2")
    lo  = limits.get("min");   hi  = limits.get("max")

    # 1) Explicit thresholds (if present)
    if any(x is not None for x in (lo1, lo2, hi1, hi2)):
        if lo2 is not None and v < lo2: return -2
        if lo1 is not None and v < lo1: return -1
        if hi2 is not None and v > hi2: return  2
        if hi1 is not None and v > hi1: return  1
        return 0

    # 2) Back-compat: 20% heuristic around min/max
    if lo is None or hi is None:
        return 0
    if v < lo:
        return -2 if v < lo * 0.8 else -1
    if v > hi:
        return  2 if v > hi * 1.2 else  1
    return 0
