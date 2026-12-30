"""Sensorgeräte finden, die schon in Home Assistant sind, und neue Pflanzen vorschlagen."""
from __future__ import annotations

from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, discovery_flow, entity_registry as er

from .const import DOMAIN, SUBENTRY_PLANT

NEEDED = {"moisture", "conductivity"}


@callback
def assigned_sources(hass: HomeAssistant) -> set[str]:
    """Alle Entitäten, die schon Quelle einer Pflanze sind."""
    return {
        source
        for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        for plant in entry.subentries.values()
        if plant.subentry_type == SUBENTRY_PLANT
        for source in (plant.data.get("sources") or {}).values()
        if source
    }


@callback
def async_scan(hass: HomeAssistant) -> None:
    """Freie Pflanzensensoren vorschlagen, überholte Vorschläge zurückziehen."""
    if not hass.config_entries.async_loaded_entries(DOMAIN):
        return
    classes: dict[str, set[str]] = {}
    entities: dict[str, set[str]] = {}
    for ent in er.async_get(hass).entities.values():
        if ent.domain != "sensor" or ent.disabled_by or not ent.device_id or ent.platform == DOMAIN:
            continue
        entities.setdefault(ent.device_id, set()).add(ent.entity_id)
        classes.setdefault(ent.device_id, set()).add(ent.device_class or ent.original_device_class or "")

    used = assigned_sources(hass)
    free = {
        device_id for device_id, found in classes.items()
        if NEEDED <= found and not entities[device_id] & used
    }
    for flow in hass.config_entries.flow.async_progress_by_handler(DOMAIN):
        if (
            flow["context"].get("source") == SOURCE_INTEGRATION_DISCOVERY
            and flow["context"].get("unique_id") not in free
        ):
            hass.config_entries.flow.async_abort(flow["flow_id"])

    dev_reg = dr.async_get(hass)
    for device_id in free:
        if (device := dev_reg.async_get(device_id)) is None or device.disabled_by:
            continue
        discovery_flow.async_create_flow(
            hass, DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data={"device_id": device_id},
        )
