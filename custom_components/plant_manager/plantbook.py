"""Abfrage von Open Plantbook (https://open.plantbook.io) mit dem Zugang des Nutzers."""
from __future__ import annotations

from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_PLANTBOOK_ID, CONF_PLANTBOOK_SECRET, DOMAIN

BASE_URL = "https://open.plantbook.io/api/v1"
SOURCE_NAME = "Open Plantbook"
# Messwert im Plant Manager -> Feld bei Open Plantbook
FIELDS = {"moisture": "soil_moist", "conduct": "soil_ec", "temp": "temp", "light": "light_lux"}


class PlantbookError(HomeAssistantError):
    """Der Text ist der Schlüssel der Fehlermeldung im Formular."""


def credentials(hass: HomeAssistant) -> tuple[str, str] | None:
    """Zugangsdaten aus dem ersten Eintrag, in dem sie hinterlegt sind."""
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        if (cid := entry.options.get(CONF_PLANTBOOK_ID)) and (
            secret := entry.options.get(CONF_PLANTBOOK_SECRET)
        ):
            return cid, secret
    return None


async def _request(hass: HomeAssistant, method: str, path: str, **kwargs) -> dict[str, Any]:
    try:
        async with async_get_clientsession(hass).request(
            method, f"{BASE_URL}{path}", timeout=ClientTimeout(total=20), **kwargs
        ) as response:
            if response.status == 429:
                raise PlantbookError("plantbook_rate_limit")
            if response.status in (400, 401, 403):
                raise PlantbookError("plantbook_auth")
            response.raise_for_status()
            data = await response.json()
    except (ClientError, TimeoutError, ValueError) as err:
        raise PlantbookError("plantbook_unreachable") from err
    if not isinstance(data, dict):
        raise PlantbookError("plantbook_unreachable")
    return data


async def async_token(hass: HomeAssistant, client_id: str, secret: str) -> str:
    data = await _request(
        hass, "POST", "/token/",
        data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": secret},
    )
    if not (token := data.get("access_token")):
        raise PlantbookError("plantbook_auth")
    return token


async def _get(hass: HomeAssistant, path: str, **params) -> dict[str, Any]:
    if not (creds := credentials(hass)):
        raise PlantbookError("plantbook_auth")
    token = await async_token(hass, *creds)
    return await _request(
        hass, "GET", path, params=params, headers={"Authorization": f"Bearer {token}"}
    )


async def async_search(hass: HomeAssistant, text: str) -> dict[str, str]:
    """Arten zum Suchtext: Kennung -> lateinischer Name."""
    data = await _get(hass, "/plant/search", alias=text, limit=200)
    return {
        item["pid"]: item.get("display_pid") or item["pid"]
        for item in data.get("results") or []
        if item.get("pid")
    }


async def async_profile(hass: HomeAssistant, pid: str) -> tuple[str, dict[str, Any]]:
    """Lateinischer Name und Grenzwerte einer Art, mit Quellenangabe."""
    data = await _get(hass, f"/plant/detail/{quote(pid, safe='')}/")
    profile: dict[str, Any] = {
        kind: {
            side: float(data[f"{side}_{field}"])
            for side in ("min", "max")
            if data.get(f"{side}_{field}") is not None
        }
        for kind, field in FIELDS.items()
    }
    profile["source"] = {"name": SOURCE_NAME, "url": "https://open.plantbook.io", "id": pid}
    return data.get("display_pid") or pid, profile
