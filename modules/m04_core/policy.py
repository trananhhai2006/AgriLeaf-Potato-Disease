"""Điều phối không sử dụng lớp bệnh hoặc ảnh đối chứng."""

from __future__ import annotations
from time import perf_counter
import cv2
import numpy as np
from .._image import Image, Mask
from ..m01_quality import rgb_to_gray
from .filters import apply
from .evaluation import gradient, colors, structure
from .noise_analysis import analyze, classify


def blend(x: Image, u: Image, alpha: float | np.ndarray) -> Image:
    """Dùng cùng dịch chuyển độ sáng cho ba kênh và chặn theo miền màu."""
    y = rgb_to_gray(x)
    k = np.asarray(alpha, dtype="float32")
    if (
        k.shape not in ((), y.shape)
        or not np.isfinite(k).all()
        or k.min() < 0
        or k.max() > 1
        or u.shape != y.shape
    ):
        raise ValueError("Sai hệ số hoặc kích thước")
    d = np.rint((u.astype("float32") - y) * k).astype("int16")
    d = np.clip(d, -x.min(2).astype("int16"), 255 - x.max(2).astype("int16"))
    return (x + d[..., None]).astype("uint8")


def weights(x: Image, a: Mask, b: Mask) -> np.ndarray:
    """Giảm độ mạnh tại biên, vùng ứng viên và mô tối, chuyển tiếp liên tục."""
    g = gradient(rgb_to_gray(x))
    strength = 1 - 0.4 * np.minimum(1, g / 300)
    distance = cv2.distanceTransform((~b).astype("uint8"), 2, 3)
    rim = cv2.distanceTransform(a.astype("uint8"), 2, 3) + cv2.distanceTransform(
        (~a).astype("uint8"), 2, 3
    )
    strength *= 0.65 + 0.35 * np.minimum(distance / 5, 1)
    strength *= 0.65 + 0.35 * np.minimum(rim / 5, 1)
    return strength * np.clip((x.max(2).astype("float32") - 50) / 55, 0, 1)


def options(kind: str, d: dict, cfg: dict) -> list[dict]:
    """Số phép dựng hữu hạn, cường độ đặt theo chỉ báo trên ảnh đang xét."""
    s = d["sigma"]
    if kind in ("impulse", "random"):
        k = 5 if d["extreme"] > 0.07 else 3
        return [dict(name="switch", k=k, alpha=1.0), dict(name="switch", k=3, alpha=0.75)]
    a = cfg["alpha"] if s >= 12 else min(0.5, cfg["alpha"])
    k = 3 if s < 14 else 5 if s < 29 else 7
    ans = [
        dict(name="guided", k=k, eps=max(25, s * s), alpha=a),
        dict(name="bilateral", k=k, color=max(12, 2 * s), space=2, alpha=a),
    ]
    if cfg["family"] == "bilateral":
        ans.reverse()
    if cfg["family"] == "gaussian":
        ans.insert(
            0, dict(name="gaussian", k=k, sigma=0.5 if s < 14 else 0.8 if s < 29 else 1.2, alpha=a)
        )
    return ans[:2]


def build(
    x: Image,
    a: Mask,
    b: Mask,
    kind: str,
    params: dict,
    salt: Mask,
    random: Mask,
    protect: bool = True,
) -> tuple[Image, Mask]:
    p = dict(params)
    alpha = p.pop("alpha")
    bad = (
        (salt | random if kind == "random" else salt)
        if kind in ("impulse", "random", "mixed")
        else np.zeros_like(a)
    )
    base = x.copy()
    if bad.any():
        k = p["k"] if p["name"] == "switch" else 3
        base[bad] = cv2.medianBlur(x, k)[bad]
    if p["name"] == "switch":
        return cv2.addWeighted(base, alpha, x, 1 - alpha, 0.0), bad
    u = apply(rgb_to_gray(base), **p)
    return blend(base, u, alpha * weights(base, a, b) if protect else alpha), bad


def reject(w: dict, cfg: dict) -> list[str]:
    """Điều kiện an toàn là quyền phủ quyết, không bù bằng điểm phục hồi."""
    errors = []
    for key, limit in cfg["min"].items():
        if w.get(key) is not None and w[key] < limit:
            errors.append(key)
    for key, limit in cfg["max"].items():
        if w.get(key) is not None and w[key] > limit:
            errors.append(key)
    if w["reduction"] < cfg["gain"]:
        errors.append("no_reduction")
    return errors


def choose(x: Image, a: Mask, b: Mask, info: tuple, cfg: dict, blocked: bool = False) -> tuple:
    """Chỉ xét ứng viên khi có bằng chứng. Dừng ở lựa chọn ưu tiên vượt mọi hàng rào."""
    d, salt, random = info
    kind = classify(d, cfg["thresholds"])
    trials = []
    filter_ms = 0.0
    measure_ms = 0.0
    if not blocked and kind != "uncertain":
        for p in options(kind, d, cfg):
            start = perf_counter()
            z, bad = build(x, a, b, kind, p, salt, random)
            filter_ms += 1000 * (perf_counter() - start)
            start = perf_counter()
            after = analyze(rgb_to_gray(z))[0]
            signal = {"random": "isolated", "impulse": "extreme"}.get(kind, "sigma")
            w = dict(
                **colors(x, z, a, b),
                **structure(x, z, a, b, bad),
                reduction=1 - after[signal] / max(d[signal], 1e-8),
            )
            reasons = reject(w, cfg)
            if kind == "mixed" and after["extreme"] >= d["extreme"]:
                reasons.append("residual_impulses")
            trials.append(dict(parameters=p, metrics=w, reasons=reasons))
            measure_ms += 1000 * (perf_counter() - start)
            if not reasons:
                return z, p, after, trials, filter_ms, measure_ms
    return x.copy(), dict(name="identity", k=1, alpha=0.0), d, trials, filter_ms, measure_ms
