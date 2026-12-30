from __future__ import annotations

from homeassistant.const import UnitOfConductivity

DOMAIN = "plant_manager"
ID_VERSION = 1  # für stabile unique_ids
SUBENTRY_PLANT = "plant"

CONF_DB_PATH = "custom_db_path"
CONF_IMAGE_DIR = "image_base_dir"
CONF_PLANTBOOK_ID = "plantbook_client_id"
CONF_PLANTBOOK_SECRET = "plantbook_client_secret"

# Kein "status" mehr – nur echte Messwerte
SENSOR_KINDS = ("battery", "moisture", "conduct", "temp", "light")

KEYS = {
    "battery":  {"device_class": "battery",      "unit": "%",   "icon": "mdi:battery"},
    "moisture": {"device_class": "humidity",     "unit": "%",   "icon": "mdi:water-percent"},
    "conduct":  {"device_class": "conductivity", "unit": UnitOfConductivity.MICROSIEMENS_PER_CM, "icon": "mdi:flower"},
    "temp":     {"device_class": "temperature",  "unit": "°C",  "icon": "mdi:thermometer"},
    "light":    {"device_class": "illuminance",  "unit": "lx",  "icon": "mdi:white-balance-sunny"},
}
