"""The panel's size and the picture's tone."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberEntityDescription,
    NumberMode,
    RestoreNumber,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EpaperConfigEntry
from .const import MAX_SIZE, MAX_TONE, MIN_SIZE
from .entity import EpaperEntity


@dataclass(frozen=True, kw_only=True)
class SettingDescription(NumberEntityDescription):
    """A whole-number panel setting."""

    entity_category: EntityCategory = EntityCategory.CONFIG
    native_step: float = 1


SETTINGS = (
    *(
        # The panel's width or height in its own pixels.
        SettingDescription(
            key=key,
            translation_key=key,
            mode=NumberMode.BOX,
            native_min_value=MIN_SIZE,
            native_max_value=MAX_SIZE,
            native_unit_of_measurement="px",
        )
        for key in ("width", "height")
    ),
    *(
        # Applied before dithering; 100 % leaves the picture as it is.
        SettingDescription(
            key=key,
            translation_key=key,
            mode=NumberMode.SLIDER,
            native_min_value=0,
            native_max_value=MAX_TONE,
            native_step=5,
            native_unit_of_measurement=PERCENTAGE,
        )
        for key in ("brightness", "contrast")
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EpaperConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the panel settings."""
    async_add_entities(SettingNumber(hass, entry, description) for description in SETTINGS)


class SettingNumber(EpaperEntity, RestoreNumber):
    """One whole-number setting, kept through restarts."""

    entity_description: SettingDescription

    def __init__(
        self, hass: HomeAssistant, entry: EpaperConfigEntry, description: SettingDescription
    ) -> None:
        super().__init__(hass, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int:
        return getattr(self._settings, self.entity_description.key)

    async def async_set_native_value(self, value: float) -> None:
        self._settings.async_set(**{self.entity_description.key: int(value)})
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if (
            last is not None
            and last.native_value is not None
            and self.native_min_value <= last.native_value <= self.native_max_value
        ):
            self._settings.async_set(**{self.entity_description.key: int(last.native_value)})
