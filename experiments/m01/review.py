"""Phiếu rà soát mù, chỉ ghi khi người dùng chủ động lưu."""

from __future__ import annotations

import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile

LABELS = ("Có vấn đề","Không có vấn đề","Không chắc chắn")
FIELDS = ("blur_label","noise_label","exposure_label","contrast_label","illumination_label",
          "clipping_label","overall_quality")
HEADER = ("image_id",*FIELDS,"reviewer","confidence","notes")


def load(path: Path) -> tuple[list[dict],str]:
    """Kiểm tra cấu trúc, tạo dấu kiểm chống ghi đè thay đổi từ phiên khác."""
    data = path.read_bytes()
    reader = csv.DictReader(StringIO(data.decode("utf-8-sig")))
    if tuple(reader.fieldnames or []) != HEADER:
        raise ValueError("Sai cột phiếu")
    rows = list(reader)
    if not rows or len({r["image_id"] for r in rows}) != len(rows):
        raise ValueError("Mã ảnh thiếu hoặc trùng")
    return rows,sha256(data).hexdigest()


def save(path: Path, expected: str, entry: dict) -> str:
    """Ghi một phiếu đầy đủ bằng tệp tạm cùng thư mục, từ chối bản đã thay đổi."""
    if path.name!="manual_quality_labels.csv" or path.is_symlink():
        raise ValueError("Sai tệp nhãn")
    if set(entry)!=set(HEADER) or any(entry[k] not in LABELS for k in FIELDS):
        raise ValueError("Hãy chọn đủ bảy nhãn")
    if not entry["reviewer"].strip() or entry["confidence"] not in ("Thấp","Vừa","Cao"):
        raise ValueError("Cần mã người chấm và độ tin cậy")
    rows,current=load(path)
    if expected!=current:
        raise ValueError("Phiếu đã thay đổi. Mở lại trước khi lưu")
    index = next((i for i,r in enumerate(rows) if r["image_id"]==entry["image_id"]), None)
    if index is None:
        raise ValueError("Không tìm thấy mã ảnh")
    rows[index]=entry
    with NamedTemporaryFile(mode="w",encoding="utf-8-sig",newline="",dir=path.parent,
                            delete=False) as f:
        writer=csv.DictWriter(f,fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)
    tmp=Path(f.name)
    try:
        if sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError("Nhãn đã thay đổi")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return sha256(path.read_bytes()).hexdigest()
