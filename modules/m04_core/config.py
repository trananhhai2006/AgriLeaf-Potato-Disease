"""Khóa thuật toán và mẫu, độc lập với mã nghiên cứu."""

import json
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "configs/m04_spatial_filter.json"
TEMPLATE = ROOT / "data/template.png"


def digest(p: dict) -> str:
    return sha256(json.dumps(p, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checked(doc: dict) -> dict:
    """Kiểm tra tính toàn vẹn của cấu hình truyền vào."""
    if (
        not isinstance(doc, dict)
        or not isinstance(doc.get("parameters"), dict)
        or doc["parameters"].get("version") != "1.0"
        or digest(doc["parameters"]) != doc.get("sha256")
    ):
        raise ValueError("Sai khóa M4")
    return doc["parameters"]


@lru_cache(1)
def locked() -> dict:
    return checked(json.loads(PATH.read_text(encoding="utf8")))


@lru_cache(1)
def template() -> np.ndarray:
    """Đọc mẫu một lần và xác minh mã băm trước khi khớp."""
    raw = TEMPLATE.read_bytes()
    if sha256(raw).hexdigest() != locked()["template"]["sha256"]:
        raise ValueError("Mẫu khác cấu hình")
    t = cv2.imdecode(np.frombuffer(raw, "uint8"), cv2.IMREAD_GRAYSCALE)
    t.flags.writeable = False
    return t
