"""Phát sinh nhiễu trong bộ nhớ. Độ lệch Gaussian dùng chung ba kênh."""

import cv2
import numpy as np
from .data import SEED, sha


def rng(uid, key):
    return np.random.default_rng(int(sha(f"{SEED}/{uid}/{key}".encode())[:16], 16))


CASES = (
    [("clean", 0, 0)]
    + [("gaussian", s, 0) for s in [2, 5, 10, 15, 25, 40]]
    + [("impulse", 0, p) for p in [0.001, 0.005, 0.01, 0.03, 0.05, 0.1]]
    + [(kind, 0, p) for kind in ("salt", "pepper", "random") for p in [0.01, 0.05]]
    + [
        ("mixed", 10, 0.01),
        ("mixed", 25, 0.05),
        ("jpeg", 15, 0),
        ("blur", 15, 0),
        ("impulse_blur", 0, 0.03),
        ("enhanced", 10, 0),
    ]
)


def degrade(x, uid, kind, sigma, rate):
    g = rng(uid, (kind, sigma, rate))
    z = x.copy()
    if kind == "enhanced":
        y = cv2.cvtColor(z, cv2.COLOR_RGB2YCrCb)
        y[..., 0] = cv2.createCLAHE(2.0, (4, 4)).apply(y[..., 0])
        z = cv2.cvtColor(y, cv2.COLOR_YCrCb2RGB)
    if sigma:
        z = np.clip(np.rint(z + g.normal(0, sigma, z.shape[:2])[..., None]), 0, 255).astype("uint8")
    if rate:
        mask = g.random(z.shape[:2]) < rate
        if kind == "salt":
            z[mask] = 255
        elif kind == "pepper":
            z[mask] = 0
        elif kind == "random":
            z[mask] = g.integers(0, 256, (mask.sum(), 1))
        else:
            z[mask] = 255 * g.integers(0, 2, (mask.sum(), 1))
    if kind == "jpeg":
        _, buf = cv2.imencode(".jpg", z[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 55])
        z = cv2.imdecode(buf, 1)[..., ::-1].copy()
    if kind in ("blur", "impulse_blur"):
        z = cv2.GaussianBlur(z, (5, 5), 1.2)
    return z
