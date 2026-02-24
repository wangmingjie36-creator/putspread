#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "scripts/launcher.applescript" ]]; then
  echo "[錯誤] 找不到 scripts/launcher.applescript"
  exit 1
fi

osascript "scripts/launcher.applescript"
