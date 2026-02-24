# GitHub 發布前檢查清單

## 安全

- [ ] `.env` 未被提交
- [ ] 沒有任何 API Key 出現在程式碼或文件
- [ ] 不含個人本機路徑或私人帳號資訊

## 專案整潔

- [ ] `data/`、`reports/`、`logs/`、`.venv/` 未被提交
- [ ] `dist/` 與打包產物（`.zip`、`.app`）未被提交
- [ ] `README.md` 可讓新使用者 5 分鐘內跑起來

## 法務與聲明

- [ ] `LICENSE` 已存在（MIT）
- [ ] README 內含「非投資建議」聲明

## 發布步驟

```bash
git init
git add .
git status
git commit -m "Initial open-source release"
```

（可選）推送到 GitHub：

```bash
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```
