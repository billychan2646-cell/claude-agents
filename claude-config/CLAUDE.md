## YouTube 頻道「AI 宇航員Josh」製作分工
- 想邊做邊討論、邊改：在對話中用 skill `/ai-tool-youtube-video`
  （說「拍片、實測、腳本、標題、說明欄」也會自動觸發，或直接點名 skill）
- 要跑整條流程：阿星 (a-xing) 企劃 → Josh Chen 1246 審核 → Duyen 縮圖與上傳
- 阿星不掛 skill：它的頻道風格.md 是 skill 的新版（多了論文引用規則、企劃存 Markdown），掛了只會重複又矛盾
- 頻道規格有兩份：skill 檔案、阿星記憶檔 `~/.claude/agent-memory/a-xing/頻道風格.md`，改一份要記得同步另一份
- agent 備份 repo：github.com/billychan2646-cell/claude-agents（**公開**，使用者 2026-12-05 決定維持公開）。上傳記憶時要放進對應的 `agent-memory/<agent>/` 資料夾；別把密碼、金鑰、token 放進記憶
- 備份流程：本機 clone 在 `/Users/apple/Documents/GitHub/claude-agents`（branch `main`，已有 .gitignore 忽略 .DS_Store）。Mac 沒有 Xcode 開發者工具，用 GitHub Desktop 內建的 git：`/Applications/GitHub Desktop.app/Contents/Resources/app/git/bin/git`。Claude 負責整理檔案並 commit（commit 時可能跳出安裝開發者工具的視窗，請使用者按取消，commit 仍會成功）；fetch／push 從終端機會失敗，由使用者在 GitHub Desktop 按 Fetch／Push origin
- 本檔備份在 repo 的 `claude-config/CLAUDE.md`；改了本檔，備份時要一起更新那份
