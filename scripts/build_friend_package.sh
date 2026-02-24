#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="$ROOT_DIR/dist"
PKG_DIR="$DIST_DIR/期權晨報助手-朋友版"
ZIP_PATH="$DIST_DIR/期權晨報助手-朋友版.zip"

rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR"

# 只打包必要檔案，不帶個人資料與輸出
cp -R "$ROOT_DIR/app" "$PKG_DIR/"
cp -R "$ROOT_DIR/scripts" "$PKG_DIR/"
cp "$ROOT_DIR/requirements.txt" "$PKG_DIR/"
cp "$ROOT_DIR/README.md" "$PKG_DIR/"
cp "$ROOT_DIR/.env.example" "$PKG_DIR/"
cp "$ROOT_DIR/friend_install.command" "$PKG_DIR/"
cp "$ROOT_DIR/run_daily.sh" "$PKG_DIR/"
cp "$ROOT_DIR/launch_desktop_app.command" "$PKG_DIR/"

chmod +x "$PKG_DIR/friend_install.command" "$PKG_DIR/run_daily.sh" "$PKG_DIR/launch_desktop_app.command"

rm -f "$ZIP_PATH"
cd "$DIST_DIR"
zip -r "期權晨報助手-朋友版.zip" "期權晨報助手-朋友版" >/dev/null

echo "已完成：$ZIP_PATH"
