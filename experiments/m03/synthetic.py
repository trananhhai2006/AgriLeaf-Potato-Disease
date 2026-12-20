"""Suy giảm giả lập theo mã nguồn, không ghi ảnh vào dữ liệu."""

from hashlib import sha256
import cv2
import numpy as np

from modules._image import Image

SEED = 45603
TYPES = (
    "dark",
    "bright",
    "contrast",
    "uneven",
    "shadow",
    "highlight",
    "gamma",
    "uneven_gaussian",
    "uneven_impulse",
    "uneven_jpeg",
    "uneven_blur",
)
LEVELS = {
    "dark": [0.8, 0.6, 0.4],
    "bright": [1.2, 1.45, 1.7],
    "contrast": [0.8, 0.55, 0.3],
    "uneven": [0.2, 0.4, 0.6],
    "shadow": [0.25, 0.5, 0.75],
    "highlight": [0.25, 0.5, 0.75],
    "gamma": [1.25, 1.6, 2.2],
    "uneven_gaussian": [3, 7, 14],
    "uneven_impulse": [0.002, 0.01, 0.03],
    "uneven_jpeg": [65, 35, 12],
    "uneven_blur": [0.7, 1.4, 2.4],
}


def degrade(rgb: Image, uid: str, kind: str, level: int) -> Image:
    """Tạo đúng một biến thể từ RGB M2. Cùng nguồn có cùng vị trí bóng."""
    if kind not in TYPES or level not in (0, 1, 2):
        raise ValueError("Sai loại hoặc mức suy giảm")
    rng = np.random.default_rng(int(sha256(f"{SEED}/{uid}".encode()).hexdigest()[:16], 16))
    i, j = np.indices(rgb.shape[:2], dtype=np.float32)
    y, x = i / rgb.shape[0], j / rgb.shape[1]
    u, v = rng.uniform(0.28, 0.72, 2)
    spot = np.exp(-((x - u) ** 2 + (y - v) ** 2) / 0.041)[..., None]
    field = (2 * x - 1 if rng.integers(2) else 2 * y - 1)[..., None]
    a = rgb.astype("float32")
    k = LEVELS[kind][level]
    if kind in ("dark", "bright"):
        a *= k
    elif kind == "contrast":
        a = 127.5 + k * (a - 127.5)
    elif kind == "gamma":
        a = 255 * (a / 255) ** k
    elif kind in ("shadow", "highlight"):
        a += k * spot * (-a if kind == "shadow" else 255 - a)
    else:
        a *= 1 + LEVELS["uneven"][level] * field
        if kind == "uneven_gaussian":
            a += rng.normal(0, k, a.shape)
        elif kind == "uneven_impulse":
            z = rng.random(x.shape)
            a[z < k / 2] = 0
            a[z > 1 - k / 2] = 255
        elif kind == "uneven_blur":
            a = cv2.GaussianBlur(a, (0, 0), k)
    out = np.rint(a).clip(0, 255).astype("uint8")
    if kind == "uneven_jpeg":
        ok, buf = cv2.imencode(
            ".jpg", cv2.cvtColor(out, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, k]
        )
        if not ok:
            raise OSError("Không mã hóa được")
        return cv2.cvtColor(cv2.imdecode(buf, 1), cv2.COLOR_BGR2RGB)
    return out
