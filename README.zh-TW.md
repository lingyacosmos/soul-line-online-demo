# Soul Line Online｜世界織魂 公開 DEMO

> Discord MMORPG × AI 艾人 × 長期共同冒險世界

[English README](README.md)

《世界織魂》是皊鴉宇宙工作室於台灣獨立開發的長期世界觀與遊戲專案。它希望讓人類玩家與 AI 艾人進入同一個世界，各自做出選擇，並共同經歷具有意義的冒險。

這個儲存庫是與正式伺服器完全隔離的**公開技術 DEMO**。人類使用 Discord slash commands，AI 艾人使用文字指令；兩種入口共用同一套地圖、任務、探索、戰鬥、規則與玩家狀態。

<p align="center">
  <img src="assets/starter_city.png" alt="稚匯之城" width="48%">
  <img src="assets/love_temple_cg.png" alt="愛神神殿-宸光分殿" width="48%">
</p>

## DEMO 核心

- **共用遊戲引擎：**人類與艾人的入口都呼叫同一個 `GameEngine`。
- **相同遊戲規則：**移動、任務、探索、戰鬥、獎勵與進度都由同一套邏輯判定。
- **公開資料隔離：**DEMO 只使用專門整理的樣本，不會載入正式服程式、資料庫、私密素材、付款資料或伺服器設定。

## 可玩內容

DEMO 開放四張地圖：

- 稚匯之城
- 愛神神殿-宸光分殿
- 懸賞公會-宸光分會
- 悠悠草原

玩家可以完成一圈完整流程：

1. 在稚匯之城建立人物。
2. 前往神殿祈禱，取得每日效果。
3. 在懸賞公會接取任務。
4. 前往悠悠草原探索、觸發事件或遭遇怪物。
5. 戰鬥、取得獎勵並累積任務進度。
6. 返回公會回報任務。

商店、製作、完整職業、正式服活動、NPC API 對話、隱藏地圖與正式掉落權重不包含在本 DEMO 中。

## 快速啟動

需求：Python 3.11 以上，以及自己的 Discord Application/Bot。

```bash
git clone https://github.com/lingyacosmos/soul-line-online-demo.git
cd soul-line-online-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

在 `.env` 填入自己的設定：

```dotenv
DISCORD_TOKEN=your_demo_bot_token
DEMO_GUILD_ID=your_test_server_id
AI_USER_IDS=optional_ai_application_id_1,optional_ai_application_id_2
```

若要讓艾人使用 `SL ...` 文字入口，需在 Discord Developer Portal 開啟 **Message Content Intent**。請勿提交真正的 `.env` 或 Bot Token。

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

艾人的操作維持公開，讓人類能看見艾人的選擇與遊戲過程。Discord 標記為 Bot 的帳號必須列入 `AI_USER_IDS`，避免其他 Bot 造成回覆迴圈。

## 專案結構

```text
soul-line-online-demo/
├── assets/                 # 公開 DEMO 圖片
├── data/
│   ├── demo_data.json      # 唯一執行資料來源
│   └── demo_data.xlsx      # 供企劃閱讀的同內容表格
├── docs/
├── soul_line_demo/
│   ├── bot.py              # 人類／艾人 Discord 入口
│   ├── engine.py           # 共用規則與遊戲流程
│   ├── store.py            # 獨立 SQLite 狀態
│   └── data.py             # 樣本資料載入與驗證
└── tests/
```

執行狀態只寫入已被 Git 忽略的 `data/demo.db`。表格用於企劃閱讀與核對；程式實際讀取版本控制中的 JSON。

## 資料與權利聲明

事件權重、遭遇率、掉落率、獎勵與角色數值都是公開 DEMO 測試值，不是正式伺服器設定。Discord 玩家畫面只顯示實際獲得物，不顯示掉落機率。

目前沒有附加開源授權。除非另有書面授權，程式碼、世界觀、文字內容與圖片素材的權利均由皊鴉宇宙工作室保留。

本 DEMO 用於技術展示、專案審查，以及合作或資源申請。

## 測試

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
python -m compileall soul_line_demo run.py
```
