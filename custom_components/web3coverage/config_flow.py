"""Config flow for web3coverage. The only input is a list of symbols."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import Web3coverageClient, Web3coverageError
from .const import CONF_SYMBOLS, DEFAULT_SYMBOLS, DOMAIN, parse_symbols


async def _validate(hass, raw: str) -> tuple[str | None, dict[str, str]]:
    symbols = parse_symbols(raw)
    if not symbols:
        return None, {CONF_SYMBOLS: "no_symbols"}
    try:
        data = await Web3coverageClient(async_get_clientsession(hass)).call_tool("get_crypto_prices", {"symbols": symbols})
    except Web3coverageError:
        return None, {"base": "cannot_connect"}
    if not data.get("coins"):
        return None, {CONF_SYMBOLS: "unknown_symbols"}
    return ",".join(symbols), {}


class Web3coverageConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the setup dialog."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors: dict[str, str] = {}
        if user_input is not None:
            symbols, errors = await _validate(self.hass, user_input[CONF_SYMBOLS])
            if symbols:
                return self.async_create_entry(title="web3coverage", data={CONF_SYMBOLS: symbols})
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_SYMBOLS, default=DEFAULT_SYMBOLS): str}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return Web3coverageOptionsFlow()


class Web3coverageOptionsFlow(OptionsFlow):
    """Change the symbol list later."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            symbols, errors = await _validate(self.hass, user_input[CONF_SYMBOLS])
            if symbols:
                return self.async_create_entry(data={CONF_SYMBOLS: symbols})
        current = self.config_entry.options.get(
            CONF_SYMBOLS, self.config_entry.data.get(CONF_SYMBOLS, DEFAULT_SYMBOLS)
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(CONF_SYMBOLS, default=current): str}),
            errors=errors,
        )
