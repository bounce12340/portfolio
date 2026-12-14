# 作品集原始檔

- `index.html`：頁面範本（三語文字在內嵌的 `I` 物件）
- `content/`：常見問題、課程頁、文章（faq.json、courses.json、articles.json）
- `build.py`：產生靜態網站

更新方式：修改 `src/` 後執行

    python3 -I src/build.py --out /tmp/site && cp -r /tmp/site/. ./

再 commit 推送，Cloudflare Pages 會自動部署根目錄。
