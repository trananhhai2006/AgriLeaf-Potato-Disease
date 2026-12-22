"""Bằng chứng độc lập ở nhiều thang đo. Không dùng nhãn ảnh."""

import cv2
import numpy as np
from .._image import Image, Mask


def impulses(x: Image, salt: Mask, isolated: Mask) -> tuple[Mask, Mask]:
    """Kiểm tra đồng thuận ba kênh, độ lệch màu lân cận và quy mô cụm."""
    candidates = salt | isolated
    if not candidates.any():
        return salt, isolated
    local = cv2.medianBlur(x, 3)
    rgb = x[candidates].astype("int16")
    around = local[candidates].astype("int16")
    delta = rgb - around
    signed = (delta.min(1) > 20) | (delta.max(1) < -20)
    neutral = np.ptp(rgb, axis=1) <= 3
    shift = np.ptp(delta, axis=1) > 9
    # Giữ ứng viên ở vùng ít màu nếu có tương phản cực mạnh, không nhận mọi vùng trắng.
    support = neutral & signed & (shift | (np.abs(delta).min(1) > 65))
    mask = np.zeros_like(salt)
    mask[candidates] = support
    _, index, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"), connectivity=8)
    mask &= stats[index, cv2.CC_STAT_AREA] <= 16
    return mask & salt, mask & isolated


def evidence(x: Image, info: tuple) -> tuple[dict, Mask, Mask]:
    """Ước lượng DCT trên ô phẳng, đối chiếu Haar và số điểm xung nhất quán."""
    d, s, r = info
    a, b = impulses(x, s, r)
    f = d["flat_sigma"]
    return (
        dict(
            flat=f,
            global_sigma=d["sigma"],
            haar=d["haar"],
            residual=d["residual_mad"],
            salt_rate=float(a.mean()),
            random_rate=float(b.mean()),
            support=int(a.sum() + b.sum()),
            consensus=min(f, d["sigma"], d["haar"]),
            ratio=f / max(d["sigma"], 0.25),
        ),
        a,
        b,
    )


def detect(e: dict, p: dict) -> str:
    """Khi không đủ bằng chứng trả về trạng thái chưa chắc chắn."""
    gauss = e["consensus"] >= p["floor"] and e["ratio"] >= p["fraction"]
    salt = e["salt_rate"] >= p["extreme"]
    random = e["random_rate"] >= p["isolated"] and e["random_rate"] > 2 * e["salt_rate"]
    if gauss and max(e["salt_rate"], e["random_rate"]) >= p["mixed"]:
        if e["flat"] >= p["mix_floor"]:
            return "mixed"
        return "random" if random else "impulse"
    if salt or random:
        return "random" if random else "impulse"
    return "gaussian" if gauss else "uncertain"
