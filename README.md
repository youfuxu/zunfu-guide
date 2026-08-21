# 尊福祭祀商行 — SEO 內容站

嘉義在地祭祀供品供應商。壽桃壽麵、祝壽香塔、精品紙紮、罐頭塔禮籃與花卉擺設，品項與規格由專人確認。

- content/*.md — 依真實商品目錄撰寫的 SEO 長文
- posts/*.html — 文章頁；index.html + 5 分類索引；建置時同步產生 robots.txt 與 sitemap.xml
- `assets/` — style.css（暖色紅金設計系統）、logo.jpg
- `build.py` — 重跑即重建全站

官網：https://zun-fu.com/ ｜ 電話：0981-118-308 / 0912-753-700

## 內容與詢問自動化

本 repo 的正式 canonical 網址為 `https://zun-fu.com/`；GitHub Pages 可作為預覽或備份。網站目前維持無後端的靜態架構，詢問資料只在訪客瀏覽器內整理成 LINE 訊息，不寫入 GitHub 或資料庫。

### 權威資料

- `data/catalog.yml`：已確認品項與內容禁用規則。
- `data/calendar.yml`：節令日期與人工確認狀態。
- `data/service.yml`：電話、官方 LINE、地址與服務範圍。

AI 草稿只能引用上述資料，不能自行生成價格、庫存、配送保證或宗教功效。正式發布前必須由人工審核。

### 本機指令

```powershell
python tools/validate_content.py
python build.py
python -m unittest discover -s tests -v
python tools/export_site.py
python tools/generate_draft.py --event-id zhongyuan-2026 --audience family --category 中元普渡 --slug zhongyuan-2026-draft --title "2026 中元普渡供品準備指南"
```

草稿會寫入 `content/drafts/`，建置時不會發布。省略參數或使用 `--event-id next` 時，工具會優先挑選 4–8 週後、已人工確認的節令。設定 `OPENAI_API_KEY` 後，草稿工具會呼叫 Responses API；沒有 key 時會產生可供人工補寫的安全骨架。排程會以 `validate_content.py --draft` 檢查日期、品項、區域與禁用承諾，通過後才建立草稿 PR。`export_site.py` 只把公開網頁與前端資產組裝到 `_site/`。

### GitHub Actions

- `validate.yml`：Pull Request 與手動執行時檢查資料、內容、建置與測試。
- `draft-content.yml`：手動或每週排程建立草稿 Pull Request，不會直接發布。
- `deploy.yml`：只有合併到 `main` 後才建置 GitHub Pages；正式網域仍以 `zun-fu.com` 為 canonical。

草稿 workflow 可使用 GitHub Actions secret `OPENAI_API_KEY`，模型可用 repository variable `OPENAI_MODEL` 覆寫，預設為 `gpt-4.1-mini`。
