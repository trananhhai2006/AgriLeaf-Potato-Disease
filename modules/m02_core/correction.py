"""Ứng viên Gamma, đo bảo toàn và kiểm tra với chính sách chất lượng M1."""
from __future__ import annotations

import cv2
import numpy as np

from .. import m01_quality as m
from .._image import Image, Mask, check_image
from .point_operations import GAMMAS, make_lut, gamma_correct, _check_mask
from .leaf import segment

TABLES = {g: make_lut(gamma_correct, g) for g in GAMMAS}
SPACES = {"Y": (cv2.COLOR_RGB2YCrCb, cv2.COLOR_YCrCb2RGB, 0),
          "L": (cv2.COLOR_RGB2LAB, cv2.COLOR_LAB2RGB, 0),
          "V": (cv2.COLOR_RGB2HSV, cv2.COLOR_HSV2RGB, 2)}


def correct(rgb: Image, gamma: float, space: str) -> Image:
    """Đổi RGB trực tiếp hoặc một kênh sáng. Đồng nhất trả bản sao chính xác."""
    check_image(rgb, rgb=True)
    if space not in ("RGB", *SPACES):
        raise ValueError("Không gian màu không hỗ trợ")
    if isinstance(gamma, (bool, np.bool_)):
        raise ValueError("Gamma cần là số thực dương")
    table = TABLES[gamma] if gamma in TABLES else make_lut(gamma_correct, gamma)
    if gamma == 1:
        return rgb.copy()
    if space == "RGB":
        return cv2.LUT(rgb, table)
    forward, reverse, channel = SPACES[space]
    converted = cv2.cvtColor(rgb, forward)
    converted[..., channel] = cv2.LUT(converted[..., channel], table)
    return cv2.cvtColor(converted, reverse)


def candidates(gray: Image, leaf: Mask, cfg: dict) -> list[dict]:
    """Ước lượng toàn bộ mười ứng viên bằng hai biểu đồ cố định trước khi đổi màu."""
    check_image(gray)
    _check_mask(leaf)
    if leaf.shape != gray.shape:
        raise ValueError("Sai kích thước")
    global_hist = m.histogram(gray) / gray.size
    n = int(leaf.sum())
    local_hist = np.bincount(gray[leaf], minlength=256) / n if n else None
    rows = []
    for g, lut in TABLES.items():
        u = float(global_hist @ lut/255)
        v = float(local_hist @ lut/255) if n else None
        rows.append(dict(gamma=g, global_mean=u, leaf_mean=v,
                         global_error=abs(u-cfg["global_target"]),
                         leaf_error=abs(v-cfg["leaf_target"]) if n else None))
    return rows


def distances(rgb: Image, out: Image, mask: Mask) -> dict:
    """ΔE76, sai sắc, mức cắt và biên tại đúng tọa độ. Không dùng nền đen."""
    check_image(rgb, rgb=True)
    check_image(out, rgb=True)
    _check_mask(mask)
    if out.shape != rgb.shape or rgb.shape[:2] != mask.shape or not mask.any():
        raise ValueError("Cần hai ảnh cùng kích thước và vùng đo khác rỗng")
    def values(x: Image) -> tuple:
        lab = cv2.cvtColor(x.astype("float32")/255, cv2.COLOR_RGB2LAB)[mask]
        hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV)[mask].astype("float32")
        u = m.rgb_to_gray(x)
        grad = cv2.magnitude(cv2.Sobel(u, cv2.CV_32F, 1, 0), cv2.Sobel(u, cv2.CV_32F, 0, 1))
        lap = cv2.Laplacian(u, cv2.CV_32F)
        return lab, hsv, grad, lap, float(((x[mask] == 0) | (x[mask] == 255)).mean())
    lab, hsv, g, n, clip = values(rgb)
    lab2, hsv2, g2, n2, clip2 = values(out)
    core = cv2.erode(mask.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)
    if not core.any():
        core = mask
    smooth, strong = np.percentile(g[core], [25, 90])
    edges = core & (g >= strong)
    flat = core & (g <= smooth)
    d = lab2-lab
    hd = np.abs(hsv[:, 0]-hsv2[:, 0])
    chromatic = (hsv[:, 1] >= 20) & (hsv2[:, 1] >= 20)
    return dict(delta_e=float(np.linalg.norm(d, axis=1).mean()),
                delta_ab=float(np.linalg.norm(d[:, 1:], axis=1).mean()),
                delta_l=float(np.abs(d[:, 0]).mean()),
                hue_shift=float(2*np.minimum(hd, 180-hd)[chromatic].mean()) if chromatic.any() else None,
                sat_shift=float(np.abs(hsv2[:, 1]-hsv[:, 1]).mean()),
                clip_gain=clip2-clip, clip_before=clip, clip_after=clip2,
                gradient_ratio=float((g2[core].mean()+1)/(g[core].mean()+1)),
                edge_ratio=float((g2[edges].mean()+1)/(g[edges].mean()+1)),
                noise_ratio=float((np.abs(n2[flat]).mean()+1)/(np.abs(n[flat]).mean()+1)))


def propose(rows: list[dict], cfg: dict) -> float:
    """Chỉ xét khi độ sáng trong lá ra ngoài dải hiệu chuẩn và cả hai sai lệch giảm."""
    base = next(r for r in rows if r["gamma"] == 1.)
    v = base["leaf_mean"]
    if v is None or cfg["leaf_low"] <= v <= cfg["leaf_high"]:
        return 1.
    eligible = [r for r in rows if r["leaf_error"] < base["leaf_error"]
                and r["global_error"] < base["global_error"]]
    return min(eligible, key=lambda r: r["leaf_error"])["gamma"] if eligible else 1.


def assess_candidate(rgb: Image, out: Image, leaf: Mask, cfg: dict,
                     before: dict, after: dict) -> tuple[dict, list[str]]:
    """Kiểm tra ảnh thật sau đổi ngược màu, có quyền từ chối cả ứng viên gần đích."""
    measures = distances(rgb, out, leaf)
    measures["mask_change"] = float((segment(out, cfg["leaf"]) ^ leaf).mean())
    reasons = []
    for key, limit in cfg["max_change"].items():
        value = measures[key]
        if value is None or value > limit:
            reasons.append(key)
    for key, limit in cfg["min_keep"].items():
        if measures[key] < limit:
            reasons.append(key)
    for key in ("leaf", "global"):
        target = cfg[key + "_target"]
        a, b = (report["quality_metrics"][key] for report in (before, after))
        if not a or not b or abs(b["mean"]-target) >= abs(a["mean"]-target):
            reasons.append("Độ sáng không gần đích " + key)
    reasons.extend(k for k, flag in after["policy_flags"].items()
                   if flag and not before["policy_flags"].get(k))
    return measures, reasons
