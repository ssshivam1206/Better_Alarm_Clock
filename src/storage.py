from __future__ import annotations

import json
from pathlib import Path

from model import Alarm

DEFAULT_STORAGE_FILE = Path("alarms.json")


def load_alarms(path: Path = DEFAULT_STORAGE_FILE) -> list[Alarm]:
    if not path.exists():
        return []

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Could not read {path}: invalid JSON") from exc

    if not isinstance(payload, dict):
        raise ValueError(f"Could not read {path}: expected a JSON object")

    alarms_data = payload.get("alarms", [])
    if not isinstance(alarms_data, list):
        raise ValueError(f"Could not read {path}: 'alarms' must be a list")

    return [Alarm.from_dict(item) for item in alarms_data]


def save_alarms(alarms: list[Alarm], path: Path = DEFAULT_STORAGE_FILE) -> None:
    payload = {"alarms": [alarm.to_dict() for alarm in alarms]}
    path.parent.mkdir(parents=True, exist_ok=True)

    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp_path.replace(path)
