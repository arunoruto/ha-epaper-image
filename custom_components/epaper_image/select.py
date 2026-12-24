"""The colours the panel can show."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import EpaperConfigEntry
from .const import PALETTES
from .entity import EpaperEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EpaperConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the colour setting."""
    async_add_entities([PaletteSelect(hass, entry)])


class PaletteSelect(EpaperEntity, SelectEntity, RestoreEntity):
    """Which colours the panel has."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = list(PALETTES)

    def __init__(self, hass: HomeAssistant, entry: EpaperConfigEntry) -> None:
        super().__init__(hass, entry, "colors")

    @property
    def current_option(self) -> str:
        return self._settings.palette

    async def async_select_option(self, option: str) -> None:
        self._settings.async_set(palette=option)
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None and last.state in PALETTES:
            self._settings.async_set(palette=last.state)
