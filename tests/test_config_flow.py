"""Setting up an e-paper image from the UI."""
from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.epaper_image.const import DOMAIN

from .conftest import SOURCE, PictureCamera


async def test_user_picks_a_picture(hass: HomeAssistant, camera: PictureCamera) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_ID: SOURCE}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Slideshow"
    assert result["options"] == {CONF_ENTITY_ID: SOURCE}
    assert hass.states.get("image.slideshow_e_paper") is not None
