"""The e-paper image: the source picture, fitted and dithered for the panel."""
from __future__ import annotations

import asyncio
import hashlib
import logging

from PIL import UnidentifiedImageError

from homeassistant.components import camera, image
from homeassistant.components.image import ImageEntity
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback, split_entity_id
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import EpaperConfigEntry
from .entity import EpaperEntity
from .render import render

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EpaperConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the e-paper image."""
    async_add_entities([EpaperImage(hass, entry)])


class EpaperImage(EpaperEntity, ImageEntity):
    """Follows the source; renders a picture once per picture and setting."""

    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, entry: EpaperConfigEntry) -> None:
        EpaperEntity.__init__(self, hass, entry, "e_paper")
        ImageEntity.__init__(self, hass)
        self._source_digest: bytes | None = None
        # (source digest, render arguments) and the PNG made from them.
        self._rendered: tuple[tuple, bytes] | None = None
        self._check_lock = asyncio.Lock()

    @property
    def available(self) -> bool:
        state = self.hass.states.get(self._source_entity_id)
        return state is not None and state.state != STATE_UNAVAILABLE

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(
                self.hass, self._source_entity_id, self._async_source_changed
            )
        )
        self.async_on_remove(self._settings.async_add_listener(self._async_new_image))
        await self._async_check_source()

    @callback
    def _async_source_changed(self, event: Event[EventStateChangedData]) -> None:
        # Availability follows the source; the picture may have changed too.
        self.async_write_ha_state()
        self.hass.async_create_task(self._async_check_source())

    @callback
    def _async_new_image(self) -> None:
        self._attr_image_last_updated = dt_util.utcnow()
        self.async_write_ha_state()

    async def _async_check_source(self) -> None:
        """Mark the image as new when the source picture really changed."""
        async with self._check_lock:
            if (data := await self._async_source_picture()) is None:
                return
            digest = hashlib.sha256(data).digest()
            if digest != self._source_digest:
                self._source_digest = digest
                self._async_new_image()

    async def _async_source_picture(self) -> bytes | None:
        domain = split_entity_id(self._source_entity_id)[0]
        component = camera if domain == "camera" else image
        try:
            picture = await component.async_get_image(self.hass, self._source_entity_id)
        except HomeAssistantError as err:
            _LOGGER.debug("No picture from %s: %s", self._source_entity_id, err)
            return None
        return picture.content

    async def async_image(self) -> bytes | None:
        """Return the source picture rendered for the panel."""
        if (data := await self._async_source_picture()) is None:
            return None
        key = (hashlib.sha256(data).digest(), self._settings.render_args)
        if self._rendered is not None and self._rendered[0] == key:
            return self._rendered[1]
        try:
            png = await self.hass.async_add_executor_job(render, data, *key[1])
        except (UnidentifiedImageError, OSError, ValueError) as err:
            _LOGGER.warning("Could not render %s: %s", self._source_entity_id, err)
            return None
        self._rendered = (key, png)
        return png
