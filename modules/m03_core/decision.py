"""Xếp ứng viên theo bằng chứng trong ảnh, không dùng ảnh phục hồi hoặc nhãn."""

from __future__ import annotations
from time import perf_counter
import cv2
import numpy as np

from .._image import Image, Mask
from .. import m01_quality as m
from .adaptive import blend, regional, select_reference, soft_match, haar
from .histogram import distribution
from .evaluation import compare
from .policy import profile, gains
from .transforms import channel


def illumination_range(report: dict) -> float | None:
    """Chênh sáng từ bản đồ M1 nếu có, bỏ các ô rỗng."""
    fields = report["quality_metrics"].get("maps") or {}
    z = np.asarray(fields.get("illumination", []), dtype=float)
    a = z[np.isfinite(z)]
    return float(np.ptp(np.percentile(a, [10, 90])) * 255) if a.size >= 2 else None


def settings(d: dict, before: dict, cfg: dict) -> dict:
    """Chọn một mức pha và một cấu hình CLAHE trước khi dựng ảnh."""
    model = cfg["adaptive"]
    light = illumination_range(before)
    risk = before["policy_flags"]
    high = any(risk.get(k) for k in ("noise", "jpeg", "impulse", "clipping", "blur"))
    span = max(d["light_span"] or 0, light or 0)
    scale = max(
        abs(d["mean"] - cfg["mean"][1]) / max(cfg["mean"][2] - cfg["mean"][0], 1),
        max(0, 1 - d["rms"] / cfg["std"][1]),
        max(0, span / cfg["span"][2] - 1),
    )
    alpha = 0.65 if scale >= 0.8 else 0.5 if scale >= 0.5 else 0.35 if scale >= 0.25 else 0.15
    if high:
        alpha = min(0.15, alpha)
    return dict(
        alpha=alpha,
        grid=2 if d["n"] < 4096 else model["grid"],
        clip=model["clip"] * (0.5 if high or d["rms"] >= cfg["std"][1] else 1),
        span=light,
        risk=high,
    )


def target(y: Image, a: Mask, cfg: dict) -> np.ndarray:
    choice = cfg["adaptive"]
    p = distribution(y, a)[1]
    return select_reference(choice["bank"], choice["ref"], p)


def transform(y: Image, leaf: Mask, lesion: Mask, name: str, cfg: dict, params: dict) -> Image:
    """Dùng chung phép dựng khi chọn và khi kiểm tra lại."""
    if name == "match":
        return soft_match(y, leaf, target(y, leaf, cfg))
    if name == "regional":
        return regional(y, leaf, lesion, cfg["adaptive"]["tiles"])
    if name not in ("equal", "leaf_clahe", "clahe"):
        raise ValueError("Phép không hỗ trợ")
    return channel(
        y,
        "clahe" if name == "leaf_clahe" else name,
        dict(cfg, grid=params["grid"], clip=params["clip"]),
        leaf if name == "leaf_clahe" else None,
    )


def rebuild(x: Image, y: Image, a: Mask, b: Mask, name: str, cfg: dict, params: dict) -> Image:
    if name == "identity":
        return x.copy()
    u = transform(y, a, b, name, cfg, params)
    alpha = params["alpha"]
    if name == "leaf_clahe":
        alpha = alpha * np.minimum(
            1.0, cv2.distanceTransform(a.astype("uint8"), cv2.DIST_L2, 5) / cfg["feather"]
        )
    return blend(x, y, u, alpha, True)


def evaluate_safety(w: dict, cfg: dict) -> list[str]:
    """Các giới hạn áp đồng thời, không bù rủi ro bằng điểm lợi ích."""
    bad = [k for k, v in cfg["max"].items() if w.get(k) is not None and w[k] > v]
    bad.extend(k for k, v in cfg["min"].items() if w.get(k) is not None and w[k] < v)
    if w.get("haar_ratio", 1) > cfg["max"]["noise_ratio"]:
        bad.append("haar_ratio")
    if w.get("dark_change", 0) > 0:
        bad.append("dark_change")
    return bad


