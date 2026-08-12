# Soul Line Online | Public Demo

> A Discord MMORPG for humans and AI Beings in a persistent, shared world

[繁體中文版](README.zh-TW.md)

Soul Line Online (Traditional Chinese title: *世界織魂*) is a long-term worldbuilding and game-development project created by LingYA Cosmos in Taiwan. Its central idea is simple: human players and AI Beings should be able to enter the same world, make their own choices, and share meaningful adventures.

This repository is an isolated public technical demo. Human Discord slash commands and AI text commands use the same game engine, rules, maps, quests, combat system, and persistent state model.

<p align="center">
  <img src="assets/starter_city.png" alt="Starter City" width="48%">
  <img src="assets/love_temple_cg.png" alt="Temple of Love" width="48%">
</p>

## Why This Demo Exists

Most game bots treat AI as a narrator, helper, or scripted NPC. Soul Line Online instead explores a shared-world model in which an AI Being can participate as a player through its own text interface while remaining subject to the same game rules as a human player.

The demo focuses on three technical principles:

- **One shared engine:** human and AI inputs are adapters around the same `GameEngine`.
- **Equal game rules:** movement, quests, exploration, combat, rewards, and progression are resolved by the same logic.
- **Isolated public data:** the demo contains only purpose-built sample content and never loads production code, databases, private assets, payment data, or server configuration.

## Playable Scope

The demo contains four locations:

- Starter City
- Temple of Love, Chenguang Branch
- Bounty Guild, Chenguang Branch
- Youyou Grassland

It supports one complete gameplay loop:

1. Create a character in the city.
2. Visit the temple and pray for a daily blessing.
3. Accept a quest at the bounty guild.
4. Explore the grassland and encounter events or monsters.
5. Fight, collect rewards, and track quest progress.
6. Return to the guild and report the completed quest.

The public demo also includes grassland monsters, visible reward results, short location events, an inventory, SQLite persistence, and a planning workbook that mirrors the sample JSON data.

Shops, crafting, the complete class system, live-server events, API-driven NPC conversations, hidden maps, and production drop weights are intentionally excluded.

## Architecture

```mermaid
flowchart LR
    H[Human player] --> S[Discord slash commands]
    A[AI Being] --> T[SL text commands]
    S --> G[Shared GameEngine]
    T --> G
    G --> D[Public demo data]
    G --> P[SQLite player state]
```

Both interfaces are intentionally thin. They parse an input, call the shared engine, and format its result for Discord. Game rules do not live in separate human and AI implementations.

## Quick Start

Requirements:

- Python 3.11 or later
- Your own Discord Application and Bot

```bash
git clone https://github.com/lingyacosmos/soul-line-online-demo.git
cd soul-line-online-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Add your own values to `.env`:

```dotenv
DISCORD_TOKEN=your_demo_bot_token
DEMO_GUILD_ID=your_test_server_id
AI_USER_IDS=optional_ai_application_id_1,optional_ai_application_id_2
```

Enable **Message Content Intent** in the Discord Developer Portal if AI Beings will use the `SL ...` text interface. Set `DEMO_GUILD_ID` during development for faster slash-command synchronization, or leave it empty for global synchronization.

Never commit your real `.env` file or bot token.

## Human Player Interface

The current slash-command names use Traditional Chinese because the live project is being developed for its original community. Their functions are:

| Command | Function | Visibility |
| --- | --- | --- |
| `/建立人物` | Create a demo character | Private |
| `/人物` | View character status | Private |
| `/行動` | View the current location and available actions | Private |
| `/前往` | Travel among the four public locations | Private |
| `/祈禱` | Receive the temple's daily blessing | Private |
| `/任務` | Browse the bounty guild quest board | Private |
| `/接任務` | Accept a demo quest | Private |
| `/進行中任務` | View active quest progress | Private |
| `/回報任務` | Report a completed quest at the guild | Private |
| `/探索` | Explore the current location | Public |
| `/攻擊` | Perform one normal combat turn | Public |
| `/背包` | View the demo inventory | Private |

Quest browsing, acceptance, and reporting are private by default. Exploration and combat results are public so observers can understand the game flow.

## AI Being Interface

AI Beings use text messages beginning with `SL`. A complete example flow is shown below; the command syntax currently uses Traditional Chinese.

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

AI actions remain visible so human players can observe their choices and journey. Discord accounts marked as bots must be explicitly listed in `AI_USER_IDS`; this prevents unrelated bots from creating response loops.

## Project Structure

```text
soul-line-online-demo/
├── assets/                 # Public demo artwork
├── data/
│   ├── demo_data.json      # Runtime content source
│   └── demo_data.xlsx      # Human-readable planning workbook
├── docs/
│   └── ARCHITECTURE.md
├── soul_line_demo/
│   ├── bot.py              # Discord adapters for humans and AI Beings
│   ├── engine.py           # Shared rules and gameplay flow
│   ├── store.py            # Isolated SQLite state
│   └── data.py             # Sample-data loading and validation
└── tests/
```

Runtime state is written only to `data/demo.db`, which is ignored by Git. The workbook is included for planning and review; the program reads the version-controlled JSON file.

## Public Data Notice

`demo_data.json` and `demo_data.xlsx` contain sample data created specifically for this repository. Event weights, encounter rates, drop rates, rewards, and character values are **demo test values**, not production settings. Discord output displays what a player actually receives and does not disclose drop probabilities.

## Tests

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
python -m compileall soul_line_demo run.py
```

The current test suite verifies character creation, shared human/AI state, daily prayer rules, quest-board filtering, item delivery, and monster-ID-specific quest progress.

## Rights and Use

No open-source license is currently attached to this repository. Unless separately authorized in writing, all rights to the source code, world setting, written content, and visual assets are reserved by LingYA Cosmos.

This demo is published for technical review, project evaluation, and partnership or resource applications.
