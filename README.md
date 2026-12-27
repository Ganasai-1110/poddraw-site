# PodDraw site

PodDraw（Pod 抽卡）的公開頁面。隱私權政策：https://ganasai-1110.github.io/poddraw-site/privacy/

## 節目目錄

`catalog/catalog.json` 是 PodDraw App 線上更新用的節目目錄，每週一由 `.github/workflows/catalog.yml` 從 Podcast Index 公開資料自動重建（`tools/build_catalog.py`，跟 PodDraw repo 裡的同一支）。也可以在 Actions 頁手動執行。
