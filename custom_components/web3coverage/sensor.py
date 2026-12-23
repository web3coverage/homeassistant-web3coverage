"""Sensors for web3coverage: coin prices and market stats."""

from __future__ import annotations

import math
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SITE_URL
from .coordinator import Web3coverageCoordinator

ATTRIBUTION = "Data from web3coverage.com"


def tag(url: str | None) -> str | None:
    """Replace the utm source of a site link with this integration."""
    if not url:
        return url
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    query.update({"utm_source": "homeassistant", "utm_medium": "addon"})
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def price_precision(price: float | None) -> int:
    """Two decimals from $1 up, four significant digits below, so $0.000004916 is not shown as 0.00."""
    if not price or price <= 0 or price >= 1:
        return 2
    return 3 - math.floor(math.log10(price))


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: Web3coverageCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [CoinPriceSensor(coordinator, entry, s) for s in coordinator.symbols]
    entities += [
        MarketSensor(coordinator, entry, "fear_greed_index", "Fear and Greed index", None, "mdi:gauge"),
        MarketSensor(coordinator, entry, "total_market_cap_usd", "Total market cap", "USD", "mdi:chart-line"),
        MarketSensor(coordinator, entry, "btc_dominance_pct", "BTC dominance", PERCENTAGE, "mdi:bitcoin"),
    ]
    async_add_entities(entities)


class _Base(CoordinatorEntity[Web3coverageCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: Web3coverageCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="web3coverage",
            manufacturer="web3coverage",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=SITE_URL,
        )


class CoinPriceSensor(_Base):
    """Price of one coin in USD."""

    _attr_native_unit_of_measurement = "USD"
    _attr_icon = "mdi:currency-usd"
    def __init__(self, coordinator: Web3coverageCoordinator, entry: ConfigEntry, symbol: str) -> None:
        super().__init__(coordinator, entry)
        self._symbol = symbol
        self._attr_unique_id = f"{entry.entry_id}_price_{symbol.lower()}"
        self._attr_name = f"{symbol} price"
        self._attr_suggested_display_precision = price_precision(self.native_value)

    @property
    def _coin(self) -> dict[str, Any] | None:
        return (self.coordinator.data or {}).get("coins", {}).get(self._symbol)

    @property
    def available(self) -> bool:
        return super().available and self._coin is not None

    @property
    def native_value(self) -> float | None:
        coin = self._coin
        return coin.get("price_usd") if coin else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        coin = self._coin or {}
        return {
            "change_24h": coin.get("change_24h_pct"),
            "coin_name": coin.get("name"),
            "market_cap_usd": coin.get("market_cap_usd"),
            "url": tag(coin.get("url")),
        }


class MarketSensor(_Base):
    """One number from the market overview."""

    def __init__(
        self,
        coordinator: Web3coverageCoordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
        unit: str | None,
        icon: str,
    ) -> None:
        super().__init__(coordinator, entry)
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon

    @property
    def native_value(self) -> float | None:
        return ((self.coordinator.data or {}).get("market") or {}).get(self._key)
