"""Config flow for TPMS BLE integration."""
from __future__ import annotations

from typing import Any

from .tpms_parser import TPMSBluetoothDeviceData as DeviceData
import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_POSITION, CONF_VEHICLE, DOMAIN, POSITIONS


def _position_schema(position: str | None = None) -> vol.Schema:
    """Build the schema for the vehicle/position options step."""
    return vol.Schema(
        {
            vol.Optional(CONF_VEHICLE, default=""): str,
            vol.Optional(
                CONF_POSITION,
                default=position if position in POSITIONS else "",
            ): vol.In([""] + POSITIONS),
        }
    )


class TPMSConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for TPMS."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._discovered_device: DeviceData | None = None
        self._discovered_devices: dict[str, str] = {}
        self._vehicle: str | None = None
        self._position: str | None = None

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        """Handle the bluetooth discovery step."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        device = DeviceData()
        if not device.supported(discovery_info):
            return self.async_abort(reason="not_supported")
        self._discovery_info = discovery_info
        self._discovered_device = device
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm discovery."""
        assert self._discovered_device is not None
        device = self._discovered_device
        assert self._discovery_info is not None
        discovery_info = self._discovery_info
        title = device.title or device.get_device_name() or discovery_info.name
        if user_input is not None:
            self._vehicle = user_input.get(CONF_VEHICLE) or None
            self._position = user_input.get(CONF_POSITION) or None
            return self._async_create_vehicle_entry(title)

        return self.async_show_form(
            step_id="bluetooth_confirm",
            data_schema=_position_schema(),
            description_placeholders={"name": title},
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the user step to pick discovered device."""
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            self._picked_address = address
            return await self.async_step_vehicle()

        current_addresses = self._async_current_ids()
        for discovery_info in async_discovered_service_info(self.hass, False):
            address = discovery_info.address
            if address in current_addresses or address in self._discovered_devices:
                continue
            device = DeviceData()
            if device.supported(discovery_info):
                self._discovered_devices[address] = (
                    device.title or device.get_device_name() or discovery_info.name
                )

        if not self._discovered_devices:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_ADDRESS): vol.In(self._discovered_devices)}
            ),
        )

    async def async_step_vehicle(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Assign the picked sensor to a vehicle and wheel position."""
        title = self._discovered_devices[self._picked_address]
        if user_input is not None:
            self._vehicle = user_input.get(CONF_VEHICLE) or None
            self._position = user_input.get(CONF_POSITION) or None
            return self._async_create_vehicle_entry(title)

        return self.async_show_form(
            step_id="vehicle",
            data_schema=_position_schema(),
            description_placeholders={"name": title},
        )

    def _async_create_vehicle_entry(self, title: str) -> FlowResult:
        """Create the config entry with vehicle/position options."""
        options: dict[str, Any] = {}
        if self._vehicle:
            options[CONF_VEHICLE] = self._vehicle
        if self._position:
            options[CONF_POSITION] = self._position
        return self.async_create_entry(title=title, data={}, options=options)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> TPMSOptionsFlowHandler:
        """Get the options flow for this handler."""
        return TPMSOptionsFlowHandler(config_entry)


class TPMSOptionsFlowHandler(OptionsFlow):
    """Handle TPMS options. Lets you group sensors into vehicles later on."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the vehicle / wheel position options."""
        if user_input is not None:
            options = {
                key: value
                for key, value in user_input.items()
                if value not in (None, "")
            }
            return self.async_create_entry(title="", data=options)

        return self.async_show_form(
            step_id="init",
            data_schema=_position_schema(
                self.config_entry.options.get(CONF_POSITION)
            ),
        )
