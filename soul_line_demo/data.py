from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "demo_data.json"


def load_demo_data(path: str | Path | None = None) -> dict[str, Any]:
    data_path = Path(path) if path else DEFAULT_DATA_PATH
    with data_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    required = {"meta", "maps", "events", "items", "monsters", "drops", "quests", "prayers"}
    missing = required.difference(data)
    if missing:
        raise ValueError(f"Demo data is missing sections: {', '.join(sorted(missing))}")
    return data

