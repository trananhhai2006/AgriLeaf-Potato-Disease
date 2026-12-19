"""Kiểu ảnh và kiểm tra đầu vào dùng chung, không chuyển đổi dữ liệu."""
import numpy as np
from numpy.typing import NDArray

Image = NDArray[np.uint8]
Mask = NDArray[np.bool_]

def check_image(a: Image, *, rgb: bool = False) -> None:
    """Yêu cầu ảnh uint8 hai chiều hoặc RGB ba kênh, không ép kiểu ngầm."""
    if not isinstance(a, np.ndarray) or a.dtype != np.uint8:
        raise TypeError("Cần mảng uint8 trong miền 0–255")
    if not a.size or (a.ndim != 3 or a.shape[-1] != 3 if rgb else a.ndim != 2):
        raise ValueError("Sai kích thước ảnh hoặc ảnh rỗng")
