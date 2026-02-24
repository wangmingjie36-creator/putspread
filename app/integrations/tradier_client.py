from __future__ import annotations

from datetime import date
from typing import Any

import httpx


class TradierClient:
    def __init__(self, token: str, base_url: str = "https://api.tradier.com/v1") -> None:
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                f"{self.base_url}{path}",
                headers=self.headers,
                params=params,
            )
            resp.raise_for_status()
            return resp.json()

    async def quote(self, symbol: str) -> dict[str, Any]:
        payload = await self._get("/markets/quotes", params={"symbols": symbol})
        return payload.get("quotes", {}).get("quote", {})

    async def expirations(self, symbol: str) -> list[str]:
        payload = await self._get("/markets/options/expirations", params={"symbol": symbol})
        d = payload.get("expirations", {}).get("date", [])
        if isinstance(d, str):
            return [d]
        return d

    async def option_chain(self, symbol: str, expiration: str | None = None) -> list[dict[str, Any]]:
        if expiration is None:
            exps = await self.expirations(symbol)
            if not exps:
                return []
            expiration = exps[0]
        payload = await self._get(
            "/markets/options/chains",
            params={"symbol": symbol, "expiration": expiration, "greeks": "false"},
        )
        contracts = payload.get("options", {}).get("option", [])
        if isinstance(contracts, dict):
            return [contracts]
        return contracts

    async def nearest_expiration(self, symbol: str) -> str | None:
        exps = await self.expirations(symbol)
        if not exps:
            return None
        today = date.today()
        exps_sorted = sorted(exps)
        for exp in exps_sorted:
            if date.fromisoformat(exp) >= today:
                return exp
        return exps_sorted[0]
