"""Fixtures: a camera to take pictures from, and E-paper Image set up on it."""
from __future__ import annotations

import io

from PIL import Image
import pytest

from homeassistant.components.camera import Camera
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.epaper_image.const import DOMAIN
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    setup_test_component_platform,
)

pytest_plugins = "pytest_homeassistant_custom_component"

SOURCE = "camera.slideshow"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load the integration from custom_components."""
    return


def picture(size=(1600, 900), mode="RGB", color=None) -> bytes:
    """A JPEG gradient, or a plain PNG when a colour is given."""
    if color is None:
        img = Image.linear_gradient("L").resize(size).convert(mode)
        fmt = "JPEG"
    else:
        img = Image.new(mode, size, color)
        fmt = "PNG"
    out = io.BytesIO()
    img.save(out, format=fmt)
    return out.getvalue()


class PictureCamera(Camera):
    """A camera that shows whatever picture a test gives it."""

    _attr_name = "Slideshow"
    _attr_unique_id = "slideshow"

    def __init__(self) -> None:
        super().__init__()
        self.picture: bytes | None = picture()

    async def async_camera_image(self, width=None, height=None) -> bytes | None:
        return self.picture


@pytest.fixture
async def camera(hass: HomeAssistant) -> PictureCamera:
    """The source camera, set up."""
    cam = PictureCamera()
    setup_test_component_platform(hass, "camera", [cam])
    assert await async_setup_component(hass, "camera", {"camera": {"platform": "test"}})
    await hass.async_block_till_done()
    return cam


@pytest.fixture
async def entry(hass: HomeAssistant, camera: PictureCamera) -> MockConfigEntry:
    """E-paper Image set up on the camera."""
    config_entry = MockConfigEntry(
        domain=DOMAIN, title="Slideshow", options={CONF_ENTITY_ID: SOURCE}
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
