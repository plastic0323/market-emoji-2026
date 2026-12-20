import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def read_prompt(name):
    return (ROOT / "prompts" / name).read_text(encoding="utf-8")
