"""M7 · Nén PNG không mất dữ liệu, kiểm chứng vòng giải mã. Không ghi tệp."""

from __future__ import annotations

from hashlib import sha256
from time import perf_counter

import cv2
import numpy as np

from ._image import Image, check_image
from .archive import decode as decode_archive, encode as encode_archive

__all__ = ["compress_image", "decode_png", "encode_archive", "decode_archive"]


def decode_png(encoded: bytes) -> Image:
    """Giải mã PNG thành RGB uint8, báo lỗi rõ ràng nếu dữ liệu không hợp lệ."""
    if not isinstance(encoded, (bytes, bytearray, memoryview)) or not encoded:
        raise ValueError("Cần dữ liệu PNG dạng bytes không rỗng")
    if bytes(encoded[:8]) != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Dữ liệu không có chữ ký PNG")
    buffer = np.frombuffer(encoded, dtype=np.uint8)
    decoded = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if decoded is None or decoded.ndim != 3 or decoded.shape[2] != 3:
        raise ValueError("Không giải mã được PNG RGB")
    return cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)


def compress_image(
    image: Image,
    m6_report: dict,
    *,
    compression_level: int = 6,
) -> dict:
    """Mã hóa RGB thành PNG, xác minh chính xác từng điểm ảnh sau giải mã."""
    start = perf_counter()
    check_image(image, rgb=True)
    if (
        not isinstance(m6_report, dict)
        or m6_report.get("module") != "M6"
        or m6_report.get("version") != "1.0"
        or not isinstance(m6_report.get("image_id"), str)
        or not m6_report["image_id"]
        or type(m6_report.get("review_required")) is not bool
    ):
        raise ValueError("Báo cáo M6 không đúng hợp đồng")
    if "rgb" in m6_report and not np.array_equal(m6_report["rgb"], image):
        raise ValueError("Ảnh không khớp báo cáo M6")
    if m6_report.get("image_sha256") != sha256(image.tobytes()).hexdigest():
        raise ValueError("Mã băm ảnh không khớp báo cáo M6")
    if type(compression_level) is not int or not 0 <= compression_level <= 9:
        raise ValueError("Mức nén PNG phải là số nguyên từ 0 đến 9")

    ok, buffer = cv2.imencode(
        ".png",
        cv2.cvtColor(image, cv2.COLOR_RGB2BGR),
        [cv2.IMWRITE_PNG_COMPRESSION, compression_level],
    )
    if not ok:
        raise RuntimeError("OpenCV không mã hóa được ảnh PNG")
    encoded = buffer.tobytes()
    decoded = decode_png(encoded)
    exact = bool(np.array_equal(image, decoded))
    if not exact:
        raise RuntimeError("PNG giải mã không khớp chính xác ảnh đầu vào")
    raw_size = int(image.nbytes)
    compressed_size = len(encoded)
    return {
        "module": "M7",
        "version": "1.0",
        "image_id": m6_report["image_id"],
        "format": "PNG",
        "compression_level": compression_level,
        "encoded": encoded,
        "decoded_rgb": decoded,
        "image_sha256": sha256(decoded.tobytes()).hexdigest(),
        "round_trip_exact": exact,
        "max_absolute_error": int(np.abs(image.astype(np.int16) - decoded.astype(np.int16)).max()),
        "raw_size_bytes": raw_size,
        "compressed_size_bytes": compressed_size,
        "compression_ratio": raw_size / compressed_size,
        "space_saving": 1 - compressed_size / raw_size,
        "review_required": m6_report["review_required"],
        "processing_time_ms": (perf_counter() - start) * 1000,
    }
