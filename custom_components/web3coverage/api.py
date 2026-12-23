"""Client for the public web3coverage MCP endpoint. Read-only, no API key."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp

from .const import ENDPOINT, USER_AGENT


class Web3coverageError(Exception):
    """Raised when the endpoint cannot be reached or returns no data."""


class Web3coverageClient:
    """Calls MCP tools over JSON-RPC 2.0."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        }
        headers = {
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
            "user-agent": USER_AGENT,
        }
        try:
            async with self._session.post(
                ENDPOINT, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                if resp.status == 429:
                    raise Web3coverageError("Too many requests")
                if resp.status >= 400:
                    raise Web3coverageError(f"HTTP {resp.status}")
                text = await resp.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise Web3coverageError(str(err) or "Timeout") from err
        try:
            body = _parse(text)
        except ValueError as err:
            raise Web3coverageError("Unexpected response") from err
        data = (body.get("result") or {}).get("structuredContent")
        if body.get("error") or not data:
            raise Web3coverageError((body.get("error") or {}).get("message", "No data"))
        return data

    async def fetch_all(self, symbols: list[str]) -> dict[str, Any]:
        prices = await self.call_tool("get_crypto_prices", {"symbols": symbols})
        market = await self.call_tool("get_market_overview", {})
        coins = {c["symbol"].upper(): c for c in prices.get("coins", [])}
        return {"coins": coins, "market": market}


def _parse(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("{"):
        return json.loads(text)
    for line in text.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:])
    raise Web3coverageError("Unexpected response")
