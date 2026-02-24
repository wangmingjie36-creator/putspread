from __future__ import annotations

import asyncio
import os
from datetime import date, datetime

import pandas as pd
import pytz

from app.analytics.backtest import run_put_credit_spread_backtest
from app.analytics.greeks import compute_greeks
from app.config import Settings
from app.integrations.polygon_client import PolygonClient, default_date_window
from app.integrations.tradier_client import TradierClient
from app.reporting.report_builder import (
    build_morning_report_markdown,
    build_x_thread,
    save_report,
)
from app.reporting.x_client import XClient


def _present(v: str) -> bool:
    return bool(v and v.strip())


def _parse_date_list(s: str | None) -> set[str]:
    if not s:
        return set()
    return {p.strip() for p in s.split(",") if p.strip()}


def _is_event_block_day(today: date, event_dates: set[str], buffer_days: int = 1) -> bool:
    if not event_dates:
        return False
    for ds in event_dates:
        d = date.fromisoformat(ds)
        if abs((today - d).days) <= buffer_days:
            return True
    return False


def _pick_atm_contracts(contracts: list[dict], spot: float, top_n: int = 8) -> list[dict]:
    def key(c: dict) -> float:
        strike = float(c.get("strike", 0.0))
        return abs(strike - spot)

    valid = [c for c in contracts if c.get("bid") is not None and c.get("ask") is not None]
    return sorted(valid, key=key)[:top_n]


def _normalize_option_type(v: str | None) -> str:
    if not v:
        return "call"
    v = v.lower()
    if "put" in v or v == "p":
        return "put"
    return "call"


async def build_contract_snapshot(
    tradier: TradierClient,
    symbol: str,
    spot: float,
    risk_free_rate: float,
) -> list[dict]:
    exp = await tradier.nearest_expiration(symbol)
    if not exp:
        return []
    chain = await tradier.option_chain(symbol=symbol, expiration=exp)
    selected = _pick_atm_contracts(chain, spot=spot, top_n=10)

    t_days = max((date.fromisoformat(exp) - date.today()).days, 1)
    t = t_days / 365
    rows: list[dict] = []
    for c in selected:
        bid = float(c.get("bid", 0.0))
        ask = float(c.get("ask", 0.0))
        mid = (bid + ask) / 2 if ask > 0 else 0.0
        strike = float(c.get("strike", 0.0))
        option_type = _normalize_option_type(c.get("option_type"))
        if mid <= 0 or strike <= 0:
            continue
        g = compute_greeks(
            s=spot,
            k=strike,
            t=t,
            r=risk_free_rate,
            option_type=option_type,
            market_price=mid,
        )
        rows.append(
            {
                "symbol": symbol,
                "expiration": exp,
                "option_type": option_type,
                "strike": strike,
                "mid": mid,
                "iv": g.iv,
                "delta": g.delta,
                "gamma": g.gamma,
                "theta": g.theta,
                "vega": g.vega,
                "rho": g.rho,
            }
        )
    return rows


async def main() -> None:
    settings = Settings.from_env()
    now = datetime.now(pytz.timezone(settings.timezone))
    symbol = settings.underlying

    if not _present(settings.polygon_api_key):
        raise RuntimeError("缺少 POLYGON_API_KEY，無法執行晨報。")
    polygon = PolygonClient(settings.polygon_api_key)

    from_date, to_date = default_date_window(days=260)
    hist = await polygon.fetch_aggregates(symbol=symbol, from_date=from_date, to_date=to_date)
    if hist.empty:
        raise RuntimeError("Polygon 歷史資料為空，請確認 API 權限與標的。")

    spot = float(hist["close"].iloc[-1])
    contracts: list[dict] = []
    if _present(settings.tradier_api_token):
        tradier = TradierClient(settings.tradier_api_token, settings.tradier_base_url)
        contracts = await build_contract_snapshot(
            tradier=tradier,
            symbol=symbol,
            spot=spot,
            risk_free_rate=settings.risk_free_rate,
        )
    else:
        print("[INFO] 未提供 TRADIER_API_TOKEN，跳過期權鏈與 Greeks 計算。")

    event_dates = _parse_date_list(os.getenv("MACRO_EVENT_DATES"))
    dte_days = 21
    short_put_otm = 0.03
    long_put_otm = 0.06
    allocation = 0.20
    take_profit_pct_credit = 0.60
    stop_loss_x_credit = 1.50
    event_buffer_days = 1

    backtest = run_put_credit_spread_backtest(
        hist,
        dte_days=dte_days,
        short_put_otm=short_put_otm,
        long_put_otm=long_put_otm,
        allocation=allocation,
        min_iv=0.12,
        fee_bps=2.0,
        take_profit_pct_credit=take_profit_pct_credit,
        stop_loss_x_credit=stop_loss_x_credit,
        min_credit_pct_width=0.08,
        event_dates=event_dates,
        event_buffer_days=event_buffer_days,
    )
    blocked = _is_event_block_day(now.date(), event_dates=event_dates, buffer_days=event_buffer_days)
    block_reason = "事件日前後風控窗口" if blocked else ""
    report_md = build_morning_report_markdown(
        symbol=symbol,
        spot=spot,
        selected_contracts=contracts,
        backtest=backtest,
        now=now,
        plan={
            "dte_days": dte_days,
            "short_put_otm": short_put_otm,
            "long_put_otm": long_put_otm,
            "allocation": allocation,
            "take_profit_pct_credit": take_profit_pct_credit,
            "stop_loss_x_credit": stop_loss_x_credit,
            "can_open_today": not blocked,
            "block_reason": block_reason,
        },
    )
    report_path = save_report(report_md, report_dir=settings.report_dir, symbol=symbol, now=now)

    out_dir = settings.data_dir / "daily"
    out_dir.mkdir(parents=True, exist_ok=True)
    hist.to_csv(out_dir / f"{now.date()}_{symbol}_history.csv", index=False)
    pd.DataFrame(contracts).to_csv(out_dir / f"{now.date()}_{symbol}_greeks.csv", index=False)
    backtest.equity_curve.to_csv(out_dir / f"{now.date()}_{symbol}_equity_curve.csv", index=True)

    print(f"[OK] 晨報已產生：{report_path}")

    if settings.post_to_x:
        if not all(
            [
                settings.x_api_key,
                settings.x_api_secret,
                settings.x_access_token,
                settings.x_access_token_secret,
            ]
        ):
            raise RuntimeError("POST_TO_X=true 但 X API 金鑰未完整設定。")
        thread = build_x_thread(symbol=symbol, spot=spot, contracts=contracts, backtest=backtest)
        x = XClient(
            api_key=settings.x_api_key,
            api_secret=settings.x_api_secret,
            access_token=settings.x_access_token,
            access_token_secret=settings.x_access_token_secret,
        )
        ids = x.post_thread(thread)
        print(f"[OK] X thread 已送出，共 {len(ids)} 則。")


if __name__ == "__main__":
    asyncio.run(main())
