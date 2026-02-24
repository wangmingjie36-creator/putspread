<p align="center">
  <img src="assets/cover.svg" alt="Options Morning Brief Assistant Cover" width="100%" />
</p>

<h1 align="center">期權晨報助手 / Options Morning Brief Assistant</h1>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green" />
  <img alt="OS" src="https://img.shields.io/badge/OS-macOS-black?logo=apple" />
</p>

## 中文介紹

這是一個可自動生成「期權晨報」的工具，整合：

- Polygon 歷史/即時資料
- Tradier 期權鏈（可選）
- Greeks 計算（Black-Scholes）
- Put Credit Spread 回測（TP/SL + 事件日過濾）
- Markdown 報告輸出 + macOS 桌面啟動器

### 快速開始

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

在 `.env` 至少填入：

- `POLYGON_API_KEY`
- `UNDERLYING`（如 `NVDA`、`TSLA`、`SPY`）

### 快速 Demo

```bash
# 1) 健康檢查
python -m scripts.healthcheck

# 2) 跑今日晨報（以 NVDA 為例）
UNDERLYING=NVDA python -m scripts.run_morning_report

# 3) 打開報告
open reports/$(date +%F)-NVDA.md
```

### 一鍵執行

```bash
./run_daily.sh
```

### 桌面啟動（macOS）

```bash
chmod +x launch_desktop_app.command
./launch_desktop_app.command
```

---

## English Overview

This project generates a daily options morning brief with:

- Polygon historical/realtime data
- Optional Tradier option chains
- Black-Scholes Greeks
- Put credit spread backtesting (TP/SL + event-day filters)
- Markdown report output + macOS desktop launcher

### Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill at least:

- `POLYGON_API_KEY`
- `UNDERLYING` (e.g. `NVDA`, `TSLA`, `SPY`)

### Quick Demo

```bash
# 1) Environment check
python -m scripts.healthcheck

# 2) Generate report (NVDA example)
UNDERLYING=NVDA python -m scripts.run_morning_report

# 3) Open the report
open reports/$(date +%F)-NVDA.md
```

---

## Distribution

- Build friend package: `./scripts/build_friend_package.sh`
- Output zip: `dist/期權晨報助手-朋友版.zip`
- Friend setup: `./friend_install.command`

## Scheduled Run (Example)

Replace `<PROJECT_DIR>` with your local project path:

```cron
20 8 * * 1-5 cd <PROJECT_DIR> && <PROJECT_DIR>/.venv/bin/python -m scripts.run_morning_report >> <PROJECT_DIR>/logs/morning.log 2>&1
```

## Disclaimer

- This repository is for research and educational use only.
- It does not constitute investment advice.
- Backtest performance may differ from real-world trading.

## Pre-release Checklist

See `RELEASE_CHECKLIST.md` before publishing to GitHub.
