import json
from pathlib import Path
from typing import Any


def get_workspace_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_json_file(relative_path: str, fallback: Any = None) -> Any:
    file_path = get_workspace_root() / relative_path
    if not file_path.exists():
        return fallback

    try:
        with file_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return fallback


def load_text_lines(relative_path: str) -> list[str]:
    file_path = get_workspace_root() / relative_path
    if not file_path.exists():
        return []

    try:
        with file_path.open("r", encoding="utf-8") as handle:
            return [line.strip().lstrip("- ") for line in handle if line.strip()]
    except Exception:
        return []
