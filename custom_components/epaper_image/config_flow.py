"""Config flow for E-paper Image: pick the picture to show."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import probatio

from homeassistant.components.camera import DOMAIN as CAMERA_DOMAIN
from homeassistant.components.image import DOMAIN as IMAGE_DOMAIN
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.schema_config_entry_flow import (
    SchemaConfigFlowHandler,
    SchemaFlowFormStep,
    wrapped_entity_config_entry_title,
)

from .const import DOMAIN

CONFIG_FLOW = {
    "user": SchemaFlowFormStep(
        probatio.Schema(
            {
                probatio.Required(CONF_ENTITY_ID): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain=[CAMERA_DOMAIN, IMAGE_DOMAIN]),
                ),
            }
        )
    )
}


class EpaperImageConfigFlowHandler(SchemaConfigFlowHandler, domain=DOMAIN):
    """Set up an e-paper image for a camera or image entity."""

    config_flow = CONFIG_FLOW
    VERSION = 1

    @callback
    def async_config_entry_title(self, options: Mapping[str, Any]) -> str:
        """Name the entry after its source."""
        return wrapped_entity_config_entry_title(self.hass, options[CONF_ENTITY_ID])
