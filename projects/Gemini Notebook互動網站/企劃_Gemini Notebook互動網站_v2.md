# 企劃 v2：Gemini Notebook「make me a site」互動網站（Shorts）

- 格式：Shorts（目標約 40 秒）
- 版本：v2（2026-11-26），依 `爆紅審核_Gemini Notebook互動網站.md`（62 分）修改；原檔 `企劃_Gemini Notebook互動網站.md` 保留未動
- 狀態：**尚未拍攝**。腳本中【實測閘門】未清空前，不要定稿上傳資料包。

---

## 工具最新狀態（2026-11-26 查證）

| 項目 | 內容 | 狀態 |
|------|------|------|
| 開啟方式 | 在 notebook 聊天框輸入「make me a site」＋描述想做什麼；完成後點「Open in a new tab」開啟，也可分享 | 官方部落格確認 |
| 上線 | 2026-11-16 起全球陸續推出 | 官方確認 |
| 帳號條件 | 18 歲以上的 Gemini Notebook 使用者，**含** Google Workspace 訂閱者 | 官方確認 |
| 免費帳號能不能用 | 官方公告沒有明寫免費／付費差異；第三方報導說免費方案可用 | **待實測確認**（你的帳號類型也要確認，見下方） |
| 用量限制 | 官方說明：Gemini Notebook 用量依運算量計算，每 5 小時恢復，直到達到每週上限；網站功能沒有單獨公布次數上限 | 官方說明頁；網站專屬額度**待實測確認** |
| 平台 | 目前只有網頁版；手機 app「即將推出」 | 官方確認 |
| 名稱 | NotebookLM 已於 2026-07-16 正式改名 Gemini Notebook | 官方確認（v1 寫「待確認」，已更正） |
| 下載成 HTML | 媒體有報導，官方公告沒提 | **待實測確認** |
| 中文 prompt 產出繁中網站 | — | **待實測確認** |
| 數字可調整並重算 | — | **待實測確認** |
| 分享連結別人能不能開、要不要登入 | — | **待實測確認** |

> 帳號類型提醒：你之前說用的是「免費 Workspace」。請確認是**個人 Gmail 帳號**，還是**學校／機構的 Workspace 帳號**。這會決定影片能不能說「免費就能用」。

---

## 產出一：實測流程規劃

**測試目標**：丟 4 份開店資料進 Gemini Notebook，打一句「make me a site」，能不能做出一個**中文、能操作、能分享**的開店評估網站？

### 開啟方式
1. 用網頁版開 Gemini Notebook（原 NotebookLM）。手機 app 目前還不行。
2. 新建 notebook，加入 4 份來源：商圈、顧客訪談、廚房食安、供應商報價（模擬案例）。
3. 聊天框輸入 `make me a site` 加用途描述，送出。
4. 完成後點「Open in a new tab」，再測分享。
- 條件：18 歲以上、網頁版；帳號類型待確認。

### 測試案例（含實測閘門）

| # | 案例 | 操作／prompt | 觀察點 | 狀態 |
|---|------|-------------|--------|------|
| 1 | 基本產出（英文） | `make me a site` + startup evaluation for a potsticker shop | 成功與否、**生成等了幾秒**、結構 | 已實測：產出 5 章節網站、有 Export Brief／Reset Inputs 按鈕。**等待秒數要補記** |
| 2 | 中文網站（全片高潮） | A：中文 prompt「幫我做一個網站，用繁體中文」；B：英文 prompt 結尾加 `in Traditional Chinese` | 內文、按鈕、圖表是否都變繁中；用語是不是台灣用語 | 【實測閘門】 |
| 3 | 數字重算 | 改售價（90→100）或日單量，按 Reset Inputs | 數字有沒有即時重算 | 【實測閘門】 |
| 4 | 數字正確性 | 對照來源：126 單／日、7 分鐘、30% 抽成、NT$48.40 | 有沒有算錯或編造 | 【實測閘門】（錯了就不能在影片引用該數字） |
| 5 | 分享／下載 | 分享連結在無痕視窗＋手機開；找有沒有下載 HTML | 要不要登入、別人看不看得到；有無下載鍵 | 【實測閘門】 |
| 6 | 帳號確認 | 看右上角帳號、方案頁面 | 個人帳號還是學校／機構 Workspace | 【實測閘門】 |

### 實測閘門：結果決定腳本寫法

| 待確認 | 成功 → 口播 | 失敗 → 口播 |
|---|---|---|
| 中文網站（案例 2） | 「加一句『用繁體中文』，整個網站秒變中文。」英→中左右對比當高潮 | 「目前英文效果最好，中文我還在測，測好再發一支。」 |
| 數字重算（案例 3） | 「改個售價，它直接幫你重算。」 | 刪掉這句 |
| 分享（案例 5） | 「連結丟給合夥人就能看。」 | 若可下載 HTML：「還能下載成網頁檔。」都不行就刪 |
| 數字正確（案例 4） | 照用 126 單、7 分鐘、30% | 換成正確的數字；若是 AI 編造的，改講「這個數字我核對過是錯的」（反而是好素材） |
| 帳號（案例 6） | 個人帳號：「一般 Google 帳號就能用」 | 學校／機構帳號：「我用的是學校帳號」，不說「免費」 |

