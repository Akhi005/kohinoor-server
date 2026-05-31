"""Shared paths and JSON config helpers (stdlib only)."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROFILE_PATH = DATA / "profile.json"
CONFIG_PATH = DATA / "config.json"
CONFIG_EXAMPLE = DATA / "config.example.json"
DB_PATH = DATA / "tasks.db"


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def load_profile() -> dict:
    return load_json(PROFILE_PATH)


def load_config() -> dict:
    # On a fresh deploy the real config.json is gitignored (it holds secrets),
    # so fall back to the committed, keyless example. The API key then comes
    # from an environment variable (GROQ_API_KEY / GEMINI_API_KEY) on the host.
    if not CONFIG_PATH.exists() and CONFIG_EXAMPLE.exists():
        return load_json(CONFIG_EXAMPLE)
    return load_json(CONFIG_PATH)


def expand(p: str) -> Path:
    """Expand ~ and env vars, return a resolved absolute Path."""
    return Path(os.path.expandvars(os.path.expanduser(p))).resolve()
