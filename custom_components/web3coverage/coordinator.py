"""Data update coordinator for web3coverage."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Web3coverageClient, Web3coverageError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class Web3coverageCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches prices and market data every 5 minutes."""

    def __init__(self, hass: HomeAssistant, symbols: list[str]) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.symbols = symbols
        self.client = Web3coverageClient(async_get_clientsession(hass))

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.fetch_all(self.symbols)
        except Web3coverageError as err:
            raise UpdateFailed(f"web3coverage: {err}") from err
