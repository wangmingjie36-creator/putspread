from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
import websockets


class PolygonClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.base = "https://api.polygon.io"

    async def fetch_aggregates(
        self,
        symbol: str,
        from_date: str,
        to_date: str,
        multiplier: int = 1,
        timespan: str = "day",
    ) -> pd.DataFrame:
        url = (
            f"{self.base}/v2/aggs/ticker/{symbol}/range/"
            f"{multiplier}/{timespan}/{from_date}/{to_date}"
        )
        params = {"adjusted": "true", "sort": "asc", "limit": 5000, "apiKey": self.api_key}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            payload = resp.json()
        rows = payload.get("results", [])
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows)
        df["datetime"] = pd.to_datetime(df["t"], unit="ms", utc=True)
        df = df.rename(
            columns={
                "o": "open",
                "h": "high",
                "l": "low",
                "c": "close",
                "v": "volume",
                "vw": "vwap",
                "n": "trades",
            }
        )
        return df[["datetime", "open", "high", "low", "close", "volume", "vwap", "trades"]]

    async def fetch_last_trade_price(self, symbol: str) -> float | None:
        url = f"{self.base}/v2/last/trade/{symbol}"
        params = {"apiKey": self.api_key}
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            payload = resp.json()
        trade = payload.get("results", {})
        return trade.get("p")

    async def stream_trades_to_file(self, symbol: str, output_file: Path) -> None:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        uri = "wss://socket.polygon.io/stocks"
        async with websockets.connect(uri, ping_interval=20, ping_timeout=20) as ws:
            await ws.send(json.dumps({"action": "auth", "params": self.api_key}))
            await ws.send(json.dumps({"action": "subscribe", "params": f"T.{symbol}"}))
            while True:
                raw = await ws.recv()
                try:
                    events: list[dict[str, Any]] = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                with output_file.open("a", encoding="utf-8") as f:
                    for evt in events:
                        evt["_received_at"] = datetime.now(timezone.utc).isoformat()
                        f.write(json.dumps(evt, ensure_ascii=False) + "\n")


def default_date_window(days: int = 180) -> tuple[str, str]:
    today = datetime.now(tz=timezone.utc).date()
    start = today - timedelta(days=days)
    return start.isoformat(), today.isoformat()
