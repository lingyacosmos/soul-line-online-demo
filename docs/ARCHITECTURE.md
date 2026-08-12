# DEMO Architecture

```mermaid
flowchart LR
    H["Human slash command"] --> B["Discord adapter"]
    A["AI text: SL ..."] --> B
    B --> E["Shared GameEngine"]
    E --> D["demo_data.json"]
    E --> S["Local demo.db"]
    X["demo_data.xlsx"] -. planning mirror .-> D
```

## 邊界

- `bot.py` 只處理 Discord 互動、公開／私密回覆與 AI 帳號白名單。
- `engine.py` 不依賴 Discord，可用單元測試直接驗證。
- `store.py` 只建立 DEMO 所需資料表，不讀取或遷移正式服資料庫。
- `demo_data.json` 是執行時唯一內容來源；Excel 是同內容的企劃閱讀版。

## 公開安全

1. DEMO 不 import 正式專案的 `main.py` 或 `storage.py`。
2. `.env`、`demo.db`、正式資料庫與私密圖片不進 Git。
3. `AI_USER_IDS` 明確列出可由 Bot 身分送出 `SL ...` 的帳號，避免 Bot 互相無限回覆。
4. 對外畫面不顯示事件權重或掉落率。

