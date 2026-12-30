from __future__ import annotations

from pathlib import Path
from types import MappingProxyType
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow as HAConfigFlow,
    ConfigFlowResult,
    ConfigSubentry,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
    selector,
)
from homeassistant.util import slugify

from . import pictures, plantbook
from .const import (
    CONF_DB_PATH,
    CONF_IMAGE_DIR,
    CONF_PLANTBOOK_ID,
    CONF_PLANTBOOK_SECRET,
    DOMAIN,
    SENSOR_KINDS,
    SUBENTRY_PLANT,
)
from .storage import CustomDbError, add_or_update_species, custom_db_path, load_and_merge_profiles

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")
SOURCE_DOMAINS = ["sensor", "number", "input_number"]

# Messwert -> Geräteklassen (beste zuerst) und Namensteile, falls die Klasse fehlt
SOURCE_HINTS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "battery": (("battery",), ("battery", "batterie", "akku")),
    "moisture": (("moisture", "humidity"), ("moisture", "soil", "boden", "feuchte", "feuchtigkeit")),
    "conduct": (("conductivity",), ("conduct", "leitf")),
    "temp": (("temperature",), ("temp",)),
    "light": (("illuminance",), ("illuminance", "light", "licht", "lux", "beleuchtung")),
}


# ---------- Vorschläge aus einem Sensorgerät ----------
def _pick_source(hass: HomeAssistant, device_id: str, kind: str) -> str | None:
    classes, names = SOURCE_HINTS[kind]
    best, best_score = None, 0
    for ent in er.async_entries_for_device(er.async_get(hass), device_id):
        if ent.domain not in SOURCE_DOMAINS:
            continue
        device_class = ent.device_class or ent.original_device_class
        if device_class in classes:
            score = 100 - classes.index(device_class)
        elif not device_class and any(n in (ent.original_name or ent.entity_id).lower() for n in names):
            score = 50
        else:
            continue
        if score > best_score:
            best, best_score = ent.entity_id, score
    return best


