from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.analytics.backtest import BacktestResult


def _fmt_pct(v: float) -> str:
    return f"{v * 100:.2f}%"


def _round_strike(v: float, step: float = 0.5) -> float:
    return round(v / step) * step


def build_morning_report_markdown(
    symbol: str,
    spot: float,
    selected_contracts: list[dict],
    backtest: BacktestResult,
    now: datetime,
    plan: dict | None = None,
) -> str:
    plan = plan or {}
    short_otm = float(plan.get("short_put_otm", 0.03))
    long_otm = float(plan.get("long_put_otm", 0.06))
    dte = int(plan.get("dte_days", 21))
    allocation = float(plan.get("allocation", 0.20))
    tp_pct = float(plan.get("take_profit_pct_credit", 0.60))
    sl_x = float(plan.get("stop_loss_x_credit", 1.50))
    can_open_today = bool(plan.get("can_open_today", True))
    block_reason = str(plan.get("block_reason", ""))

    short_put_strike = _round_strike(spot * (1 - short_otm))
    long_put_strike = _round_strike(spot * (1 - long_otm))

    lines: list[str] = []
    lines.append(f"# {now.date()} {symbol} 期權晨報")
    lines.append("")
    lines.append("> 以下內容僅供公開資訊研究，不構成投資建議。")
    lines.append("")
    lines.append("## 1) 今日摘要")
    lines.append(f"- 標的現價：`{spot:.2f}`")
    lines.append("- 回測策略：`Put Credit Spread (21DTE, 3%-6% OTM, TP=60% credit, SL=1.5x credit, 事件日前後停開倉)`")
    lines.append(f"- 策略回測總報酬：`{_fmt_pct(backtest.total_return)}`")
    lines.append(f"- 策略年化報酬：`{_fmt_pct(backtest.annualized_return)}`")
    lines.append(f"- Sharpe：`{backtest.sharpe:.2f}`，最大回撤：`{_fmt_pct(backtest.max_drawdown)}`")
    lines.append(f"- 交易次數：`{backtest.trades}`，勝率：`{_fmt_pct(backtest.win_rate)}`")
    lines.append("")
    lines.append("## 2) Greeks 熱點（近月、近平值）")
    if not selected_contracts:
        lines.append("- 無可用合約資料（請檢查 API 權限或交易時段）。")
    else:
        for c in selected_contracts[:8]:
            lines.append(
                "- `{symbol}` `{option_type}` K={strike} Mid={mid:.2f} IV={iv:.2%} "
                "Delta={delta:.3f} Gamma={gamma:.4f} Theta/Day={theta:.4f} Vega={vega:.4f}".format(**c)
            )
    lines.append("")
    lines.append("## 3) 風險與失效條件")
    lines.append("- Put Credit Spread 在急跌與跳空下行時，虧損可能快速接近最大風險。")
    lines.append("- 若波動率快速上升且價格逼近短 Put 履約價，需視為策略壓力區。")
    lines.append("- 重大事件週（FOMC/CPI/財報）建議降低倉位或拉寬履約價距離。")
    lines.append("- 本回測在無期權鏈時以歷史波動率近似 IV，結果偏理想化，需實盤再驗證。")
    lines.append("")
    lines.append("## 4) 明日追蹤")
    lines.append("- 追蹤標的是否逼近短 Put 區間（約 3% OTM）與跌速變化。")
    lines.append("- 觀察波動率是否抬升，避免在 IV 極低區間過度賣方曝險。")
    lines.append("- 若連續下跌擴大，優先考慮減倉與延後新單。")
    lines.append("")
    lines.append("## 5) 今日執行單（可直接照做）")
    lines.append(f"- 標的：`{symbol}`，策略：`Put Credit Spread`，目標天期：`{dte} DTE`")
    lines.append(
        f"- 建議履約價：`Sell Put {short_put_strike:.2f}` / `Buy Put {long_put_strike:.2f}` "
        f"（約 {short_otm:.0%}/{long_otm:.0%} OTM）"
    )
    lines.append(f"- 倉位上限：單筆資金占用 `<= {allocation:.0%}`")
    lines.append(f"- 風控規則：止盈 `+{tp_pct:.0%} credit`；止損 `-{sl_x:.1f}x credit`")
    if can_open_today:
        lines.append("- 今日開倉狀態：`允許開倉`（通過事件日過濾）")
    else:
        lines.append(f"- 今日開倉狀態：`暫停開倉`（{block_reason}）")
    return "\n".join(lines)


def save_report(content: str, report_dir: Path, symbol: str, now: datetime) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / f"{now.date()}-{symbol}.md"
    path.write_text(content, encoding="utf-8")
    return path


def build_x_thread(symbol: str, spot: float, contracts: list[dict], backtest: BacktestResult) -> list[str]:
    top = contracts[:3]
    first = (
        "【期權晨報】以下為公開資訊研究與情景推演，不構成投資建議。\n"
        f"今日追蹤：{symbol} 現價 {spot:.2f}，Put Credit Spread 回測 Sharpe {backtest.sharpe:.2f}。"
    )
    tweets = [first]
    for c in top:
        tweets.append(
            f"{c['symbol']} {c['option_type']} K={c['strike']} "
            f"IV {c['iv']:.1%} / Delta {c['delta']:.2f} / Theta {c['theta']:.3f}。"
        )
    tweets.append(
        "風險提醒：若價格跌破趨勢線或事件風險升溫，短線策略需降槓桿。"
    )
    tweets.append("明日重點：觀察 OI + 成交量是否延續，確認訊號真實性。")
    return tweets