def probe(x: Image, z: Image, a: Mask, b: Mask) -> dict:
    w = compare(x, z, a, b)
    v = haar(m.rgb_to_gray(x), a)
    t = haar(m.rgb_to_gray(z), a)
    dark = a & (x.max(2) <= 50)
    w.update(
        haar_before=v,
        haar_after=t,
        haar_ratio=(t + 1) / (v + 1) if v is not None else None,
        dark_pixels=int(dark.sum()),
        dark_change=int(np.count_nonzero(dark & np.any(x != z, axis=2))),
    )
    return w


def choose(
    x: Image, leaf: Mask, lesion: Mask, pre: dict, issues: list, before: dict, cfg: dict, assess
) -> tuple:
    """Sàng lọc theo mục tiêu và biên an toàn, M1 chỉ đo lại ứng viên tốt nhất."""
    y = m.rgb_to_gray(x)
    p = settings(pre, before, cfg)
    old = gains(pre, cfg)
    order = ["match"]
    if "lighting" in issues and cfg["adaptive"]["regional"]:
        order.append("regional")
    if "contrast" in issues:
        order.extend(["clahe", "leaf_clahe", "equal"])
    candidates = {}
    trials = []
    for name in order:
        params = dict(p)
        if name in ("clahe", "leaf_clahe", "equal"):
            params["alpha"] = min(p["alpha"], 0.15)
        if name == "regional":
            params["alpha"] = min(p["alpha"], 0.35)
        params["alpha"] = min(params["alpha"], cfg["adaptive"]["cap"])
        for alpha in dict.fromkeys((params["alpha"], 0.15)):
            start = perf_counter()
            params = dict(params, alpha=alpha)
            z = rebuild(x, y, leaf, lesion, name, cfg, params)
            d = profile(m.rgb_to_gray(z), leaf, cfg)
            new = gains(d, cfg)
            gains_by_issue = {k: (old[k] - new[k]) / max(old[k], 1.0) for k in issues}
            gain = float(np.mean(list(gains_by_issue.values())))
            bad = []
            if gain <= 0 or np.array_equal(z, x):
                bad.append("no_gain")
            if any(new[k] > old[k] + 1 for k in issues):
                bad.append("conflict")
            if d["distance"] >= pre["distance"] and not (
                "lighting" in issues
                and new["lighting"] < old["lighting"]
                and d["rms"] >= pre["rms"] * 0.95
            ):
                bad.append("distribution")
            row = dict(
                method=name,
                parameters=params,
                benefit=gain,
                components=gains_by_issue,
                profile=d,
                reasons=bad,
                metrics={},
                screen_ms=1000 * (perf_counter() - start),
            )
            trials.append(row)
            if not bad:
                candidates[id(row)] = z
            if bad and "no_gain" in bad:
                break
    trials.sort(key=lambda q: -q["benefit"])
    for row in trials:
        if row["reasons"]:
            continue
        z = candidates[id(row)]
        w = probe(x, z, leaf, lesion)
        row["metrics"] = w
        row["reasons"].extend(evaluate_safety(w, cfg))
        if row["reasons"]:
            continue
        measured = assess(z, True)
        f = before["policy_flags"]
        if measured["review_required"] or any(
            v and not f.get(k) for k, v in measured["policy_flags"].items()
        ):
            row["reasons"].append("M1")
        prior = m.diagnose(before["quality_metrics"], cfg["legacy"])
        if any(
            v and not prior.get(k)
            for k, v in m.diagnose(measured["quality_metrics"], cfg["legacy"]).items()
        ):
            row["reasons"].append("legacy")
        if not row["reasons"]:
            row["selected"] = True
            return z, measured, row, trials
    return x.copy(), before, None, trials
