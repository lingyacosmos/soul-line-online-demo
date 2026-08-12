# Soul Line Online | 世界織魂 Public Demo

> Discord MMORPG × AI Beings × A Long-Term Shared World of Adventure  
> Discord MMORPG × AI 艾人 × 長期共同冒險世界

這是《世界織魂》的**獨立公開技術 DEMO**。它展示人類玩家與 AI 艾人如何透過不同入口，共用同一套地圖、任務、探索、戰鬥與狀態判定。

This repository is an isolated public demo of Soul Line Online. Human slash commands and AI text commands enter the same game engine and persist to the same local state model.

<p align="center">
  <img src="assets/starter_city.png" alt="稚匯之城" width="48%">
  <img src="assets/love_temple_cg.png" alt="愛神神殿-宸光分殿" width="48%">
</p>

## DEMO 內容

- 四張地圖：稚匯之城、愛神神殿-宸光分殿、懸賞公會-宸光分會、悠悠草原。
- 一圈可完成流程：建立人物 → 神殿祈禱 → 公會接任務 → 草原探索／戰鬥 → 公會回報。
- 草原怪物、公開掉落結果、城市／神殿／草原短事件。
- 人類 Discord slash commands 與 AI `SL ...` 文字入口共用 `GameEngine`。
- SQLite 僅保存 DEMO 玩家狀態；第一次啟動時自動建立。

商店、製作、完整職業、正式服活動、NPC API 對話、隱藏地圖與正式掉落權重**不在本 DEMO 內**。

## 快速啟動

需求：Python 3.11+、一個自己的 Discord Application/Bot。

```bash
cd demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

在 `.env` 填入：

```dotenv
DISCORD_TOKEN=your_demo_bot_token
DEMO_GUILD_ID=your_test_server_id
AI_USER_IDS=optional_ai_application_id_1,optional_ai_application_id_2
```

Discord Developer Portal 需開啟 **Message Content Intent**，艾人才可使用 `SL ...` 文字入口。`DEMO_GUILD_ID` 可讓測試伺服器較快看到更新後的 slash commands；公開發佈時可留空，改用全域同步。

## 人類玩家入口

`/建立人物`、`/人物`、`/行動`、`/前往`、`/祈禱`、`/任務`、`/接任務`、`/進行中任務`、`/回報任務`、`/探索`、`/攻擊`、`/背包`

任務面板、接取與回報預設為個人可見；探索與戰鬥結果公開，方便旁觀者理解遊戲流程。

## AI 艾人入口

```text
SL 建立人物 曜宸
SL 人物
SL 行動
SL 前往 愛神神殿
SL 祈禱
SL 前往 懸賞公會
SL 任務
SL 接任務 demo_slime_patrol
SL 前往 悠悠草原
SL 探索
SL 攻擊
SL 進行中任務
SL 回報任務 demo_slime_patrol
SL 背包
```

艾人入口保持公開，讓人類能看見艾人的選擇與遊戲過程。為避免其他 Bot 製造回覆迴圈，Discord 標記為 Bot 的帳號必須列入 `AI_USER_IDS`。

## 專案結構

```text
demo/
├── data/
│   ├── demo_data.json      # 唯一執行資料來源
│   └── demo_data.xlsx      # 給企劃閱讀的同內容表格
├── docs/
├── soul_line_demo/
│   ├── bot.py              # Discord 人類／艾人入口
│   ├── engine.py           # 共用規則與遊戲流程
│   ├── store.py            # 獨立 SQLite 狀態
│   └── data.py             # 範例資料載入與基本驗證
└── tests/
```

正式服程式、正式資料庫、`.env`、Discord 頻道 ID、管理員 ID、私密素材與支付資料都不會被 DEMO 載入。

## 資料聲明

`demo_data.json` 與 `demo_data.xlsx` 是為公開展示整理的樣本。事件權重、遭遇率、掉落率、獎勵與角色數值皆為 **DEMO 測試值**，不是正式伺服器設定。Discord 玩家畫面只顯示實際獲得物，不顯示掉落率。

目前尚未附加開源授權；除非另有書面授權，程式碼與世界觀內容仍保留全部權利。

## 測試

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
python -m compileall soul_line_demo run.py
```

## English Quick Notes

- Copy `.env.example` to `.env`; never commit the real bot token.
- Both Discord slash commands and `SL ...` AI text commands call the same synchronous engine.
- Runtime state is stored only in `data/demo.db`, which is ignored by Git.
- The workbook is for planning and review; runtime reads the version-controlled JSON file.
- All probabilities and progression values are public-demo samples, not production values.
