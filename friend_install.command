#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "[1/4] 建立 Python 虛擬環境..."
python3 -m venv .venv

echo "[2/4] 安裝依賴..."
source .venv/bin/activate
pip install -r requirements.txt

echo "[3/4] 準備 .env..."
if [[ ! -f ".env" ]]; then
  cp .env.example .env
  echo "  - 已建立 .env，請填入你的 API Key"
else
  echo "  - 已存在 .env，略過"
fi

echo "[4/4] 重建可攜 App..."
rm -rf "期權晨報助手.app"
osacompile -o "期權晨報助手.app" "scripts/launcher.applescript"

echo ""
echo "安裝完成。"
echo "1) 請先編輯 .env 填入 POLYGON_API_KEY"
echo "2) 雙擊 期權晨報助手.app 開始使用"
