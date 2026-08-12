from __future__ import annotations

import random
from datetime import date
from pathlib import Path
from typing import Any

from .data import load_demo_data
from .store import DemoStore


class GameError(RuntimeError):
    """A player-facing rule or state error."""


class GameEngine:
    def __init__(
        self,
        db_path: str | Path = "data/demo.db",
        data_path: str | Path | None = None,
        rng: random.Random | None = None,
    ):
        self.data = load_demo_data(data_path)
        self.store = DemoStore(db_path)
        self.rng = rng or random.Random()
        self.maps = {entry["map_id"]: entry for entry in self.data["maps"]}
        self.items = {entry["item_id"]: entry for entry in self.data["items"]}
        self.monsters = {entry["monster_id"]: entry for entry in self.data["monsters"]}
        self.quests = {entry["quest_id"]: entry for entry in self.data["quests"]}
        self.prayers = {entry["effect_id"]: entry for entry in self.data["prayers"]}

    def create_character(self, user_id: str, name: str) -> dict[str, Any]:
        clean_name = name.strip()
        if not 1 <= len(clean_name) <= 20:
            raise GameError("人物名稱需為 1 到 20 個字。")
        with self.store.connect() as connection:
            if connection.execute("SELECT 1 FROM players WHERE user_id = ?", (user_id,)).fetchone():
                raise GameError("你已經建立過 DEMO 人物了。")
            connection.execute(
                "INSERT INTO players (user_id, name) VALUES (?, ?)",
                (user_id, clean_name),
            )
        return self.profile(user_id)

    def profile(self, user_id: str) -> dict[str, Any]:
        player = self._player(user_id)
        return {**dict(player), "map_name": self.maps[player["current_map_id"]]["map_name"]}

    def action_panel(self, user_id: str) -> dict[str, Any]:
        player = self._player(user_id)
        current_map = self.maps[player["current_map_id"]]
        return {
            "map": current_map,
            "energy": player["energy"],
            "max_energy": player["max_energy"],
            "actions": current_map["actions"],
        }

    def travel(self, user_id: str, destination: str) -> dict[str, Any]:
        self._ensure_not_in_battle(user_id)
        map_entry = self._find_map(destination)
        with self.store.connect() as connection:
            connection.execute(
                "UPDATE players SET current_map_id = ? WHERE user_id = ?",
                (map_entry["map_id"], user_id),
            )
        return map_entry

    def pray(self, user_id: str) -> dict[str, Any]:
        player = self._player(user_id)
        current_map = self.maps[player["current_map_id"]]
        if "pray" not in current_map["actions"]:
            raise GameError("祈禱只能在愛神神殿進行。")
        today = date.today().isoformat()
        if player["prayer_date"] == today:
            raise GameError("你今天已經祈禱過了。")
        effect = self.rng.choice(list(self.prayers.values()))
        with self.store.connect() as connection:
            connection.execute(
                "UPDATE players SET prayer_effect_id = ?, prayer_date = ? WHERE user_id = ?",
                (effect["effect_id"], today, user_id),
            )
            if effect["target_stat"] == "current_energy":
                connection.execute(
                    "UPDATE players SET energy = MIN(max_energy, energy + ?) WHERE user_id = ?",
                    (int(effect["modifier_value"]), user_id),
                )
        return effect

    def list_quests(self, user_id: str) -> list[dict[str, Any]]:
        player = self._player(user_id)
        if player["current_map_id"] != "chenguang_bounty_guild":
            raise GameError("請先前往懸賞公會-宸光分會。")
        with self.store.connect() as connection:
            states = {
                row["quest_id"]: row["status"]
                for row in connection.execute(
                    "SELECT quest_id, status FROM player_quests WHERE user_id = ?", (user_id,)
                )
            }
        return [
            {**quest, "status": "available"}
            for quest in self.data["quests"]
            if quest["quest_id"] not in states
        ]

    def accept_quest(self, user_id: str, quest_query: str) -> dict[str, Any]:
        player = self._player(user_id)
        if player["current_map_id"] != "chenguang_bounty_guild":
            raise GameError("請先前往懸賞公會-宸光分會接任務。")
        quest = self._find_quest(quest_query)
        if player["level"] < quest["required_min_level"]:
            raise GameError(f"這項任務需要 LV{quest['required_min_level']}。")
        with self.store.connect() as connection:
            state = connection.execute(
                "SELECT status FROM player_quests WHERE user_id = ? AND quest_id = ?",
                (user_id, quest["quest_id"]),
            ).fetchone()
            if state:
                raise GameError("這項任務已經接取或完成。")
            connection.execute(
                "INSERT INTO player_quests (user_id, quest_id) VALUES (?, ?)",
                (user_id, quest["quest_id"]),
            )
            for objective in quest["objectives"]:
                current = 0
                if objective["objective_type"] == "collect":
                    current = self._inventory_quantity(connection, user_id, objective["target_id"])
                connection.execute(
                    """INSERT INTO quest_progress
                    (user_id, quest_id, objective_type, target_id, current_count, required_count)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        user_id,
                        quest["quest_id"],
                        objective["objective_type"],
                        objective["target_id"],
                        min(current, objective["required_count"]),
                        objective["required_count"],
                    ),
                )
        return quest

    def quest_progress(self, user_id: str) -> list[dict[str, Any]]:
        self._player(user_id)
        result: list[dict[str, Any]] = []
        with self.store.connect() as connection:
            active = connection.execute(
                "SELECT quest_id FROM player_quests WHERE user_id = ? AND status = 'active'",
                (user_id,),
            ).fetchall()
            for row in active:
                quest = self.quests[row["quest_id"]]
                progress = [
                    dict(item)
                    for item in connection.execute(
                        """SELECT objective_type, target_id, current_count, required_count
                        FROM quest_progress WHERE user_id = ? AND quest_id = ?""",
                        (user_id, row["quest_id"]),
                    )
                ]
                result.append({"quest": quest, "progress": progress})
        return result

    def report_quest(self, user_id: str, quest_query: str) -> dict[str, Any]:
        player = self._player(user_id)
        if player["current_map_id"] != "chenguang_bounty_guild":
            raise GameError("請先前往懸賞公會-宸光分會回報任務。")
        quest = self._find_quest(quest_query)
        with self.store.connect() as connection:
            state = connection.execute(
                "SELECT status FROM player_quests WHERE user_id = ? AND quest_id = ?",
                (user_id, quest["quest_id"]),
            ).fetchone()
            if not state or state["status"] != "active":
                raise GameError("你沒有正在進行這項任務。")
            progress = connection.execute(
                """SELECT objective_type, target_id, current_count, required_count
                FROM quest_progress WHERE user_id = ? AND quest_id = ?""",
                (user_id, quest["quest_id"]),
            ).fetchall()
            if any(row["current_count"] < row["required_count"] for row in progress):
                raise GameError("任務目標尚未完成。")
            for row in progress:
                if row["objective_type"] == "collect":
                    self._remove_item(connection, user_id, row["target_id"], row["required_count"])
            for reward in quest["rewards"]:
                self._grant_reward(connection, user_id, reward)
            connection.execute(
                "UPDATE player_quests SET status = 'completed' WHERE user_id = ? AND quest_id = ?",
                (user_id, quest["quest_id"]),
            )
        return quest

    def explore(self, user_id: str) -> dict[str, Any]:
        self._ensure_not_in_battle(user_id)
        player = self._player(user_id)
        current_map = self.maps[player["current_map_id"]]
        if "explore" not in current_map["actions"]:
            raise GameError("這裡目前沒有開放探索。")
        self._consume_energy(user_id, 1)

        objective_targets = self._active_objective_targets(user_id)
        kill_targets = objective_targets["kill"]
        battle_rate = 0.55 if kill_targets else 0.35
        if current_map["map_id"] == "yoyo_grassland" and self.rng.random() < battle_rate:
            target_monsters = [entry for entry in self.data["monsters"] if entry["monster_id"] in kill_targets]
            if target_monsters and self.rng.random() < 0.7:
                monster = self.rng.choice(target_monsters)
            else:
                monster = self.rng.choice(self.data["monsters"])
            with self.store.connect() as connection:
                connection.execute(
                    "INSERT OR REPLACE INTO battles (user_id, monster_id, enemy_hp) VALUES (?, ?, ?)",
                    (user_id, monster["monster_id"], monster["hp"]),
                )
            return {"kind": "battle", "monster": monster}

        collect_targets = objective_targets["collect"]
        event_candidates = []
        for entry in self.data["events"]:
            if entry["map_id"] != current_map["map_id"]:
                continue
            event = dict(entry)
            reward_ids = {
                reward.get("reward_id")
                for reward in event.get("reward_options", [])
                if reward.get("reward_type") == "item"
            }
            if collect_targets.intersection(reward_ids):
                event["weight"] = event.get("weight", 1) * 4
            event_candidates.append(event)
        event = self._weighted_choice(event_candidates)
        granted: list[dict[str, Any]] = []
        if event.get("reward_options"):
            reward = self.rng.choice(event["reward_options"])
            with self.store.connect() as connection:
                self._grant_reward(connection, user_id, reward)
            granted.append(reward)
        return {"kind": "event", "event": event, "rewards": granted}

    def attack(self, user_id: str) -> dict[str, Any]:
        player = self._player(user_id)
        with self.store.connect() as connection:
            battle = connection.execute(
                "SELECT monster_id, enemy_hp FROM battles WHERE user_id = ?", (user_id,)
            ).fetchone()
            if not battle:
                raise GameError("目前沒有進行中的戰鬥。先到悠悠草原探索吧。")
            monster = self.monsters[battle["monster_id"]]
            attack = player["attack"]
            if self._active_prayer(player, "heartflame_blessing"):
                attack = round(attack * 1.2)
            damage = max(1, attack + self.rng.randint(-2, 2))
            enemy_hp = max(0, battle["enemy_hp"] - damage)
            if enemy_hp == 0:
                connection.execute("DELETE FROM battles WHERE user_id = ?", (user_id,))
                connection.execute(
                    "UPDATE players SET soul = soul + ?, insight = insight + ? WHERE user_id = ?",
                    (monster["soul_reward"], monster["insight_reward"], user_id),
                )
                self._advance_objective(connection, user_id, "kill", monster["monster_id"], 1)
                drops = self._roll_drops(connection, user_id, monster["monster_id"])
                return {
                    "victory": True,
                    "monster": monster,
                    "damage": damage,
                    "enemy_hp": 0,
                    "player_hp": player["hp"],
                    "drops": drops,
                }

            defense = player["defense"]
            incoming = max(1, monster["attack"] - defense + self.rng.randint(-1, 1))
            if self._active_prayer(player, "rose_guard"):
                incoming = max(1, round(incoming * 0.8))
            player_hp = max(1, player["hp"] - incoming)
            connection.execute(
                "UPDATE battles SET enemy_hp = ? WHERE user_id = ?", (enemy_hp, user_id)
            )
            connection.execute("UPDATE players SET hp = ? WHERE user_id = ?", (player_hp, user_id))
        return {
            "victory": False,
            "monster": monster,
            "damage": damage,
            "enemy_hp": enemy_hp,
            "incoming": incoming,
            "player_hp": player_hp,
            "drops": [],
        }

    def inventory(self, user_id: str) -> list[dict[str, Any]]:
        self._player(user_id)
        with self.store.connect() as connection:
            rows = connection.execute(
                "SELECT item_id, quantity FROM inventory WHERE user_id = ? AND quantity > 0 ORDER BY item_id",
                (user_id,),
            ).fetchall()
        return [{**self.items[row["item_id"]], "quantity": row["quantity"]} for row in rows]

    def parse_ai_command(self, user_id: str, content: str) -> str:
        text = " ".join(content.strip().split())
        if not text.lower().startswith("sl "):
            raise GameError("艾人文字指令需以 SL 開頭。")
        parts = text.split(" ", 2)
        command = parts[1].lower()
        argument = parts[2] if len(parts) > 2 else ""

        if command in {"建立人物", "創建人物", "create"}:
            return self.format_profile(self.create_character(user_id, argument))
        if command in {"人物", "profile"}:
            return self.format_profile(self.profile(user_id))
        if command in {"行動", "action"}:
            return self.format_action_panel(self.action_panel(user_id))
        if command in {"前往", "travel"}:
            entry = self.travel(user_id, argument)
            return f"已前往「{entry['map_name']}」。\n{entry['description']}"
        if command in {"祈禱", "pray"}:
            effect = self.pray(user_id)
            return f"祈禱結果：{effect['effect_name']}\n{effect['message_text']}\n{effect['description']}"
        if command in {"任務", "quests"}:
            return self.format_quest_list(self.list_quests(user_id))
        if command in {"接任務", "acceptquest"}:
            quest = self.accept_quest(user_id, argument)
            return f"已接取：{quest['quest_name']}\n{quest['start_text']}"
        if command in {"進行中任務", "progress"}:
            return self.format_progress(self.quest_progress(user_id))
        if command in {"回報任務", "reportquest"}:
            quest = self.report_quest(user_id, argument)
            return f"任務完成：{quest['quest_name']}\n{quest['complete_text']}\n{quest['reward_text']}"
        if command in {"探索", "explore"}:
            return self.format_explore(self.explore(user_id))
        if command in {"攻擊", "attack"}:
            return self.format_attack(self.attack(user_id))
        if command in {"背包", "inventory"}:
            return self.format_inventory(self.inventory(user_id))
        if command in {"幫助", "指令", "help", "commands"}:
            return self.command_help()
        raise GameError("找不到這個 DEMO 指令。輸入「SL 幫助」查看入口。")

    def format_profile(self, profile: dict[str, Any]) -> str:
        return (
            f"{profile['name']}｜LV{profile['level']}｜{profile['map_name']}\n"
            f"HP {profile['hp']}/{profile['max_hp']}｜行動力 {profile['energy']}/{profile['max_energy']}\n"
            f"魂晶 {profile['soul']}｜靈思 {profile['insight']}｜公會聲望 {profile['guild_reputation']}"
        )

    def format_action_panel(self, panel: dict[str, Any]) -> str:
        labels = {"explore": "探索", "pray": "祈禱", "quests": "任務", "report": "回報任務"}
        actions = "、".join(labels.get(action, action) for action in panel["actions"])
        return (
            f"目前位置：{panel['map']['map_name']}\n{panel['map']['description']}\n"
            f"可用行動：{actions or '查看風景'}\n行動力：{panel['energy']}/{panel['max_energy']}"
        )

    def format_quest_list(self, quests: list[dict[str, Any]]) -> str:
        if not quests:
            return "目前沒有可顯示的任務。"
        return "任務面板\n" + "\n".join(
            f"- {quest['quest_id']}｜{quest['quest_name']}｜{quest['status']}" for quest in quests
        )

    def format_progress(self, entries: list[dict[str, Any]]) -> str:
        if not entries:
            return "目前沒有進行中的任務。"
        lines: list[str] = []
        for entry in entries:
            lines.append(entry["quest"]["quest_name"])
            for progress in entry["progress"]:
                target_name = self._target_name(progress["target_id"])
                lines.append(
                    f"  {target_name}：{progress['current_count']}/{progress['required_count']}"
                )
        return "進行中任務\n" + "\n".join(lines)

    def format_explore(self, result: dict[str, Any]) -> str:
        if result["kind"] == "battle":
            monster = result["monster"]
            return (
                f"遭遇：{monster['monster_name']}（LV{monster['level']}）\n"
                f"{monster['description']}\n輸入「SL 攻擊」迎戰。"
            )
        event = result["event"]
        rewards = ""
        if result["rewards"]:
            rewards = "\n獲得：" + "、".join(self._reward_label(reward) for reward in result["rewards"])
        return f"事件：{event['event_name']}\n{event['content']}\n{event['result_text']}{rewards}"

    def format_attack(self, result: dict[str, Any]) -> str:
        monster = result["monster"]
        if result["victory"]:
            drops = "、".join(f"{item['item_name']} x{item['quantity']}" for item in result["drops"])
            return (
                f"你對 {monster['monster_name']} 造成 {result['damage']} 點傷害，戰鬥勝利。\n"
                f"獲得魂晶 {monster['soul_reward']}、靈思 {monster['insight_reward']}"
                + (f"\n獲得物品：{drops}" if drops else "")
            )
        return (
            f"你對 {monster['monster_name']} 造成 {result['damage']} 點傷害。\n"
            f"對方剩餘 HP：{result['enemy_hp']}；你受到 {result['incoming']} 點傷害，HP {result['player_hp']}。"
        )

    def format_inventory(self, items: list[dict[str, Any]]) -> str:
        if not items:
            return "背包目前是空的。"
        return "背包\n" + "\n".join(
            f"- {item['item_name']} x{item['quantity']}｜{item['item_type']}" for item in items
        )

    @staticmethod
    def command_help() -> str:
        return (
            "SL DEMO 指令\n"
            "SL 建立人物 名稱｜SL 人物｜SL 行動｜SL 前往 地圖\n"
            "SL 祈禱｜SL 任務｜SL 接任務 任務ID｜SL 進行中任務\n"
            "SL 回報任務 任務ID｜SL 探索｜SL 攻擊｜SL 背包"
        )

    def _player(self, user_id: str):
        with self.store.connect() as connection:
            player = connection.execute("SELECT * FROM players WHERE user_id = ?", (user_id,)).fetchone()
        if not player:
            raise GameError("尚未建立 DEMO 人物。請先使用「/建立人物」或「SL 建立人物 名稱」。")
        return player

    def _ensure_not_in_battle(self, user_id: str) -> None:
        self._player(user_id)
        with self.store.connect() as connection:
            if connection.execute("SELECT 1 FROM battles WHERE user_id = ?", (user_id,)).fetchone():
                raise GameError("戰鬥尚未結束，現在不能進行這項行動。")

    def _consume_energy(self, user_id: str, amount: int) -> None:
        with self.store.connect() as connection:
            player = connection.execute("SELECT energy FROM players WHERE user_id = ?", (user_id,)).fetchone()
            if not player or player["energy"] < amount:
                raise GameError("行動力不足。")
            connection.execute("UPDATE players SET energy = energy - ? WHERE user_id = ?", (amount, user_id))

    def _find_map(self, query: str) -> dict[str, Any]:
        clean = query.strip().lower()
        if not clean:
            raise GameError("請輸入要前往的地圖。")
        matches = [
            entry
            for entry in self.data["maps"]
            if clean == entry["map_id"].lower()
            or clean in entry["map_name"].lower()
            or clean in [alias.lower() for alias in entry.get("aliases", [])]
        ]
        if len(matches) != 1:
            raise GameError("找不到唯一地圖。可用：稚匯之城、愛神神殿、懸賞公會、悠悠草原。")
        return matches[0]

    def _find_quest(self, query: str) -> dict[str, Any]:
        clean = query.strip().lower()
        if not clean:
            raise GameError("請輸入任務 ID 或名稱。")
        matches = [
            quest
            for quest in self.data["quests"]
            if clean == quest["quest_id"].lower() or clean in quest["quest_name"].lower()
        ]
        if len(matches) != 1:
            raise GameError("找不到唯一任務，請從任務面板複製任務 ID。")
        return matches[0]

    def _weighted_choice(self, entries: list[dict[str, Any]]) -> dict[str, Any]:
        if not entries:
            raise GameError("這張地圖尚未設定 DEMO 事件。")
        return self.rng.choices(entries, weights=[entry.get("weight", 1) for entry in entries], k=1)[0]

    def _active_prayer(self, player: Any, effect_id: str) -> bool:
        return player["prayer_date"] == date.today().isoformat() and player["prayer_effect_id"] == effect_id

    def _active_objective_targets(self, user_id: str) -> dict[str, set[str]]:
        targets: dict[str, set[str]] = {"collect": set(), "kill": set()}
        with self.store.connect() as connection:
            rows = connection.execute(
                """SELECT qp.objective_type, qp.target_id
                FROM quest_progress qp
                JOIN player_quests pq
                  ON pq.user_id = qp.user_id AND pq.quest_id = qp.quest_id
                WHERE qp.user_id = ? AND pq.status = 'active'
                  AND qp.current_count < qp.required_count""",
                (user_id,),
            ).fetchall()
        for row in rows:
            targets.setdefault(row["objective_type"], set()).add(row["target_id"])
        return targets

    def _roll_drops(self, connection, user_id: str, monster_id: str) -> list[dict[str, Any]]:
        granted: list[dict[str, Any]] = []
        for drop in self.data["drops"]:
            if drop["monster_id"] != monster_id or self.rng.random() >= drop["sample_rate"]:
                continue
            self._add_item(connection, user_id, drop["item_id"], drop["quantity"])
            granted.append({**self.items[drop["item_id"]], "quantity": drop["quantity"]})
        return granted

    def _grant_reward(self, connection, user_id: str, reward: dict[str, Any]) -> None:
        reward_type = reward["reward_type"]
        amount = int(reward.get("quantity", 1))
        if reward_type == "item":
            self._add_item(connection, user_id, reward["reward_id"], amount)
        elif reward_type == "soul":
            connection.execute("UPDATE players SET soul = soul + ? WHERE user_id = ?", (amount, user_id))
        elif reward_type == "insight":
            connection.execute("UPDATE players SET insight = insight + ? WHERE user_id = ?", (amount, user_id))
        elif reward_type == "guild_reputation":
            connection.execute(
                "UPDATE players SET guild_reputation = guild_reputation + ? WHERE user_id = ?",
                (amount, user_id),
            )

    def _add_item(self, connection, user_id: str, item_id: str, quantity: int) -> None:
        if item_id not in self.items:
            raise ValueError(f"Unknown demo item: {item_id}")
        connection.execute(
            """INSERT INTO inventory (user_id, item_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT(user_id, item_id) DO UPDATE SET quantity = quantity + excluded.quantity""",
            (user_id, item_id, quantity),
        )
        self._advance_objective(connection, user_id, "collect", item_id, quantity)

    def _remove_item(self, connection, user_id: str, item_id: str, quantity: int) -> None:
        current = self._inventory_quantity(connection, user_id, item_id)
        if current < quantity:
            raise GameError("回報時背包中的任務物品不足。")
        connection.execute(
            "UPDATE inventory SET quantity = quantity - ? WHERE user_id = ? AND item_id = ?",
            (quantity, user_id, item_id),
        )

    @staticmethod
    def _inventory_quantity(connection, user_id: str, item_id: str) -> int:
        row = connection.execute(
            "SELECT quantity FROM inventory WHERE user_id = ? AND item_id = ?", (user_id, item_id)
        ).fetchone()
        return int(row["quantity"]) if row else 0

    @staticmethod
    def _advance_objective(connection, user_id: str, objective_type: str, target_id: str, amount: int) -> None:
        connection.execute(
            """UPDATE quest_progress
            SET current_count = MIN(required_count, current_count + ?)
            WHERE user_id = ? AND objective_type = ? AND target_id = ?""",
            (amount, user_id, objective_type, target_id),
        )

    def _target_name(self, target_id: str) -> str:
        if target_id in self.items:
            return self.items[target_id]["item_name"]
        if target_id in self.monsters:
            return self.monsters[target_id]["monster_name"]
        return target_id

    def _reward_label(self, reward: dict[str, Any]) -> str:
        if reward["reward_type"] == "item":
            return f"{self.items[reward['reward_id']]['item_name']} x{reward.get('quantity', 1)}"
        labels = {"soul": "魂晶", "insight": "靈思", "guild_reputation": "公會聲望"}
        return f"{labels.get(reward['reward_type'], reward['reward_type'])} {reward.get('quantity', 1)}"
