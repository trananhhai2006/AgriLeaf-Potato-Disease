"""Cấu hình đóng gói gồm cả tần suất để chạy trên ảnh mới không cần tập huấn luyện."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "configs/m03_histogram.json"


def digest(obj: dict) -> str:
    """Băm nội dung chuẩn hóa, bỏ qua kiểu xuống dòng."""
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checked(doc: dict) -> dict:
    """Chỉ nhận đúng phiên bản và cấu hình toàn vẹn."""
    if not isinstance(doc, dict) or not isinstance(doc.get("parameters"), dict):
        raise ValueError("Thiếu cấu hình đã khóa")
    cfg = doc["parameters"]
    if cfg.get("version") != "1.0" or digest(cfg) != doc.get("sha256"):
        raise ValueError("Sai mã băm M3")
    return cfg


@lru_cache(maxsize=1)
def locked() -> dict:
    """Nạp một lần. Giao diện thử nghiệm dùng bản sao."""
    return checked(json.loads(PATH.read_text(encoding="utf8")))
