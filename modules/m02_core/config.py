"""Tham số M2 được khóa trước khi đánh giá. Không tải dữ liệu nghiên cứu."""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "configs/m02_processing.json"


def digest(settings: dict) -> str:
    """Băm cả quy tắc ra quyết định, độc lập khoảng trắng và xuống dòng."""
    return sha256(json.dumps(settings, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checked(document: dict) -> dict:
    """Kiểm tra dấu khóa, từ chối cả tham số thử chứa số không hữu hạn."""
    if not isinstance(document, dict) or not isinstance(document.get("parameters"), dict):
        raise ValueError("Thiếu cấu hình")
    cfg = document["parameters"]
    if cfg.get("version") != "2.0" or digest(cfg) != document.get("sha256"):
        raise ValueError("Sai phiên bản hoặc mã băm M2")
    return cfg


@lru_cache(maxsize=1)
def _load() -> dict:
    return checked(json.loads(PATH.read_text(encoding="utf8")))


def settings() -> dict:
    """Bản sao để người dùng có thể thử trong bộ nhớ."""
    return deepcopy(_load())


def choose(config: dict | None) -> dict:
    """Chỉ nhận cấu hình có cấu trúc cùng phiên bản."""
    base = _load()
    if config is None:
        return base
    def validate(a: dict, b: dict) -> None:
        if not isinstance(b, dict) or a.keys() != b.keys():
            raise ValueError("Sai cấu trúc cấu hình M2")
        for key, value in a.items():
            x = b[key]
            if isinstance(value, dict):
                validate(value, x)
            elif type(value) in (int, float):
                if type(x) not in (float, int) or not math.isfinite(x):
                    raise ValueError(key)
            elif not isinstance(x, type(value)):
                raise ValueError(key)
    validate(base, config)
    if config["version"] != base["version"]:
        raise ValueError("Sai phiên bản")
    digest(config)
    return config
