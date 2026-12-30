"""Hochgeladene Bilder: Ablage in der Bild-Ablage von Home Assistant (image_upload).

Dort liegen auch die Bilder von Personen und Bereichen. Gelöscht werden nur Bilder,
die über den Pflanzendialog hochgeladen wurden, nie Dateien des Nutzers.
"""
from __future__ import annotations

from io import BytesIO

from aiohttp.web_request import FileField
from multidict import CIMultiDict, CIMultiDictProxy
from PIL import Image, ImageOps

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.components.image_upload import DOMAIN as IMAGE_DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.collection import ItemNotFound
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .const import DOMAIN

ACCEPT = "image/jpeg,image/png,image/webp,image/gif"
URL_PREFIX = "/api/image/serve/"
MAX_EDGE = 1024  # Pixel, die Karte zeigt höchstens 512


class PictureError(Exception):
    """Die Datei ist kein lesbares Bild."""


def is_uploaded(path: str | None) -> bool:
    return bool(path) and path.startswith(URL_PREFIX)


def _picture_id(path: str) -> str:
    return path.removeprefix(URL_PREFIX).partition("/")[0]


def _prepare(hass: HomeAssistant, file_id: str) -> tuple[bytes, str]:
    """Drehen, verkleinern und ohne Metadaten (auch Standort) neu speichern."""
    try:
        with process_uploaded_file(hass, file_id) as path, Image.open(path) as source:
            picture = ImageOps.exif_transpose(source)
            picture.thumbnail((MAX_EDGE, MAX_EDGE))
            alpha = picture.has_transparency_data
            picture = picture.convert("RGBA" if alpha else "RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as err:
        raise PictureError(str(err)) from err
    # In ein leeres Bild kopieren, damit keine Metadaten des Originals mitkommen
    clean = Image.new(picture.mode, picture.size)
    clean.paste(picture)
    target = BytesIO()
    if alpha:
        clean.save(target, "PNG", optimize=True)
        return target.getvalue(), "png"
    clean.save(target, "JPEG", quality=88, optimize=True)
    return target.getvalue(), "jpeg"


class PictureStore:
    """Merkt sich, welche Bilder von hier stammen, und räumt nicht mehr benutzte weg."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, list[str]]] = Store(hass, 1, f"{DOMAIN}.pictures")
        self._own: set[str] = set()
        self._new: set[str] = set()  # hochgeladen, Pflanze wird gerade gespeichert

    async def async_load(self) -> None:
        self._own = set((await self._store.async_load() or {}).get("own", []))

    async def _async_save(self) -> None:
        await self._store.async_save({"own": sorted(self._own)})

    async def async_add(self, file_id: str, name: str) -> str:
        """Hochgeladene Datei übernehmen und die Adresse des Bildes zurückgeben."""
        content, kind = await self._hass.async_add_executor_job(_prepare, self._hass, file_id)
        item = await self._hass.data[IMAGE_DOMAIN].async_create_item({
            "file": FileField(
                "file", f"{slugify(name) or 'plant'}.{kind}", BytesIO(content), f"image/{kind}",
                CIMultiDictProxy(CIMultiDict()),
            )
        })
        self._own.add(item["id"])
        self._new.add(item["id"])
        await self._async_save()
        return f"{URL_PREFIX}{item['id']}/512x512"

    async def async_cleanup(self) -> None:
        """Eigene Bilder löschen, die keine Pflanze mehr benutzt."""
        used = {
            _picture_id(path)
            for entry in self._hass.config_entries.async_entries(DOMAIN, include_ignore=False)
            for plant in entry.subentries.values()
            if is_uploaded(path := plant.data.get("image_path"))
        }
        self._new -= used
        unused = self._own - used - self._new
        if not unused:
            return
        self._own -= unused
        for picture_id in unused:
            try:
                await self._hass.data[IMAGE_DOMAIN].async_delete_item(picture_id)
            except (ItemNotFound, FileNotFoundError):
                pass  # wurde schon in Home Assistant gelöscht
        await self._async_save()