def _suggest_from_device(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    device = dr.async_get(hass).async_get(device_id)
    if not device:
        return {}
    area = ar.async_get(hass).async_get_area(device.area_id) if device.area_id else None
    return {
        "name": device.name_by_user or device.name or "",
        "location_note": area.name if area else "",
        "sources": {kind: _pick_source(hass, device_id, kind) for kind in SENSOR_KINDS},
    }


# ---------- Auswahlfelder ----------
def _scan_images(base_dir: str) -> list[selector.SelectOptionDict]:
    base = Path(base_dir)
    if not base.is_dir():
        return []
    files = [p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES]
    return [
        selector.SelectOptionDict(value=str(p), label=str(p.relative_to(base)))
        for p in sorted(files, key=lambda p: str(p).lower())
    ]


def _search_select(options: list, custom: bool = True) -> selector.SelectSelector:
    """Auswahl mit Suchfeld: Das zeigt Home Assistant nur, wenn eigene Eingaben erlaubt sind."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options, mode=selector.SelectSelectorMode.DROPDOWN, custom_value=custom
        )
    )


def _entity_select(device_class: str | None = None) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain=SOURCE_DOMAINS)
    if device_class:
        config["device_class"] = device_class
    return selector.EntitySelector(config)


# ---------- Pflanzenformular, gemeinsam für Anlegen, Bearbeiten und Vorschläge ----------
class PlantFormMixin:
    """Fragt eine Pflanze ab und holt unbekannte Arten bei Open Plantbook."""

    hass: HomeAssistant
    _defaults: dict[str, Any]
    _input: dict[str, Any]
    _found: dict[str, str]
    _placeholders: dict[str, str] | None = None
    _upload_label: str | None = None  # steht im Formular für das hochgeladene Bild

    def _target_entry(self, user_input: dict[str, Any]) -> ConfigEntry:
        raise NotImplementedError

    def _extra_fields(self) -> dict[Any, Any]:
        return {}

    async def _async_save_plant(self, plant: dict[str, Any]):
        raise NotImplementedError

    async def async_step_plant(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        placeholders = dict(self._placeholders or {})
        if user_input is not None:
            self._input = user_input
            species = (user_input.get("species") or "").strip()
            if not user_input["name"].strip():
                errors["name"] = "name_required"
            elif not species:
                errors["species"] = "species_required"
            elif species in await self._async_species() or species == self._defaults.get("species"):
                if await self._async_take_upload(errors):
                    return await self._async_finish(species)
            elif not plantbook.credentials(self.hass):
                errors["species"] = "species_unknown"
            else:
                try:
                    self._found = await plantbook.async_search(self.hass, species)
                except plantbook.PlantbookError as err:
                    errors["base"] = str(err)
                else:
                    if not self._found:
                        errors["species"] = "species_not_found"
                    elif await self._async_take_upload(errors):
                        return await self.async_step_plantbook()

        plant = self._defaults
        sources = plant.get("sources") or {}
        entry = self._target_entry(user_input or {})
        images = await self.hass.async_add_executor_job(
            _scan_images,
            entry.options.get(CONF_IMAGE_DIR) or self.hass.config.path("www", "plant-pictures"),
        )

        picture = plant.get("image_path")
        if pictures.is_uploaded(picture):
            # Die Auswahl zeigt den Wert statt der Beschriftung, daher ein lesbarer Platzhalter
            picture = self._upload_label = f"Upload: {plant['name']}"
            images.insert(0, selector.SelectOptionDict(value=picture, label=picture))

        fields: dict[Any, Any] = {
            **self._extra_fields(),
            vol.Required("name"): str,
            # Nicht als Pflichtfeld: Sonst wählt Home Assistant die erste Art der Liste vor
            vol.Optional("species"): _search_select(sorted(await self._async_species(), key=str.lower)),
            vol.Optional("image_upload"): selector.FileSelector(
                selector.FileSelectorConfig(accept=pictures.ACCEPT)
            ),
            vol.Optional("image_path"): _search_select(images),
            vol.Optional("location_note"): str,
            vol.Optional("src_moisture"): _entity_select(),
            vol.Optional("src_conduct"): _entity_select(),
            vol.Optional("src_temp"): _entity_select("temperature"),
            vol.Optional("src_light"): _entity_select("illuminance"),
            vol.Optional("src_battery"): _entity_select("battery"),
        }
        suggested = user_input or {
            "name": plant.get("name"),
            "species": plant.get("species"),
            "image_path": picture,
            "location_note": plant.get("location_note"),
            **{f"src_{kind}": sources.get(kind) for kind in SENSOR_KINDS},
        }
        return self.async_show_form(
            step_id="plant",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), suggested),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_plantbook(self, user_input: dict[str, Any] | None = None):
        """Treffer von Open Plantbook zur Auswahl, Grenzwerte werden übernommen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if (pid := user_input.get("pid")) not in self._found:
                errors["pid"] = "species_not_found" if pid else "species_required"
            else:
                try:
                    species, profile = await plantbook.async_profile(self.hass, pid)
                    path = custom_db_path(self.hass, self._target_entry(self._input).options)
                    await self.hass.async_add_executor_job(add_or_update_species, path, species, profile)
                except plantbook.PlantbookError as err:
                    errors["base"] = str(err)
                except CustomDbError:
                    errors["base"] = "custom_db_unreadable"
                else:
                    return await self._async_finish(species)

        options = [
            selector.SelectOptionDict(value=pid, label=name)
            for pid, name in sorted(self._found.items(), key=lambda item: item[1].lower())
        ]
        return self.async_show_form(
            step_id="plantbook",
            data_schema=vol.Schema({vol.Optional("pid"): _search_select(options)}),
            errors=errors,
            description_placeholders={
                "count": str(len(options)),
                "search": self._input["species"],
                "url": "https://open.plantbook.io",
            },
        )

    async def _async_species(self) -> dict[str, Any]:
        if profiles := self.hass.data.get(DOMAIN, {}).get("profiles"):
            return profiles["profiles"]
        path = custom_db_path(self.hass, self._target_entry({}).options)
        merged, _ = await self.hass.async_add_executor_job(load_and_merge_profiles, path)
        return merged["profiles"]

    async def _async_take_upload(self, errors: dict[str, str]) -> bool:
        """Hochgeladenes Bild ablegen. Es hat Vorrang vor der Auswahl."""
        if file_id := self._input.get("image_upload"):
            try:
                path = await self.hass.data[DOMAIN]["pictures"].async_add(file_id, self._input["name"])
            except pictures.PictureError:
                errors["image_upload"] = "picture_invalid"
                return False
            self._input = {**self._input, "image_path": path}
        return True

    async def _async_finish(self, species: str):
        data = self._input
        picture = (data.get("image_path") or "").strip()
        if picture and picture == self._upload_label:
            picture = self._defaults["image_path"]
        return await self._async_save_plant({
            "name": data["name"].strip(),
            "species": species,
            "image_path": picture,
            "location_note": (data.get("location_note") or "").strip(),
            "sources": {kind: data.get(f"src_{kind}") for kind in SENSOR_KINDS},
        })


def _new_plant_id(entry: ConfigEntry, name: str) -> str:
    used = {sub.unique_id for sub in entry.subentries.values()}
    base = plant_id = slugify(name) or "plant"
    number = 2
    while plant_id in used:
        plant_id = f"{base}-{number}"
        number += 1
    return plant_id


# ---------- Pflanze anlegen und bearbeiten ----------
class PlantSubentryFlow(PlantFormMixin, ConfigSubentryFlow):
    def _target_entry(self, user_input: dict[str, Any]) -> ConfigEntry:
        return self.hass.config_entries.async_get_known_entry(self.handler[0])

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if user_input is not None:
            device_id = user_input.get("source_device")
            self._defaults = _suggest_from_device(self.hass, device_id) if device_id else {}
            return await self.async_step_plant()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Optional("source_device"): selector.DeviceSelector(
                    selector.DeviceSelectorConfig(
                        entity=[selector.EntityFilterSelectorConfig(domain="sensor")]
                    )
                ),
            }),
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        self._defaults = dict(self._get_reconfigure_subentry().data)
        return await self.async_step_plant()

    async def _async_save_plant(self, plant: dict[str, Any]) -> SubentryFlowResult:
        entry = self._target_entry({})
        if self.source == "reconfigure":
            return self.async_update_and_abort(
                entry, self._get_reconfigure_subentry(), title=plant["name"], data=plant
            )
        return self.async_create_entry(
            title=plant["name"], data=plant, unique_id=_new_plant_id(entry, plant["name"])
        )


