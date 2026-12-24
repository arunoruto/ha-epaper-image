"""E-paper Image: a camera or image entity, dithered for an e-paper panel."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import probatio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.helper_integration import async_handle_source_entity_changes

from .const import (
    DEFAULT_HEIGHT,
    DEFAULT_PALETTE,
    DEFAULT_TONE,
    DEFAULT_WIDTH,
    DOMAIN,
    PALETTES,
)

PLATFORMS = [Platform.IMAGE, Platform.NUMBER, Platform.SELECT]


@dataclass
class PanelSettings:
    """The panel an entry renders for, shared by its entities."""

    width: int = DEFAULT_WIDTH
    height: int = DEFAULT_HEIGHT
    palette: str = DEFAULT_PALETTE
    brightness: int = DEFAULT_TONE
    contrast: int = DEFAULT_TONE
    _listeners: list[Callable[[], None]] = field(default_factory=list, repr=False)

    @property
    def render_args(
        self,
    ) -> tuple[int, int, tuple[tuple[int, int, int], ...], float, float]:
        """Width, height, colours, brightness and contrast, as ``render`` takes them."""
        return (
            self.width,
            self.height,
            PALETTES.get(self.palette, PALETTES[DEFAULT_PALETTE]),
            self.brightness / 100,
            self.contrast / 100,
        )

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call ``listener`` after every change; returns a function that stops it."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def async_set(self, **changes: int | str) -> None:
        """Change settings and tell the entities."""
        for name, value in changes.items():
            setattr(self, name, value)
        for listener in list(self._listeners):
            listener()


type EpaperConfigEntry = ConfigEntry[PanelSettings]


@callback
def async_get_parent_device_id(hass: HomeAssistant, entity_id: str) -> str | None:
    """The device of the source entity, if it has one."""
    if not (source := er.async_get(hass).async_get(entity_id)):
        return None
    return source.device_id


async def async_setup_entry(hass: HomeAssistant, entry: EpaperConfigEntry) -> bool:
    """Set up a config entry."""
    registry = er.async_get(hass)
    try:
        entity_id = er.async_validate_entity_id(registry, entry.options[CONF_ENTITY_ID])
    except probatio.Invalid as err:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="unknown_entity",
            translation_placeholders={"entity_id": entry.options[CONF_ENTITY_ID]},
        ) from err

    def set_source_entity_id_or_uuid(source_entity_id: str) -> None:
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_ENTITY_ID: source_entity_id}
        )
        hass.config_entries.async_schedule_reload(entry.entry_id)

    async def source_entity_removed() -> None:
        # Without its picture the entry has nothing to show.
        await hass.config_entries.async_remove(entry.entry_id)

    entry.async_on_unload(
        async_handle_source_entity_changes(
            hass,
            helper_config_entry_id=entry.entry_id,
            set_source_entity_id_or_uuid=set_source_entity_id_or_uuid,
            source_device_id=async_get_parent_device_id(hass, entity_id),
            source_entity_id_or_uuid=entry.options[CONF_ENTITY_ID],
            source_entity_removed=source_entity_removed,
        )
    )

    entry.runtime_data = PanelSettings()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EpaperConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
