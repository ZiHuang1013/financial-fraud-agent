from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs" / "self_play_v1.example.json"
DATA_ROOT = ROOT / "data" / "self_play" / "v1"
PROMPT_ROOT = ROOT / "prompts" / "self_play" / "v1"
REPORT_ROOT = ROOT / "reports" / "self_play"


def load_config(path: Path = CONFIG_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))