### 評分表（實測後填）
| 項目 | 評分／說明 |
|------|-----------|
| 準確度（數字是否正確） | |
| 速度（送出到完成秒數） | |
| 上手難度 | |
| 免費版限制 | |
| 價格 | 待確認帳號類型後填 |
| 中文支援 | |
| 實際省下的時間 | |

---

## 產出二：Shorts 腳本 v2（約 40 秒）

第一格規格：**無聲也看得懂的中文大字＋數字衝突**。字高至少螢幕寬 1/10、白字黑邊；角落小字「模擬案例」。全程燒入大字幕，數字用黃色。英文介面旁加中文小字（例：Export Brief＝匯出報告）。

> 第一格的「126 單」要先過案例 4 的核對。若中文網站成功，第一格改用**中文版網站**畫面。

| 時間 | 口播稿 | 畫面／螢幕錄影提示 |
|------|--------|-------------------|
| 0–2 秒 | 這間鍋貼店，一天要賣 126 單才不會倒。 | 網站「126」段落放大；大字「126單才不倒？」；角落「模擬案例」 |
| 2–5 秒 | 這整個分析網站，是 AI 用一句話幫我做的。 | 快速拉遠看到整個網站；字幕「一句話做出來的」 |
| 5–10 秒 | 我只丟了 4 份資料：商圈、顧客訪談、食安、供應商報價。 | 「4 sources」展開，四個來源名稱跳中文字幕 |
| 10–14 秒 | 打一句 make me a site，送出。 | 打字→送出→等待畫面 8 倍速；右上字幕「實際等了 __ 秒」【待實測填入】 |
| 14–22 秒 | 它自己分成五段，還把重點抓出來：排隊超過 7 分鐘客人就跑，外送平台抽 30%。 | 捲動 01–05 章節；「7 分鐘」「30%」標黃放大【案例 4 核對後才用】 |
| 22–30 秒 | 唯一的問題：我用英文問，網站就是英文。加一句「用繁體中文」，整個變中文。 | 英文版→中文版左右對比（高潮）【實測閘門：失敗改口播「中文我還在測，測好再發一支」】 |
| 30–35 秒 | 還能改售價直接重算，連結丟給合夥人就能看。網頁版就能用。 | 依實測結果擇一示範【實測閘門：重算／分享／下載 HTML，失敗的那句刪掉】；字幕「網頁版限定」＋帳號類型字幕【待確認】 |
| 35–40 秒 | 所以 90 塊的鍋貼，到底撐不撐得下去？ | 回到結論頁；字幕「想看完整做法，留言 +1 👇」；**剪接點直接接回 0 秒「一天要賣 126 單」形成循環** |

說明：
- 頻道 Shorts 結尾「想看完整做法，留言告訴我」保留為**字幕**，口播用問句收尾，才接得回開頭。
- 「遇到的問題→解法」放在 22–30 秒，不再拖到最後。
- 長度從 58 秒縮為約 40 秒。

---

## 產出三：標題／說明欄／標籤

見 `上傳資料包_Gemini Notebook互動網站_v2.md`。

---

## 延伸題（系列化）
1. 一句話把讀書筆記變成互動測驗網站
2. 公司 SOP 變新人教學網站
3. n8n「Google 商家每日評論報告」輸出丟進 Gemini Notebook，做成老闆評論儀表板（頻道獨有組合）

---

## 資料來源
- [Google 官方部落格：Gemini Notebook interactive sites](https://blog.google/innovation-and-ai/products/gemini-notebook/interactive-sites)
- [Google 官方部落格：NotebookLM is now Gemini Notebook](https://blog.google/innovation-and-ai/products/gemini-notebook/notebooklm-gemini-notebook/)
- [Google 說明：Manage your Gemini Notebook usage limits](https://support.google.com/gemininotebook/answer/17670842?hl=en)
- [Google 說明：Learn about Gemini Notebook's plans](https://support.google.com/gemininotebook/answer/16213268)
- [Google 說明：Use Gemini Notebook with a work or school Google account](https://support.google.com/gemininotebook/answer/16337734?hl=en)
- [Digital Trends：Gemini Notebook can now turn your notes into interactive websites](https://www.digitaltrends.com/computing/gemini-notebook-can-now-turn-your-notes-into-interactive-websites/)
- [FourWeekMBA：Google's Gemini Notebook Builds Sites Free](https://fourweekmba.com/ai-googles-gemini-notebook-builds-sites-free-lovable-pro-25/)（第三方）
- [數位時代：Gemini Notebook 怎麼生成網頁？](https://www.bnext.com.tw/article/93090/gemini-notebook-interactive-sites-hyrox)