# ---------- Integration einrichten, Vorschläge annehmen ----------
class ConfigFlow(PlantFormMixin, HAConfigFlow, domain=DOMAIN):
    VERSION = 1
    MINOR_VERSION = 2  # 2: jede Pflanze ist ein eigener Untereintrag

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_create_entry(title="Plant Manager", data={})

    async def async_step_integration_discovery(self, discovery_info: dict[str, Any]) -> ConfigFlowResult:
        device_id = discovery_info["device_id"]
        await self.async_set_unique_id(device_id)
        self._abort_if_unique_id_configured()
        self._defaults = _suggest_from_device(self.hass, device_id)
        if not self._defaults or not self._entries():
            return self.async_abort(reason="no_device")
        self._placeholders = {"name": self._defaults["name"]}
        self.context["title_placeholders"] = self._placeholders
        return await self.async_step_plant()

    def _entries(self) -> list[ConfigEntry]:
        """Geladene Einträge, der allgemeine zuerst."""
        return sorted(
            self.hass.config_entries.async_loaded_entries(DOMAIN),
            key=lambda entry: entry.title != "Plant Manager",
        )

    def _target_entry(self, user_input: dict[str, Any]) -> ConfigEntry:
        entries = self._entries()
        return next((e for e in entries if e.entry_id == user_input.get("entry")), entries[0])

    def _extra_fields(self) -> dict[Any, Any]:
        entries = self._entries()
        if len(entries) < 2:
            return {}
        return {
            vol.Required("entry", default=entries[0].entry_id): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[selector.SelectOptionDict(value=e.entry_id, label=e.title) for e in entries],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )
        }

    async def _async_save_plant(self, plant: dict[str, Any]) -> ConfigFlowResult:
        entry = self._target_entry(self._input)
        self.hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                data=MappingProxyType(plant),
                subentry_type=SUBENTRY_PLANT,
                title=plant["name"],
                unique_id=_new_plant_id(entry, plant["name"]),
            ),
        )
        return self.async_abort(reason="plant_added", description_placeholders={"name": plant["name"]})

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_PLANT: PlantSubentryFlow}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return OptionsFlowHandler()


