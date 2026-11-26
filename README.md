# Claude Code Agents

「AI 宇航員Josh」YouTube 頻道用的 Claude Code 子代理（subagents）。

| Agent | 用途 |
|---|---|
| `a-xing` | 阿星：影片企劃、腳本、標題／說明欄／標籤／縮圖文案 |
| `duyen` | Duyen：縮圖製作與 YouTube 上傳 |
| `josh-chen-1246` | Josh Chen 1246：爆紅策略審核 |

## 安裝

把 `agents/` 裡的 `.md` 檔複製到 `~/.claude/agents/`（全域）或專案的 `.claude/agents/`。

## 記憶

`agent-memory/` 是三個 agent 的長期記憶，複製到 `~/.claude/agent-memory/` 即可沿用。
注意：記憶裡的檔案路徑（如 `C:\Users\NTPU\Desktop\github 小工具`）是原本那台電腦的，換電腦後請依實際位置修改。

## Skills

`skills/` 是自製 skill，複製到 `~/.claude/skills/` 即可使用。
