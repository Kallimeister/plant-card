from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util.file import write_utf8_file_atomic

from .const import CONF_DB_PATH, DOMAIN, SENSOR_KINDS

STORE_VERSION = 1
LIMIT_KEYS = ("low1", "low2", "high1", "high2", "min", "max")


class CustomDbError(HomeAssistantError):
    """Die Datei mit eigenen Arten ist nicht lesbar."""


def custom_db_path(hass: HomeAssistant, options) -> Path:
    return Path(options.get(CONF_DB_PATH) or hass.config.path(DOMAIN, "custom_profiles.json"))


def _load_custom(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise CustomDbError(str(err)) from err
    if not isinstance(data, dict):
        raise CustomDbError("no JSON object")
    return data


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _valid_profile(profile: Any) -> bool:
    """Leere Messwerte und leere Grenzen sind erlaubt, Text statt Zahl nicht."""
    if not isinstance(profile, dict):
        return False
    for kind in SENSOR_KINDS:
        limits = profile.get(kind)
        if limits is None:
            continue
        if not isinstance(limits, dict):
            return False
        if any(limits.get(k) is not None and not _is_number(limits[k]) for k in LIMIT_KEYS):
            return False
    return True


def load_and_merge_profiles(custom_path: Path) -> tuple[dict[str, Any], list[str]]:
    """Mitgelieferte und eigene Arten zusammenführen, die eigenen haben Vorrang.

    Fehlerhafte eigene Arten werden ausgelassen und als Problem gemeldet.
    """
    base = json.loads(
        resources.files(__package__).joinpath("data/base_profiles.json").read_text(encoding="utf-8")
    )
    problems: list[str] = []
    try:
        custom = _load_custom(custom_path)
    except CustomDbError as err:
        custom = {}
        problems.append(str(err))

    own = custom.get("profiles") or {}
    if not isinstance(own, dict):
        problems.append("profiles")
        own = {}
    profiles = dict(base["profiles"])
    for species, profile in own.items():
        if _valid_profile(profile):
            profiles[species] = profile
        else:
            problems.append(species)

    meta = dict(base.get("meta", {}))
    if isinstance(custom.get("meta"), dict):
        meta.update(custom["meta"])
    return {"profiles": profiles, "meta": meta}, problems


def add_or_update_species(custom_path: Path, species: str, profile: dict[str, Any]) -> None:
    """Eine Art in der Datei mit eigenen Arten anlegen oder ändern.

    Ist die Datei nicht lesbar, bleibt sie unverändert (CustomDbError).
    """
    data = _load_custom(custom_path)
    if not isinstance(data.get("profiles"), dict):
        if data.get("profiles"):
            raise CustomDbError("profiles")
        data["profiles"] = {}
    data["profiles"][species] = profile
    custom_path.parent.mkdir(parents=True, exist_ok=True)
    write_utf8_file_atomic(str(custom_path), json.dumps(data, ensure_ascii=False, indent=2))


def plant_store(hass: HomeAssistant, entry_id: str) -> Store:
    """Ablage der Pflanzen bis Version 0.2.3, wird nur noch für den Umzug gelesen."""
    return Store(hass, STORE_VERSION, f"{DOMAIN}/{entry_id}_plants.json")


def make_uid(entry_id: str, plant_id: str, kind: str, id_version: int) -> str:
    return f"{entry_id}:{plant_id}:{kind}:v{id_version}"
