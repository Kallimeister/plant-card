from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from types import MappingProxyType

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState, ConfigSubentry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.start import async_at_started
from homeassistant.loader import async_get_integration

from .const import DOMAIN, SUBENTRY_PLANT
from .discovery import async_scan
from .pictures import PictureStore
from .storage import custom_db_path, load_and_merge_profiles, plant_store

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Die Dashboard-Karte liegt der Integration bei und wird automatisch geladen
STATIC_URL = f"/{DOMAIN}"
STATIC_DIR = Path(__file__).parent / "www"


async def async_setup(hass: HomeAssistant, config) -> bool:
    # Statische Pfade lassen sich nicht entfernen, daher hier und nur einmal pro Start
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(STATIC_DIR), False)]
    )
    # Version in der URL, damit Browser nach einem Update die neue Datei laden
    integration = await async_get_integration(hass, DOMAIN)
    scan = Debouncer(
        hass, _LOGGER, cooldown=5, immediate=False, function=callback(lambda: async_scan(hass))
    )
    pictures = PictureStore(hass)
    await pictures.async_load()
    hass.data[DOMAIN] = {
        "pictures": pictures,
        "card_url": f"{STATIC_URL}/plant-card.js?v={integration.version}",
        "scan": scan,
        "reloading": set(),
    }

    @callback
    def _registry_updated(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        if old_id := event.data.get("old_entity_id"):
            _follow_rename(hass, old_id, event.data["entity_id"])
        if hass.is_running:
            scan.async_schedule_call()

    hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _registry_updated)
    async_at_started(hass, callback(lambda _: scan.async_schedule_call()))
    return True


@callback
def _follow_rename(hass: HomeAssistant, old_id: str, new_id: str) -> None:
    """Quellen der Pflanzen anpassen, wenn eine Entität umbenannt wurde."""
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        for plant in list(entry.subentries.values()):
            sources = plant.data.get("sources") or {}
            if old_id in sources.values():
                hass.config_entries.async_update_subentry(
                    entry, plant,
                    data={
                        **plant.data,
                        "sources": {k: new_id if v == old_id else v for k, v in sources.items()},
                    },
                )
                _LOGGER.info("Source of plant '%s' renamed: %s -> %s", plant.title, old_id, new_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await _load_profiles(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_on_update))
    add_extra_js_url(hass, hass.data[DOMAIN]["card_url"])
    await hass.data[DOMAIN]["pictures"].async_cleanup()
    if hass.is_running:
        hass.data[DOMAIN]["scan"].async_schedule_call()
    return True


async def _on_update(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Nach Änderungen neu laden, mehrere kurz nacheinander nur einmal."""
    reloading = hass.data[DOMAIN]["reloading"]
    if entry.entry_id in reloading:
        return
    reloading.add(entry.entry_id)
    try:
        await asyncio.sleep(0.5)
    finally:
        reloading.discard(entry.entry_id)
    if hass.config_entries.async_get_entry(entry.entry_id):
        await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    # Karte und Artenprofile werden von allen Einträgen gemeinsam genutzt
    if ok and not any(
        other.state is ConfigEntryState.LOADED
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ):
        remove_extra_js_url(hass, hass.data[DOMAIN]["card_url"])
        hass.data[DOMAIN].pop("profiles", None)
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await plant_store(hass, entry.entry_id).async_remove()
    if DOMAIN in hass.data:
        await hass.data[DOMAIN]["pictures"].async_cleanup()


async def _load_profiles(hass: HomeAssistant, entry: ConfigEntry) -> None:
    path = custom_db_path(hass, entry.options)
    merged, problems = await hass.async_add_executor_job(load_and_merge_profiles, path)
    hass.data[DOMAIN]["profiles"] = merged
    if problems:
        _LOGGER.warning("Skipped invalid species in %s: %s", path, ", ".join(problems))
        ir.async_create_issue(
            hass, DOMAIN, "custom_profiles_invalid",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="custom_profiles_invalid",
            translation_placeholders={"path": str(path), "problems": ", ".join(problems)},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, "custom_profiles_invalid")


# --- Umzug von 0.2.3: jede Pflanze wird ein eigener Untereintrag ---
async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        # Die alte Datei bleibt liegen, damit ein Weg zurück möglich ist
        stored = await plant_store(hass, entry.entry_id).async_load() or {}
        plants = stored.get("plants") or {}
        known = {sub.unique_id: sub for sub in entry.subentries.values()}
        for plant_id, plant in plants.items():
            if plant_id not in known:
                known[plant_id] = ConfigSubentry(
                    data=MappingProxyType(dict(plant)),
                    subentry_type=SUBENTRY_PLANT,
                    title=plant.get("name") or plant_id,
                    unique_id=plant_id,
                )
                hass.config_entries.async_add_subentry(entry, known[plant_id])
            _move_plant(hass, entry, plant_id, known[plant_id].subentry_id)
        hass.config_entries.async_update_entry(entry, minor_version=2)
        _LOGGER.info("Moved %d plants of '%s' to their own entries", len(plants), entry.title)
    return True


@callback
def _move_plant(hass: HomeAssistant, entry: ConfigEntry, plant_id: str, subentry_id: str) -> None:
    """Entitäten und Gerät dem Untereintrag zuordnen, IDs und Einstellungen bleiben gleich."""
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    key = f"{entry.entry_id}:{plant_id}"
    device = next(
        (d for d in dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
         if (DOMAIN, key) in d.identifiers),
        None,
    )
    # Erst die Entitäten: Sonst löscht Home Assistant sie beim Umzug des Geräts
    for ent in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if ent.unique_id.startswith(f"{key}:"):
            ent_reg.async_update_entity(ent.entity_id, config_subentry_id=subentry_id)
    if device:
        dev_reg.async_update_device(device.id, new_config_subentry_id=subentry_id)


# --- „Gerät löschen“ entfernt die Pflanze samt Entitäten ---
async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device: dr.DeviceEntry
) -> bool:
    for plant in entry.subentries.values():
        if (DOMAIN, f"{entry.entry_id}:{plant.unique_id}") in device.identifiers:
            hass.config_entries.async_remove_subentry(entry, plant.subentry_id)
            break
    return True
