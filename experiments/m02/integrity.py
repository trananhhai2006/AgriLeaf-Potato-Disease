"""Đối chiếu bản kê trước nâng cấp với cây dữ liệu chỉ đọc sau nâng cấp."""
import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

from .design import OLD, OUT, ROOT


def checksum(path: Path) -> str:
    """Đọc theo khối, không đưa toàn bộ tệp vào bộ nhớ."""
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def verify(manifest: Path) -> None:
    """Kiểm tra cả tệp bị thêm, thiếu hoặc bị đổi nội dung."""
    digest = checksum(manifest)
    if digest != manifest.with_name("verified.txt").read_text().strip():
        raise ValueError("Bản kê đã thay đổi")
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        rows = {r["name"]:r["sha256"] for r in csv.DictReader(f)}
    totals = {}
    for key in ("data/raw", "outputs/m01", "outputs/research/m01", "outputs/m02"):
        folder = OLD if key == "outputs/m02" else ROOT / key
        paths = {key+"/"+p.relative_to(folder).as_posix():p for p in folder.rglob("*") if p.is_file()}
        if paths.keys() != {n for n in rows if n.startswith(key+"/")}:
            raise ValueError(key)
        for name, path in paths.items():
            if checksum(path) != rows[name]:
                raise ValueError(name)
        totals[key] = len(paths)
        print(key,len(paths),flush=True)
    assert sum(totals.values()) == len(rows)
    (OUT/"integrity.json").write_text(json.dumps(dict(sha256=digest, files=totals), indent=2))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
