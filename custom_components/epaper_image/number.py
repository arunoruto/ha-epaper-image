"""The panel's size."""
from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EpaperConfigEntry
from .const import MAX_SIZE, MIN_SIZE
from .entity import EpaperEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EpaperConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the size settings."""
    async_add_entities([PanelSizeNumber(hass, entry, "width"), PanelSizeNumber(hass, entry, "height")])


class PanelSizeNumber(EpaperEntity, RestoreNumber):
    """The panel's width or height in its own pixels."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = MIN_SIZE
    _attr_native_max_value = MAX_SIZE
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "px"

    def __init__(self, hass: HomeAssistant, entry: EpaperConfigEntry, key: str) -> None:
        super().__init__(hass, entry, key)
        self._key = key

    @property
    def native_value(self) -> int:
        return getattr(self._settings, self._key)

    async def async_set_native_value(self, value: float) -> None:
        self._settings.async_set(**{self._key: int(value)})
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            if MIN_SIZE <= last.native_value <= MAX_SIZE:
                self._settings.async_set(**{self._key: int(last.native_value)})
