"""Đối chứng có ghép cặp. Chỉ hàm chấm mới thấy ảnh trước suy giảm."""

import cv2
import numpy as np
from experiments.m03.evaluate import structural
from modules.m04_core.evaluation import gradient, mean
from .data import m


class Score:
    def __init__(self, y, z, a, b):
        self.y = y
        self.a = a
        self.b = b
        self.g = gradient(y)
        self.edges = self.g >= np.percentile(self.g[a], 90)
        self.before = cv2.cvtColor(z.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        self.clean_edge = mean(self.g, self.edges & a)
        self.flat = (self.g <= np.percentile(self.g[a], 25)) & a

    def __call__(self, x):
        u = m.rgb_to_gray(x)
        d = np.abs(self.y.astype("float32") - u)
        mse = float((d * d).mean(dtype="float64"))
        lab = cv2.cvtColor(x.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        dl, da, db = cv2.split(lab - self.before)
        ab = cv2.magnitude(da, db)
        h = gradient(u)
        edge = (mean(h, self.edges & self.a) + 1) / (self.clean_edge + 1)
        g = self.g
        return dict(
            mae=d.mean(),
            mse=mse,
            rmse=np.sqrt(mse),
            psnr=10 * np.log10(255**2 / mse) if mse else np.inf,
            ssim=structural(self.y, u),
            leaf_mae=mean(d, self.a),
            candidate_mae=mean(d, self.b),
            flat_mae=mean(d, self.flat),
            edge=edge,
            edge_error=abs(1 - edge),
            texture=(mean(h, self.b) + 1) / (mean(g, self.b) + 1) if self.b.any() else None,
            delta_e=mean(cv2.magnitude(dl, ab), self.a),
            delta_ab=mean(ab, self.a),
            clipping=float(np.mean((x == 0) | (x == 255))),
        )
