"""Chốt tham số từ xác thực. Không tái khớp sau khi xem kết quả giữ riêng."""

import json

import pandas as pd

from modules.m03_core.config import checked
from .cohort import WORK, baseline, select
from .data import CONFIG, save


def freeze():
    candidate = json.loads((WORK / "candidate.json").read_text())
    cfg = checked(candidate)
    base = baseline()
    old = json.loads((base / "parameters.json").read_text())
    assert old["sha256"] == "696720ea3ecc5f1bdf4bb486309a2b7a05883890dc8c17fbf17011f028f7113d"
    assert json.loads(CONFIG.read_text()) in (old, candidate)
    v = pd.read_csv(WORK / "validation.csv")
    d = select()
    assert set(v.image_id) == set(d[d.split == "validation"].image_id)
    assert not set(d.image_id) & set(cfg["adaptive"]["ids"])
    assert not set(d[d.split == "held"].image_id) & set(
        pd.read_csv(WORK / "search_v2.csv").image_id
    )
    for dest in (CONFIG, WORK / "locked.json"):
        if dest.exists() and dest != CONFIG and json.loads(dest.read_text()) != candidate:
            raise RuntimeError("Không ghi lại khóa khác")
        save(dest, candidate)
    print(cfg["adaptive"]["plan"], candidate["sha256"])


if __name__ == "__main__":
    freeze()
