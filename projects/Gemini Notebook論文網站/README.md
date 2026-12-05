# Gemini Notebook 論文網站（Shorts）剪輯腳本

把 90 多頁台積電論文用 Gemini Notebook 做成互動網站的 Shorts，剪輯和縮圖用的腳本。
只放腳本；影片、口播、字幕、螢幕錄影、截圖與論文內容都不在這裡。

| 檔案 | 用途 |
|---|---|
| `剪輯腳本_build_cut_v3.py` | 從兩段螢幕錄影剪出 1080×1920 Shorts：開頭成果快閃、窄裁切＋慢速橫移、字幕放進 Shorts 安全區、測驗答案遮罩、燒入字幕並混入口播 |
| `剪輯腳本_去Chrome標籤.py` | 逐格偵測並補掉 Claude in Chrome 的「Scrolling down／Clicking」紅色操作標籤 |
| `make_thumbnail.py` | 產生 Shorts 封面（1080×1920，多個 A/B 版本） |

## 用法

```bash
python3 剪輯腳本_build_cut_v3.py <工作資料夾> full
python -I 剪輯腳本_去Chrome標籤.py <三版.mp4> <四版.mp4>
python make_thumbnail.py
```

## 需求

- ffmpeg（腳本裡寫死的是 imageio-ffmpeg 的路徑，換電腦請改 `FF`）
- Python：numpy、scipy（去標籤）、Pillow（縮圖）
- 腳本裡的素材路徑（`D`、`R1`、`R2`）是原本那台電腦的，換電腦後請依實際位置修改。
