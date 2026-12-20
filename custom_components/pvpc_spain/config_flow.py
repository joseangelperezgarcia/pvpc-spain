"""Config flow for the PVPC España integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from aiohttp import ClientSession

from homeassistant import config_entries
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import PVPCApi, PVPCApiError
from .const import (
    CONF_BILLING_DAY,
    CONF_CONSUMPTION_ENTITY,
    CONF_METER_RENT,
    CONF_POWER_P1,
    CONF_POWER_P2,
    CONF_TOKEN,
    CONF_ZONE,
    DOMAIN,
    ZONES,
)
from .models import Zone

_LOGGER = logging.getLogger(__name__)

ENERGY_UNITS = {UnitOfEnergy.WATT_HOUR, UnitOfEnergy.KILO_WATT_HOUR}


def _base_schema(defaults: dict[str, Any] | None = None) -> dict:
    """Return shared installation/options schema."""
    defaults = defaults or {}
    return {
        vol.Required(
            CONF_CONSUMPTION_ENTITY,
            default=defaults.get(CONF_CONSUMPTION_ENTITY),
        ): EntitySelector(
            EntitySelectorConfig(
                domain="sensor",
                device_class=SensorDeviceClass.ENERGY,
            )
        ),
        vol.Required(
            CONF_POWER_P1,
            default=defaults.get(CONF_POWER_P1, 0.0),
        ): NumberSelector(
            NumberSelectorConfig(min=0, max=100, step=0.01, mode=NumberSelectorMode.BOX)
        ),
        vol.Required(
            CONF_POWER_P2,
            default=defaults.get(CONF_POWER_P2, 0.0),
        ): NumberSelector(
            NumberSelectorConfig(min=0, max=100, step=0.01, mode=NumberSelectorMode.BOX)
        ),
        vol.Required(
            CONF_BILLING_DAY,
            default=defaults.get(CONF_BILLING_DAY, 1),
        ): NumberSelector(
            NumberSelectorConfig(min=1, max=31, step=1, mode=NumberSelectorMode.BOX)
        ),
        vol.Required(
            CONF_METER_RENT,
            default=defaults.get(CONF_METER_RENT, 0.0),
        ): NumberSelector(
            NumberSelectorConfig(min=0, max=5, step=0.001, mode=NumberSelectorMode.BOX)
        ),
    }


def _validate_energy_sensor(hass: HomeAssistant, entity_id: str) -> str | None:
    """Validate selected entity is a cumulative energy sensor."""
    state = hass.states.get(entity_id)
    if state is None:
        return "consumption_entity_not_found"
    attrs = state.attributes
    if attrs.get("device_class") != SensorDeviceClass.ENERGY:
        return "invalid_consumption_entity"
    if attrs.get("unit_of_measurement") not in ENERGY_UNITS:
        return "invalid_consumption_unit"
    if attrs.get("state_class") not in {
        SensorStateClass.TOTAL,
        SensorStateClass.TOTAL_INCREASING,
    }:
        return "invalid_consumption_state_class"
    try:
        value = float(state.state)
    except (TypeError, ValueError):
        return "consumption_entity_unavailable"
    if value < 0:
        return "invalid_consumption_value"
    return None


class PVPCSpainConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for PVPC España."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Validate API credentials and show installation settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            session: ClientSession = async_get_clientsession(self.hass)
            api = PVPCApi(session=session, token=user_input[CONF_TOKEN])
            try:
                await api.async_get_prices(Zone(user_input[CONF_ZONE]))
            except PVPCApiError as err:
                _LOGGER.warning("PVPC API validation failed: %s", err)
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error validating PVPC token")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(f"pvpc_spain_{user_input[CONF_ZONE]}")
                self._abort_if_unique_id_configured()
                self._pending_data = user_input
                return await self.async_step_installation()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_ZONE, default=Zone.PENINSULA.value): SelectSelector(
                    SelectSelectorConfig(
                        options=[{"value": z.value, "label": ZONES[z.value]} for z in Zone],
                        mode="dropdown",
                    )
                ),
                vol.Required(CONF_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="off")
                ),
            }),
            errors=errors,
            description_placeholders={"api_url": "https://api.esios.ree.es/"},
        )

    async def async_step_installation(self, user_input: dict[str, Any] | None = None):
        """Collect consumption meter and contract details."""
        errors: dict[str, str] = {}
        if user_input is not None:
            error = _validate_energy_sensor(self.hass, user_input[CONF_CONSUMPTION_ENTITY])
            if error:
                errors[CONF_CONSUMPTION_ENTITY] = error
            else:
                data = {**self._pending_data, **user_input}
                return self.async_create_entry(
                    title=f"PVPC España ({ZONES[data[CONF_ZONE]]})",
                    data=data,
                )

        return self.async_show_form(
            step_id="installation",
            data_schema=vol.Schema(_base_schema()),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Return options flow to edit billing configuration."""
        return PVPCSpainOptionsFlow(config_entry)


class PVPCSpainOptionsFlow(config_entries.OptionsFlow):
    """Allow changing the meter and contract settings after setup."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            error = _validate_energy_sensor(self.hass, user_input[CONF_CONSUMPTION_ENTITY])
            if error:
                errors[CONF_CONSUMPTION_ENTITY] = error
            else:
                return self.async_create_entry(title="", data=user_input)

        defaults = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(_base_schema(defaults)),
            errors=errors,
        )
