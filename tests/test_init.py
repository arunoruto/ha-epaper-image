"""E-paper Image in a running Home Assistant."""
from __future__ import annotations

import io
from http import HTTPStatus

from freezegun.api import FrozenDateTimeFactory
from PIL import Image

from homeassistant.components.number import ATTR_VALUE, SERVICE_SET_VALUE
from homeassistant.components.select import ATTR_OPTION, SERVICE_SELECT_OPTION
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_restore_cache_with_extra_data,
)

from .conftest import SOURCE, PictureCamera, picture

IMAGE = "image.slideshow_e_paper"
WIDTH = "number.slideshow_e_paper_width"
HEIGHT = "number.slideshow_e_paper_height"
COLORS = "select.slideshow_e_paper_colors"
BRIGHTNESS = "number.slideshow_e_paper_brightness"
CONTRAST = "number.slideshow_e_paper_contrast"


async def fetch(hass: HomeAssistant, hass_client_no_auth) -> Image.Image:
    """Fetch the image the way a device does: from entity_picture, no login."""
    client = await hass_client_no_auth()
    resp = await client.get(hass.states.get(IMAGE).attributes["entity_picture"])
    assert resp.status == HTTPStatus.OK
    assert resp.content_type == "image/png"
    img = Image.open(io.BytesIO(await resp.read()))
    img.load()
    return img


async def test_entities_and_defaults(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(IMAGE).state not in ("unknown", STATE_UNAVAILABLE)
    assert hass.states.get(WIDTH).state == "800"
    assert hass.states.get(HEIGHT).state == "480"
    assert hass.states.get(COLORS).state == "black_white"
    assert hass.states.get(BRIGHTNESS).state == "100"
    assert hass.states.get(CONTRAST).state == "100"


async def test_device_fetches_dithered_png(
    hass: HomeAssistant, entry: MockConfigEntry, hass_client_no_auth
) -> None:
    img = await fetch(hass, hass_client_no_auth)
    assert img.size == (800, 480)
    assert img.mode == "P"
    assert {color for _, color in img.convert("RGB").getcolors(2)} == {(0, 0, 0), (255, 255, 255)}


async def test_no_picture_without_token(
    hass: HomeAssistant, entry: MockConfigEntry, hass_client_no_auth
) -> None:
    client = await hass_client_no_auth()
    resp = await client.get(f"/api/image_proxy/{IMAGE}")
    assert resp.status == HTTPStatus.FORBIDDEN


async def test_settings_change_the_image(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client_no_auth,
    freezer: FrozenDateTimeFactory,
) -> None:
    before = hass.states.get(IMAGE).state
    freezer.tick(1)
    await hass.services.async_call(
        "number", SERVICE_SET_VALUE, {ATTR_ENTITY_ID: WIDTH, ATTR_VALUE: 400}, blocking=True
    )
    await hass.services.async_call(
        "select", SERVICE_SELECT_OPTION, {ATTR_ENTITY_ID: COLORS, ATTR_OPTION: "4_greys"},
        blocking=True,
    )
    assert hass.states.get(WIDTH).state == "400"
    assert hass.states.get(IMAGE).state != before

    img = await fetch(hass, hass_client_no_auth)
    assert img.size == (400, 480)
    assert len(img.convert("RGB").getcolors(4)) == 4


async def test_brightness_changes_the_image(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client_no_auth,
    freezer: FrozenDateTimeFactory,
) -> None:
    def black(img: Image.Image) -> int:
        return img.convert("L").histogram()[0]

    before_state = hass.states.get(IMAGE).state
    before = black(await fetch(hass, hass_client_no_auth))
    freezer.tick(1)
    await hass.services.async_call(
        "number", SERVICE_SET_VALUE, {ATTR_ENTITY_ID: BRIGHTNESS, ATTR_VALUE: 150},
        blocking=True,
    )
    assert hass.states.get(BRIGHTNESS).state == "150"
    assert hass.states.get(IMAGE).state != before_state
    assert black(await fetch(hass, hass_client_no_auth)) < before


async def test_new_picture_updates_the_image(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    camera: PictureCamera,
    freezer: FrozenDateTimeFactory,
) -> None:
    first = hass.states.get(IMAGE).state

    # The source's state changes, but its picture is the same.
    freezer.tick(1)
    hass.states.async_set(SOURCE, "idle", {"frame_id": 2})
    await hass.async_block_till_done()
    assert hass.states.get(IMAGE).state == first

    freezer.tick(1)
    camera.picture = picture(color="red")
    hass.states.async_set(SOURCE, "idle", {"frame_id": 3})
    await hass.async_block_till_done()
    assert hass.states.get(IMAGE).state != first


async def test_follows_source_availability(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    hass.states.async_set(SOURCE, STATE_UNAVAILABLE)
    await hass.async_block_till_done()
    assert hass.states.get(IMAGE).state == STATE_UNAVAILABLE


async def test_settings_are_restored(hass: HomeAssistant, camera: PictureCamera) -> None:
    mock_restore_cache_with_extra_data(
        hass,
        [
            (State(WIDTH, "480"), {"native_value": 480, "native_unit_of_measurement": "px",
                                    "native_min_value": 16, "native_max_value": 4096,
                                    "native_step": 1}),
            (State(HEIGHT, "800"), {"native_value": 800, "native_unit_of_measurement": "px",
                                     "native_min_value": 16, "native_max_value": 4096,
                                     "native_step": 1}),
            (State(COLORS, "6_colors"), {}),
            (State(BRIGHTNESS, "120"), {"native_value": 120, "native_unit_of_measurement": "%",
                                         "native_min_value": 0, "native_max_value": 200,
                                         "native_step": 5}),
        ],
    )
    entry = MockConfigEntry(domain="epaper_image", title="Slideshow", options={ATTR_ENTITY_ID: SOURCE})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.runtime_data.render_args[:2] == (480, 800)
    assert entry.runtime_data.render_args[3:] == (1.2, 1.0)
    assert entry.runtime_data.palette == "6_colors"
    assert hass.states.get(COLORS).state == "6_colors"


async def test_unload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
