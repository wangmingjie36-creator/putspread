from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.analytics.greeks import bs_price


@dataclass(frozen=True)
class BacktestResult:
    total_return: float
    annualized_return: float
    sharpe: float
    max_drawdown: float
    win_rate: float
    trades: int
    equity_curve: pd.Series


def _annualized_sharpe(ret: pd.Series) -> float:
    vol = float(ret.std() * np.sqrt(252))
    if vol <= 0:
        return 0.0
    return float((ret.mean() * 252) / vol)


def _max_drawdown(equity: pd.Series) -> float:
    running_max = equity.cummax()
    drawdown = equity / running_max - 1
    return float(drawdown.min())


def run_delta_trend_backtest(
    df: pd.DataFrame,
    fee_bps: float = 1.0,
    trend_window: int = 20,
) -> BacktestResult:
    if df.empty:
        raise ValueError("歷史資料為空，無法回測。")
    px = df["close"].astype(float).copy()
    ret = px.pct_change().fillna(0.0)

    ma = px.rolling(trend_window).mean()
    signal = (px > ma).astype(int)
    position = signal.shift(1).fillna(0).astype(int)

    trades = (position.diff().abs().fillna(0) > 0).sum()
    gross = position * ret
    fees = position.diff().abs().fillna(0) * (fee_bps / 10000)
    net = gross - fees

    equity = (1 + net).cumprod()
    total_return = float(equity.iloc[-1] - 1)
    years = max(len(df) / 252, 1 / 252)
    annualized = float((equity.iloc[-1] ** (1 / years)) - 1)
    vol = float(net.std() * np.sqrt(252))
    sharpe = float((net.mean() * 252) / vol) if vol > 0 else 0.0

    running_max = equity.cummax()
    drawdown = equity / running_max - 1
    max_dd = float(drawdown.min())

    non_zero = net[net != 0]
    win_rate = float((non_zero > 0).mean()) if len(non_zero) else 0.0

    return BacktestResult(
        total_return=total_return,
        annualized_return=annualized,
        sharpe=sharpe,
        max_drawdown=max_dd,
        win_rate=win_rate,
        trades=int(trades),
        equity_curve=equity,
    )


def run_put_credit_spread_backtest(
    df: pd.DataFrame,
    dte_days: int = 21,
    short_put_otm: float = 0.03,
    long_put_otm: float = 0.06,
    allocation: float = 0.20,
    min_iv: float = 0.12,
    fee_bps: float = 2.0,
    take_profit_pct_credit: float = 0.60,
    stop_loss_x_credit: float = 1.50,
    min_credit_pct_width: float = 0.08,
    event_dates: set[str] | None = None,
    event_buffer_days: int = 1,
) -> BacktestResult:
    """以日線資料近似回測 Put Credit Spread（不重疊持倉）。"""
    if df.empty:
        raise ValueError("歷史資料為空，無法回測。")
    if dte_days < 5:
        raise ValueError("dte_days 建議至少 5。")
    if not (0 < allocation <= 1):
        raise ValueError("allocation 必須介於 0~1。")
    if not (0 < short_put_otm < long_put_otm):
        raise ValueError("需滿足 short_put_otm < long_put_otm。")
    if take_profit_pct_credit <= 0:
        raise ValueError("take_profit_pct_credit 必須大於 0。")
    if stop_loss_x_credit <= 0:
        raise ValueError("stop_loss_x_credit 必須大於 0。")
    if min_credit_pct_width < 0:
        raise ValueError("min_credit_pct_width 不可小於 0。")
    if event_buffer_days < 0:
        raise ValueError("event_buffer_days 不可小於 0。")

    px = df["close"].astype(float).reset_index(drop=True)
    if "datetime" in df.columns:
        dt = pd.to_datetime(df["datetime"], utc=True).dt.tz_convert(None).dt.normalize().reset_index(drop=True)
    else:
        dt = pd.Series(pd.date_range("2000-01-01", periods=len(px), freq="B"))
    n = len(px)
    daily_ret = pd.Series(np.zeros(n), dtype=float)
    trade_returns: list[float] = []
    trade_count = 0

    # 用 20 日年化歷史波動率作為 IV 近似，避免沒有期權鏈時無法定價。
    hv = px.pct_change().rolling(20).std() * np.sqrt(252)
    hv = hv.fillna(hv.dropna().median() if hv.notna().any() else 0.20)
    hv = hv.clip(lower=min_iv)

    event_idx: set[int] = set()
    if event_dates:
        normalized = {pd.Timestamp(d).normalize() for d in event_dates}
        for idx, d in enumerate(dt):
            if any(abs((d - e).days) <= event_buffer_days for e in normalized):
                event_idx.add(idx)

    i = 21
    r = 0.045
    while i + dte_days < n:
        if i in event_idx:
            i += 1
            continue

        s0 = float(px.iloc[i])
        sigma = float(hv.iloc[i])
        short_k = s0 * (1 - short_put_otm)
        long_k = s0 * (1 - long_put_otm)
        width = short_k - long_k
        if width <= 0:
            i += 1
            continue

        t = dte_days / 365
        short_put_price = bs_price(s=s0, k=short_k, t=t, r=r, sigma=sigma, option_type="put")
        long_put_price = bs_price(s=s0, k=long_k, t=t, r=r, sigma=sigma, option_type="put")
        credit = max(short_put_price - long_put_price, 0.0)
        if credit / width < min_credit_pct_width:
            i += 1
            continue

        exit_offset = dte_days
        realized_pnl = None
        for j in range(1, dte_days + 1):
            sj = float(px.iloc[i + j])
            sigma_j = float(hv.iloc[i + j])
            t_remain = max((dte_days - j) / 365, 1e-8)
            short_now = bs_price(s=sj, k=short_k, t=t_remain, r=r, sigma=sigma_j, option_type="put")
            long_now = bs_price(s=sj, k=long_k, t=t_remain, r=r, sigma=sigma_j, option_type="put")
            spread_now = max(short_now - long_now, 0.0)
            pnl_now = credit - spread_now

            if pnl_now >= take_profit_pct_credit * credit:
                realized_pnl = pnl_now
                exit_offset = j
                break
            if -pnl_now >= stop_loss_x_credit * credit:
                realized_pnl = pnl_now
                exit_offset = j
                break

        if realized_pnl is None:
            s_exp = float(px.iloc[i + dte_days])
            intrinsic = max(short_k - s_exp, 0.0) - max(long_k - s_exp, 0.0)
            pnl = credit - intrinsic
        else:
            pnl = realized_pnl
        max_risk = max(width - credit, 1e-8)
        trade_ret = pnl / max_risk

        fee = fee_bps / 10000
        trade_ret_after_fee = trade_ret - fee
        per_day = allocation * trade_ret_after_fee / exit_offset
        daily_ret.iloc[i + 1 : i + exit_offset + 1] = per_day

        trade_returns.append(trade_ret_after_fee)
        trade_count += 1
        i += exit_offset

    equity = (1 + daily_ret).cumprod()
    total_return = float(equity.iloc[-1] - 1)
    years = max(n / 252, 1 / 252)
    annualized = float((equity.iloc[-1] ** (1 / years)) - 1)
    sharpe = _annualized_sharpe(daily_ret)
    max_dd = _max_drawdown(equity)
    win_rate = float(np.mean(np.array(trade_returns) > 0)) if trade_returns else 0.0

    return BacktestResult(
        total_return=total_return,
        annualized_return=annualized,
        sharpe=sharpe,
        max_drawdown=max_dd,
        win_rate=win_rate,
        trades=trade_count,
        equity_curve=equity,
    )
