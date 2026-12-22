"""Ghi trước, đọc lại và đối chiếu từng tệp bảo vệ sau chạy. Không ghi đè mốc cũ."""

import argparse
import os
import json
from pathlib import Path
from time import perf_counter
from .data import sha, save
from .protocol import W


def files():
    for root in [
        "data/raw",
        "outputs/m03",
        "outputs/m02",
        "outputs/m01",
        "modules/m01_core",
        "modules/m02_core",
        "modules/m03_core",
    ]:
        for parent, dirs, items in os.walk(root):
            if "__pycache__" in dirs:
                dirs.remove("__pycache__")
            for f in items:
                yield Path(parent) / f

    for name in [
        "data/template.png",
        "data/golden_ref.png",
        "modules/m01_quality.py",
        "modules/m02_point_piecewise.py",
        "modules/m03_histogram.py",
        "configs/m01_quality.json",
        "configs/m02_processing.json",
        "configs/m03_histogram.json",
    ]:
        yield Path(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["record", "verify"])
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    start = perf_counter()
    if args.operation == "record" and args.manifest.exists():
        raise FileExistsError(args.manifest)
    actual = {p.as_posix(): sha(p.read_bytes()) for p in files()}
    if args.operation == "record":
        with args.manifest.open("x", encoding="utf8") as f:
            json.dump(actual, f, sort_keys=True)
        return
    content = args.manifest.read_bytes()
    reference = json.loads(content)
    if actual != reference:
        changes = sorted(
            p for p in actual.keys() | reference.keys() if actual.get(p) != reference.get(p)
        )
        raise ValueError(f"{len(changes)} tệp sai khác, ví dụ {changes[:5]}")
    save(
        W / "protected.json",
        dict(count=len(actual), sha256=sha(content), seconds=perf_counter() - start),
    )


if __name__ == "__main__":
    main()
