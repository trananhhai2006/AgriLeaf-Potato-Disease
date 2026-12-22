"""Khóa duy nhất của M5, kèm dấu vết cấu hình đầu vào."""

import json
from hashlib import sha256
from pathlib import Path


PATH = Path(__file__).resolve().parents[2] / "configs/m05_frequency.json"


def digest(params: dict) -> str:
    return sha256(json.dumps(params, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checked(doc: dict) -> dict:
    if not isinstance(doc, dict) or not isinstance(doc.get("parameters"), dict):
        raise ValueError("Thiếu cấu hình M5")
    p = doc["parameters"]
    if digest(p) != doc.get("sha256") or p.get("version") != "1.0":
        raise ValueError("Sai khóa M5")
    return p


def locked() -> dict:
    return checked(json.loads(PATH.read_text(encoding="utf8")))
