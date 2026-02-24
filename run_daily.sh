#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"
LOG_DIR="$ROOT_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/morning_$(date +%F).log"

on_error() {
  local exit_code=$?
  echo "[失敗] 任務中止（exit=${exit_code}）。請查看日誌：$LOG_FILE"
}
trap on_error ERR

echo "[開始] $(date '+%F %T') 啟動每日流程" | tee -a "$LOG_FILE"

if [[ ! -d ".venv" ]]; then
  echo "[錯誤] 找不到 .venv，請先執行 python3 -m venv .venv"
  exit 1
fi

source ".venv/bin/activate"
echo "[步驟] 執行健康檢查..." | tee -a "$LOG_FILE"
python -m scripts.healthcheck 2>&1 | tee -a "$LOG_FILE"

echo "[步驟] 生成晨報..." | tee -a "$LOG_FILE"
python -m scripts.run_morning_report 2>&1 | tee -a "$LOG_FILE"

latest_report="$(ls -1t "$ROOT_DIR/reports/"*.md 2>/dev/null | head -n 1 || true)"
if [[ -n "$latest_report" ]]; then
  echo "[完成] 已產生報告：$latest_report" | tee -a "$LOG_FILE"
  open "$latest_report" >/dev/null 2>&1 || true
else
  echo "[警告] 未找到報告檔（請檢查 run_morning_report 輸出）。" | tee -a "$LOG_FILE"
fi
