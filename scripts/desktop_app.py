from __future__ import annotations

import os
import subprocess
import threading
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import messagebox, ttk


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports"


class DesktopApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("期權晨報助手")
        self.root.geometry("760x520")

        self.symbol_var = tk.StringVar(value="NVDA")
        self.status_var = tk.StringVar(value="準備就緒。")
        self.running = False

        self._build_ui()

    def _build_ui(self) -> None:
        frm = ttk.Frame(self.root, padding=12)
        frm.pack(fill="both", expand=True)

        top = ttk.Frame(frm)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="標的：").pack(side="left")
        symbol_box = ttk.Combobox(
            top,
            textvariable=self.symbol_var,
            values=["SPY", "QQQ", "NVDA", "TSLA", "AAPL", "MSFT", "META"],
            width=12,
        )
        symbol_box.pack(side="left", padx=(0, 8))
        symbol_box["state"] = "normal"

        ttk.Button(top, text="跑今日晨報", command=self.run_report).pack(side="left", padx=(0, 8))
        ttk.Button(top, text="打開今日報告", command=self.open_today_report).pack(side="left", padx=(0, 8))
        ttk.Button(top, text="打開最新報告", command=self.open_latest_report).pack(side="left")

        ttk.Label(frm, textvariable=self.status_var).pack(anchor="w", pady=(0, 8))

        self.log = tk.Text(frm, height=24, wrap="word")
        self.log.pack(fill="both", expand=True)
        self.log.insert("end", "歡迎使用期權晨報助手。\n")

    def _append_log(self, text: str) -> None:
        self.log.insert("end", text)
        self.log.see("end")

    def _run_worker(self, symbol: str) -> None:
        env = os.environ.copy()
        env["UNDERLYING"] = symbol
        cmd = [str(ROOT / ".venv" / "bin" / "python"), "-m", "scripts.run_morning_report"]

        self.root.after(0, lambda: self.status_var.set(f"正在生成 {symbol} 晨報..."))
        self.root.after(0, lambda: self._append_log(f"\n=== 開始執行 {symbol} ===\n"))
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            output = (proc.stdout or "") + (proc.stderr or "")
            self.root.after(0, lambda: self._append_log(output + "\n"))
            if proc.returncode == 0:
                self.root.after(0, lambda: self.status_var.set(f"{symbol} 晨報完成。"))
                self.root.after(0, lambda: messagebox.showinfo("完成", f"{symbol} 晨報已生成。"))
            else:
                self.root.after(0, lambda: self.status_var.set(f"{symbol} 晨報失敗。"))
                self.root.after(0, lambda: messagebox.showerror("失敗", "請查看下方日誌輸出。"))
        finally:
            self.running = False

    def run_report(self) -> None:
        if self.running:
            messagebox.showwarning("請稍候", "目前已有任務正在執行。")
            return
        symbol = self.symbol_var.get().strip().upper()
        if not symbol:
            messagebox.showwarning("缺少標的", "請輸入標的，例如 NVDA。")
            return
        self.running = True
        t = threading.Thread(target=self._run_worker, args=(symbol,), daemon=True)
        t.start()

    def open_today_report(self) -> None:
        symbol = self.symbol_var.get().strip().upper()
        report = REPORT_DIR / f"{date.today().isoformat()}-{symbol}.md"
        if not report.exists():
            messagebox.showwarning("找不到報告", f"尚未找到 {report.name}，請先執行晨報。")
            return
        subprocess.run(["open", str(report)], check=False)

    def open_latest_report(self) -> None:
        reports = sorted(REPORT_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not reports:
            messagebox.showwarning("找不到報告", "目前 reports 目錄沒有任何報告。")
            return
        subprocess.run(["open", str(reports[0])], check=False)

    def mainloop(self) -> None:
        self.root.mainloop()


def main() -> None:
    app = DesktopApp()
    app.mainloop()


if __name__ == "__main__":
    main()
