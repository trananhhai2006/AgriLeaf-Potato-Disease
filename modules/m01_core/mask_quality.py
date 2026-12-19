"""Định danh ổn định và kiểm tra hình học mặt nạ độc lập với M2."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from .._image import Mask, check_image
from . import advanced_metrics as q


def image_id(name: str) -> str:
    """Mã mù để hiển thị khi rà soát, không chứa nhãn thư mục."""
    return sha256(("agrileaf-review-v2/"+name).encode()).hexdigest()[:16]


def load_mask(path: Path) -> Mask:
    """Đọc đúng mặt nạ nhị phân, không âm thầm chuyển ảnh đa mức."""
    with Image.open(path) as im:
        a = np.array(im)
    check_image(a)
    if not ((a == 0) | (a == 255)).all():
        raise ValueError("Mặt nạ không nhị phân")
    return a == 255


def leaf_status(mask: Mask | None) -> str:
    """Cảnh báo hình học kế thừa rà soát M2. Không phải xác suất đúng."""
    if mask is None or not mask.any():
        return "unavailable"
    if mask.all() or mask.mean() < .10 or not q.support(mask).any():
        return "uncertain"
    return "provisional"
