from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path

from soul_line_demo.engine import GameEngine, GameError


class SoulLineDemoEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.engine = GameEngine(
            db_path=Path(self.tempdir.name) / "demo.db",
            rng=random.Random(7),
        )
        self.engine.create_character("player", "測試旅人")

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_character_starts_in_city(self) -> None:
        profile = self.engine.profile("player")
        self.assertEqual(profile["current_map_id"], "starter_city")
        self.assertEqual(profile["energy"], 12)

    def test_prayer_requires_temple_and_is_daily(self) -> None:
        with self.assertRaises(GameError):
            self.engine.pray("player")
        self.engine.travel("player", "愛神神殿")
        effect = self.engine.pray("player")
        self.assertIn(effect["effect_id"], self.engine.prayers)
        with self.assertRaises(GameError):
            self.engine.pray("player")

    def test_collect_quest_can_be_reported_and_consumes_item(self) -> None:
        self.engine.travel("player", "公會")
        self.engine.accept_quest("player", "demo_clean_bottle")
        with self.engine.store.connect() as connection:
            self.engine._add_item(connection, "player", "item_clean_bottle", 1)
        progress = self.engine.quest_progress("player")[0]["progress"][0]
        self.assertEqual(progress["current_count"], 1)
        quest = self.engine.report_quest("player", "demo_clean_bottle")
        self.assertEqual(quest["quest_id"], "demo_clean_bottle")
        self.assertEqual(self.engine.inventory("player"), [])
        self.assertEqual(self.engine.profile("player")["soul"], 20)

    def test_kill_progress_is_bound_to_monster_id(self) -> None:
        self.engine.travel("player", "公會")
        self.engine.accept_quest("player", "demo_slime_patrol")
        with self.engine.store.connect() as connection:
            self.engine._advance_objective(connection, "player", "kill", "mon_small_leaf_bug", 1)
        progress = self.engine.quest_progress("player")[0]["progress"][0]
        self.assertEqual(progress["current_count"], 0)
        with self.engine.store.connect() as connection:
            self.engine._advance_objective(connection, "player", "kill", "mon_tumbleweed_slime", 1)
        progress = self.engine.quest_progress("player")[0]["progress"][0]
        self.assertEqual(progress["current_count"], 1)

    def test_ai_text_and_direct_engine_share_state(self) -> None:
        response = self.engine.parse_ai_command("player", "SL 前往 悠悠草原")
        self.assertIn("悠悠草原", response)
        self.assertEqual(self.engine.profile("player")["current_map_id"], "yoyo_grassland")

    def test_completed_single_quest_is_removed_from_board(self) -> None:
        self.engine.travel("player", "公會")
        self.engine.accept_quest("player", "demo_clean_bottle")
        with self.engine.store.connect() as connection:
            self.engine._add_item(connection, "player", "item_clean_bottle", 1)
        self.engine.report_quest("player", "demo_clean_bottle")
        available_ids = {quest["quest_id"] for quest in self.engine.list_quests("player")}
        self.assertNotIn("demo_clean_bottle", available_ids)

    def test_accepted_quest_is_removed_from_board(self) -> None:
        self.engine.travel("player", "公會")
        self.engine.accept_quest("player", "demo_clean_bottle")
        available_ids = {quest["quest_id"] for quest in self.engine.list_quests("player")}
        self.assertNotIn("demo_clean_bottle", available_ids)


if __name__ == "__main__":
    unittest.main()
