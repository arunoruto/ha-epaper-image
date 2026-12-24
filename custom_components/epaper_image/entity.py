"""Shared base for the entities of one e-paper image."""
from __future__ import annotations

from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device import async_entity_id_to_device
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from . import EpaperConfigEntry
from .const import DOMAIN


class EpaperEntity(Entity):
    """Sits on the source entity's device, or on a device of its own."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: EpaperConfigEntry, key: str) -> None:
        self._settings = entry.runtime_data
        self._source_entity_id = er.async_validate_entity_id(
            er.async_get(hass), entry.options[CONF_ENTITY_ID]
        )
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        if device := async_entity_id_to_device(hass, self._source_entity_id):
            self.device_entry = device
        else:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, entry.entry_id)},
                name=entry.title,
                entry_type=DeviceEntryType.SERVICE,
            )
