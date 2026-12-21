"""Tái tạo đúng mẫu cục bộ chỉ từ đầu ra M3 và cấu hình đã khóa."""

import cv2
import numpy as np
from .data import M3, TEMPLATE, sha
from modules.m04_core.config import locked


def restore():
    info = locked()["template"]
    if TEMPLATE.exists():
        if sha(TEMPLATE.read_bytes()) != info["sha256"]:
            raise ValueError("Đã có mẫu khác, không ghi đè")
        return
    y = np.load(M3 / info["folder"] / "03_norm_local.npy", allow_pickle=False)
    i, j = info["y"], info["x"]
    raw = cv2.imencode(".png", y[i : i + info["height"], j : j + info["width"]])[1].tobytes()
    if sha(raw) != info["sha256"]:
        raise ValueError("SHA-256 không đúng, kiểm tra nguồn hoặc bộ mã hóa")
    TEMPLATE.write_bytes(raw)


if __name__ == "__main__":
    restore()