# ---------- Einstellungen und eigene Arten ----------
class OptionsFlowHandler(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["settings", "add_species"])

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = self.config_entry.options
        errors: dict[str, str] = {}
        if user_input is not None:
            client_id = (user_input.get(CONF_PLANTBOOK_ID) or "").strip()
            secret = (user_input.get(CONF_PLANTBOOK_SECRET) or "").strip()
            if client_id or secret:
                try:
                    await plantbook.async_token(self.hass, client_id, secret)
                except plantbook.PlantbookError as err:
                    errors["base"] = str(err)
            if not errors:
                return self.async_create_entry(data={
                    CONF_DB_PATH: user_input[CONF_DB_PATH].strip(),
                    CONF_IMAGE_DIR: user_input[CONF_IMAGE_DIR].strip(),
                    CONF_PLANTBOOK_ID: client_id,
                    CONF_PLANTBOOK_SECRET: secret,
                })

        schema = vol.Schema({
            vol.Required(CONF_DB_PATH, default=str(custom_db_path(self.hass, options))): str,
            vol.Required(
                CONF_IMAGE_DIR,
                default=options.get(CONF_IMAGE_DIR) or self.hass.config.path("www", "plant-pictures"),
            ): str,
            vol.Optional(CONF_PLANTBOOK_ID): str,
            vol.Optional(CONF_PLANTBOOK_SECRET): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
        })
        return self.async_show_form(
            step_id="settings",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or dict(options)),
            errors=errors,
            description_placeholders={"url": "https://open.plantbook.io"},
        )

    async def async_step_add_species(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Grenzwerte einer Art: low1/high1 = Warnung, low2/high2 = kritisch."""
        errors: dict[str, str] = {}
        kinds = [kind for kind in SENSOR_KINDS if kind != "battery"]
        levels = ("low1", "low2", "high1", "high2")
        if user_input is not None:
            if not (species := user_input["species"].strip()):
                errors["species"] = "species_required"
            else:
                profile: dict[str, Any] = {}
                for kind in kinds:
                    limits = {
                        level: user_input[f"{kind}_{level}"]
                        for level in levels
                        if user_input.get(f"{kind}_{level}") is not None
                    }
                    if "low1" in limits:
                        limits["min"] = limits["low1"]
                    if "high1" in limits:
                        limits["max"] = limits["high1"]
                    profile[kind] = limits
                try:
                    await self.hass.async_add_executor_job(
                        add_or_update_species,
                        custom_db_path(self.hass, self.config_entry.options), species, profile,
                    )
                except CustomDbError:
                    errors["base"] = "custom_db_unreadable"
                else:
                    # Die Arten gelten für alle Einträge
                    for entry in self.hass.config_entries.async_loaded_entries(DOMAIN):
                        self.hass.config_entries.async_schedule_reload(entry.entry_id)
                    return self.async_create_entry(data=dict(self.config_entry.options))

        schema = vol.Schema({
            vol.Required("species"): str,
            **{
                vol.Optional(f"{kind}_{level}"): vol.Coerce(float)
                for kind in kinds
                for level in levels
            },
        })
        return self.async_show_form(
            step_id="add_species",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
        )
