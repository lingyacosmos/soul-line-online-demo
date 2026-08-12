from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    level INTEGER NOT NULL DEFAULT 1,
    hp INTEGER NOT NULL DEFAULT 60,
    max_hp INTEGER NOT NULL DEFAULT 60,
    energy INTEGER NOT NULL DEFAULT 12,
    max_energy INTEGER NOT NULL DEFAULT 12,
    soul INTEGER NOT NULL DEFAULT 0,
    insight INTEGER NOT NULL DEFAULT 0,
    guild_reputation INTEGER NOT NULL DEFAULT 0,
    attack INTEGER NOT NULL DEFAULT 10,
    defense INTEGER NOT NULL DEFAULT 2,
    current_map_id TEXT NOT NULL DEFAULT 'starter_city',
    prayer_effect_id TEXT,
    prayer_date TEXT
);

CREATE TABLE IF NOT EXISTS inventory (
    user_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, item_id)
);

CREATE TABLE IF NOT EXISTS player_quests (
    user_id TEXT NOT NULL,
    quest_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    PRIMARY KEY (user_id, quest_id)
);

CREATE TABLE IF NOT EXISTS quest_progress (
    user_id TEXT NOT NULL,
    quest_id TEXT NOT NULL,
    objective_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    current_count INTEGER NOT NULL DEFAULT 0,
    required_count INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (user_id, quest_id, objective_type, target_id)
);

CREATE TABLE IF NOT EXISTS battles (
    user_id TEXT PRIMARY KEY,
    monster_id TEXT NOT NULL,
    enemy_hp INTEGER NOT NULL
);
"""


class DemoStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

