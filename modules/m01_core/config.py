"""Cấu hình đóng gói đã khóa và hàm chấm điểm dùng chung."""
from functools import lru_cache
from hashlib import sha256
import json

import numpy as np
from .basic_metrics import ROOT

ISSUES = ("impulse", "noise", "uneven", "blur", "jpeg", "color")
GROUP_KEYS = {
    "spatial": "outer_log outer_trend outer_scatter outer_fit inside_log inside_trend inside_scatter inside_fit outside_log outside_trend outside_scatter outside_fit alignment",
    "band": "dct_noise dct_zero dct_tail dct_spread",
    "impulse": "median3 median5 median7 adaptive_median local_mad isolated cluster impulse_joint impulse_leaf",
    "gaussian": "hp haar patch noise_lap coarse multiscale",
    "edge": "correct_t correct_l ratio1 ratio2 smooth_t edge_width edge_strength consistency denoise_t ringing",
    "field": "value_field lstar_field field8 field20 field36 scale_gap leaf_field8 leaf_field20 leaf_field36 log_light morph",
    "scene": "frame_slope frame_span frame_residual roi_slope roi_span bg_slope bg_span bg_residual cast_spread cast_center ratio_rb ratio_g lab_a lab_b saturation jpeg_grid",
    "reference": "noise_flat noise_haar illumination local_brightness_spread impulse"}
LOOKUP = {k:g for g,keys in GROUP_KEYS.items() for k in keys.split()}
LOG = set((GROUP_KEYS["impulse"]+" "+GROUP_KEYS["gaussian"]+" dct_noise dct_spread g_norm lap_norm ten_norm correct_l correct_t smooth_t denoise_t").split())


def portable() -> dict:
    """Cấu hình tối thiểu cho ứng dụng và kiểm thử không có bộ dữ liệu."""
    path = ROOT/"configs/m01_quality.json"
    obj = json.loads(path.read_text(encoding="utf8"))
    if sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest() != (
            "8d682307d2e491250fdb3bf49cb85cf57ac19fccd403f5a238f762596c12a9b0"):
        raise ValueError("Cấu hình đóng gói đã thay đổi")
    return obj


@lru_cache(maxsize=1)
def default_config() -> dict:
    """Dùng nội bộ, không trả cấu hình dùng chung cho người gọi API."""
    return portable()


def transform(x: np.ndarray, keys: list[str]) -> np.ndarray:
    """Log bớt ảnh hưởng ngoại lệ, thêm khoảng cách màu hai phía so với tâm."""
    a = x.copy()
    for j,k in enumerate(keys):
        if k in LOG:
            a[:,j] = np.log1p(np.maximum(a[:,j],0)*(65536 if LOOKUP.get(k)=="impulse" else 1))
    return a


def matrix(x: np.ndarray, model: dict) -> np.ndarray:
    """Chuẩn hóa theo tâm và độ lệch chuẩn hiệu chuẩn, thiếu dùng tâm."""
    z = np.nan_to_num((x-model["center"])/model["scale"],nan=0.).clip(-8,8)
    return np.c_[z,abs(z)] if model["issue"]=="color" else z


def predict(x: np.ndarray, m: dict) -> np.ndarray:
    """Điểm liên tục trước khi áp ngưỡng, không diễn giải như xác suất ảnh tốt."""
    return matrix(x,m)@m["coef"]+m["intercept"]
