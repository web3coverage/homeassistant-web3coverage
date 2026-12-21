"""Constants for the web3coverage integration."""

from datetime import timedelta

DOMAIN = "web3coverage"
ENDPOINT = "https://web3coverage.com/mcp"
USER_AGENT = "web3coverage-homeassistant/1.0"
CONF_SYMBOLS = "symbols"
DEFAULT_SYMBOLS = "BTC,ETH,SOL"
SCAN_INTERVAL = timedelta(minutes=5)
SITE_URL = "https://web3coverage.com/en/charts?utm_source=homeassistant&utm_medium=addon"


def parse_symbols(value: str) -> list[str]:
    """Turn 'btc, eth sol' into ['BTC', 'ETH', 'SOL'] without duplicates."""
    out: list[str] = []
    for part in value.replace(";", ",").replace(" ", ",").split(","):
        sym = part.strip().upper()
        if sym and sym.isalnum() and len(sym) <= 15 and sym not in out:
            out.append(sym)
    return out[:25]
