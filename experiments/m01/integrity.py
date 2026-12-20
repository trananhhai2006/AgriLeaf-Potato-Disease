"""Kiểm tra bản kê lập trước khi di chuyển kết quả M1, không ghi vào kho cũ."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from modules.m01_quality import ROOT, OUTPUT


def relocated(name: str, *, archived: bool = False) -> Path:
    """Ánh xạ đường dẫn đã lưu sang vị trí mới theo đúng ranh giới thư mục."""
    path = Path(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(name)
    for version in ("v2", "v21"):
        base = Path("outputs") / ("m01_" + version)
        if path.is_relative_to(base):
            return ROOT / "outputs/research/m01" / version / path.relative_to(base)
    if archived and path.is_relative_to("outputs/m02") and (ROOT / "outputs/research/m02/v1").is_dir():
        return ROOT / "outputs/research/m02/v1" / path.relative_to("outputs/m02")
    if path.parent == Path("outputs") and path.name in {
            "00_dataset_overview.ipynb", "01_image_quality.ipynb", "before.sha256"}:
        return ROOT / "outputs/research/m01/v1" / path.name
    return ROOT / path


def verify(manifest: Path) -> dict:
    """Đọc lại từng tệp, kiểm tra cả danh sách ảnh gốc và M2."""
    digest = sha256(manifest.read_bytes()).hexdigest()
    if digest != manifest.with_name("verified.txt").read_text().strip():
        raise ValueError("Bản kê đã thay đổi")
    counts = Counter()
    with manifest.open(encoding="utf8") as f:
        for row in csv.DictReader(f):
            path = relocated(row["path"], archived=True)
            if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(row["path"])
            counts[Path(row["path"]).parts[1]] += 1
    for name in ("data/raw", "outputs/m02"):
        if sum(p.is_file() for p in relocated(name, archived=True).rglob("*")) != counts[Path(name).name]:
            raise ValueError(name)
    return dict(manifest=digest, files=sum(counts.values()), counts=counts)


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]))
    out = OUTPUT / "assessment"
    out.mkdir(exist_ok=True, parents=True)
    (out / "integrity.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(result)
