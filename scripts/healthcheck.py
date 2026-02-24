from __future__ import annotations

import asyncio

from app.config import Settings
from app.integrations.polygon_client import PolygonClient, default_date_window
from app.integrations.tradier_client import TradierClient
from app.reporting.x_client import XClient


def _present(v: str) -> bool:
    return bool(v and v.strip())


async def main() -> None:
    s = Settings.from_env()
    print("[檢查] 基本設定")
    print(f"- UNDERLYING={s.underlying}")
    print(f"- POST_TO_X={s.post_to_x}")

    if not _present(s.polygon_api_key):
        print("[失敗] 缺少必要金鑰: POLYGON_API_KEY")
        return

    print("[檢查] Polygon API")
    try:
        polygon = PolygonClient(s.polygon_api_key)
        from_date, to_date = default_date_window(days=10)
        hist = await polygon.fetch_aggregates(s.underlying, from_date=from_date, to_date=to_date)
        if hist.empty:
            raise RuntimeError("可連線但無資料，請確認標的或帳戶權限。")
        last = float(hist["close"].iloc[-1])
        print(f"[成功] Polygon 已連線，{s.underlying} 最近收盤價: {last:.2f}")
    except Exception as e:  # noqa: BLE001
        print(f"[失敗] Polygon 連線失敗: {e}")
        return

    if _present(s.tradier_api_token):
        print("[檢查] Tradier API")
        try:
            tradier = TradierClient(s.tradier_api_token, s.tradier_base_url)
            q = await tradier.quote(s.underlying)
            print(f"[成功] Tradier 已連線，回傳 symbol: {q.get('symbol', 'N/A')}")
        except Exception as e:  # noqa: BLE001
            print(f"[失敗] Tradier 連線失敗: {e}")
            return
    else:
        print("[略過] 未提供 TRADIER_API_TOKEN，將以 Polygon-only 模式執行。")

    if s.post_to_x:
        print("[檢查] X API")
        x_missing = []
        if not _present(s.x_api_key):
            x_missing.append("X_API_KEY")
        if not _present(s.x_api_secret):
            x_missing.append("X_API_SECRET")
        if not _present(s.x_access_token):
            x_missing.append("X_ACCESS_TOKEN")
        if not _present(s.x_access_token_secret):
            x_missing.append("X_ACCESS_TOKEN_SECRET")
        if x_missing:
            print(f"[失敗] POST_TO_X=true 但缺少: {', '.join(x_missing)}")
            return
        try:
            x = XClient(
                api_key=s.x_api_key,
                api_secret=s.x_api_secret,
                access_token=s.x_access_token,
                access_token_secret=s.x_access_token_secret,
            )
            user = x.verify()
            print(f"[成功] X 驗證通過，帳號: @{user}")
        except Exception as e:  # noqa: BLE001
            print(f"[失敗] X 驗證失敗: {e}")
            return

    print("[完成] 環境可用，可以開始執行晨報流程。")


if __name__ == "__main__":
    asyncio.run(main())
