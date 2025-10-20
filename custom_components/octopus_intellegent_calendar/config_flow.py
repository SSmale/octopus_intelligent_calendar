"""
Config flow for Octopus Intelligent Calendar
Place this file in: custom_components/octopus_intelligent_calendar/config_flow.py
"""
from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
import homeassistant.helpers.config_validation as cv

DOMAIN = "octopus_intelligent_calendar"

class OctopusIntelligentCalendarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Octopus Intelligent Calendar."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle the initial step."""
        errors = {}

        if user_input is not None:
            # Validate the source entity exists
            source_entity = user_input["source_entity"]
            state = self.hass.states.get(source_entity)
            
            if state is None:
                errors["source_entity"] = "entity_not_found"
            else:
                # Check if it has the dispatches attributes
                has_completed = state.attributes.get("completed_dispatches")
                has_planned = state.attributes.get("planned_dispatches")
                if not has_completed and not has_planned:
                    errors["source_entity"] = "no_dispatches_attribute"
                else:
                    # Create a unique ID based on the source entity
                    await self.async_set_unique_id(source_entity)
                    self._abort_if_unique_id_configured()
                    
                    return self.async_create_entry(
                        title=f"Octopus Intelligent ({source_entity.split('.')[-1][:20]})",
                        data=user_input,
                    )

        data_schema = vol.Schema({
            vol.Required("source_entity"): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="binary_sensor",
                ),
            ),
        })

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
            description_placeholders={
                "example": "binary_sensor.octopus_energy_..._intelligent_dispatching"
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Get the options flow for this handler."""
        return OctopusIntelligentCalendarOptionsFlow(config_entry)


class OctopusIntelligentCalendarOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Octopus Intelligent Calendar."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Optional(
                    "show_completed",
                    default=self.config_entry.options.get("show_completed", True),
                ): bool,
            }),
        )