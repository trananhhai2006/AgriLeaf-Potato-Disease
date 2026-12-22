"""Dữ liệu sinh trong bộ nhớ. Tần số theo thứ tự hàng, cột, đơn vị chu kỳ/điểm."""

import numpy as np
import cv2
from .data import SEED, sha

# (tên, biên độ hoặc mức, tần số dọc, ngang) theo ô trên ảnh 256.
CASES = [
    ("control", 0, 0, 0),
    ("horizontal", 5, 24, 0),
    ("vertical", 10, 0, 45),
    ("diagonal", 18, 27, -32),
    ("faint", 2, 46, 63),
    ("offgrid", 14, 23.4, 37.25),
    ("multiple", 12, 44, 8),
    ("near_dc", 12, 4, 2),
    ("nyquist", 9, 0, 122),
    ("drift", 15, 24, 39),
    ("periodic_gauss", 16, 11, 33),
    ("periodic_impulse", 18, 63, -18),
    ("periodic_jpeg", 15, 28, 45),
    ("periodic_blur", 18, 13, 12),
    ("periodic_light", 13, 15, 35),
    ("gaussian", 2, 0, 0),
    ("gaussian", 10, 0, 0),
    ("gaussian", 25, 0, 0),
    ("salt", 0.03, 0, 0),
    ("random", 0.03, 0, 0),
    ("jpeg", 45, 0, 0),
    ("blur", 1, 0, 0),
    ("pattern", 0, 0, 0),
    ("edge", 0, 0, 0),
    ("veins", 0, 0, 0),
]


def byte(z):
    return np.clip(np.rint(z), 0, 255).astype("uint8")


def scene(x, uid, index):
    name, a, r, c = CASES[index]
    seed = int(sha(f"{SEED}/{uid}/{index}".encode())[:16], 16)
    g = np.random.default_rng(seed)
    h, w = x.shape[:2]
    v, u = np.ogrid[:h, :w]
    z = x.copy()
    truth = []
    if r or c:
        shift = g.choice([-1, 1])
        centers = [(r / 256, c * shift / 256)]
        if name == "multiple":
            centers.append((18 / 256, -51 / 256))
        delta = np.zeros((h, w))
        for fy, fx in centers:
            phi = g.uniform(-np.pi, np.pi)
            drift = 3 * (u / w) ** 2 if name == "drift" else 0.0
            delta += a * np.sin(2 * np.pi * (fy * v + fx * u + drift) + phi)
            truth.append((fy, fx, phi))
        z = byte(x + delta[..., None])
    if name in ("gaussian", "periodic_gauss"):
        z = byte(z + g.normal(0, a if not truth else 10, (h, w, 1)))
    if name in ("salt", "random", "periodic_impulse"):
        bad = g.random((h, w)) < 0.03
        z[bad] = (
            g.integers(0, 256, (bad.sum(), 1))
            if name == "random"
            else 255 * g.integers(0, 2, (bad.sum(), 1))
        )
    if name in ("jpeg", "periodic_jpeg"):
        z = cv2.imdecode(cv2.imencode(".jpg", z[..., ::-1], [1, 45])[1], 1)[..., ::-1].copy()
    if name in ("blur", "periodic_blur"):
        z = cv2.GaussianBlur(z, (5, 5), 1.0)
    if name == "periodic_light":
        z = byte(z * (0.5 + 0.8 * u / w)[..., None])
    if name == "pattern":
        z[:96] = np.tile(x[40:56, 70:86], (6, 16, 1))
    if name == "edge":
        z[:, :55] = 20
    if name == "veins":
        z = byte(x.astype(float) * 1.55 - 65)
    return z, truth, seed
