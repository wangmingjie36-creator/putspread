from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings
from app.integrations.tradier_client import TradierClient
from app.integrations.polygon_client import PolygonClient


def _present(v: str) -> bool:
    return bool(v and v.strip())


async def poll_tradier_chain(
    tradier: TradierClient,
    symbol: str,
    out_file: Path,
    interval_sec: int = 15,
) -> None:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            exp = await tradier.nearest_expiration(symbol)
            if not exp:
                await asyncio.sleep(interval_sec)
                continue
            chain = await tradier.option_chain(symbol=symbol, expiration=exp)
            payload = {
                "_received_at": datetime.now(timezone.utc).isoformat(),
                "symbol": symbol,
                "expiration": exp,
                "count": len(chain),
                "contracts": chain,
            }
            with out_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        except Exception as e:  # noqa: BLE001
            with out_file.open("a", encoding="utf-8") as f:
                f.write(
                    json.dumps(
                        {
                            "_received_at": datetime.now(timezone.utc).isoformat(),
                            "error": str(e),
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        await asyncio.sleep(interval_sec)


async def main() -> None:
    settings = Settings.from_env()
    symbol = settings.underlying
    rt_dir = settings.data_dir / "realtime"
    rt_dir.mkdir(parents=True, exist_ok=True)

    if not _present(settings.polygon_api_key):
        raise RuntimeError("缺少 POLYGON_API_KEY，無法啟動即時採集。")
    polygon = PolygonClient(settings.polygon_api_key)

    polygon_file = rt_dir / f"polygon_trades_{symbol}.ndjson"
    tasks = [polygon.stream_trades_to_file(symbol=symbol, output_file=polygon_file)]
    if _present(settings.tradier_api_token):
        tradier = TradierClient(settings.tradier_api_token, settings.tradier_base_url)
        tradier_file = rt_dir / f"tradier_chain_{symbol}.ndjson"
        tasks.append(poll_tradier_chain(tradier=tradier, symbol=symbol, out_file=tradier_file, interval_sec=15))
    else:
        print("[INFO] 未提供 TRADIER_API_TOKEN，僅採集 Polygon 即時成交。")

    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
