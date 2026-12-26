import csv
from pathlib import Path

import numpy as np

from main_pipeline import parse, run, write_json
from modules.demo import locate


def sweep(root):
    src = Path("outputs/m03/processing/Potato___Early_blight/0ef10669364d0cca/03_norm_local.npy")
    result = locate(np.load(src))
    b = result["matches"][0]
    assert (b["x"], b["y"], b["width"], b["height"]) == (150, 192, 24, 24)
    assert locate(np.zeros((64, 64), np.uint8))["status"] == "no_match"
    write_json(root / "location.json", result)
    with (root / "manifest.csv").open() as f:
        p = next(r for r in csv.DictReader(f) if r["split"] == "evaluation")
    rows = {}
    for key, val in [
        ("default", 0),
        ("repeat", 0),
        ("gamma", 0.65),
        ("low", 10),
        ("high", 120),
        ("d0", 0.1),
        ("kernel", 3),
        ("seed", 608),
    ]:
        args = ["--input", str(Path("data/raw") / p["path"]), "--output", str(root / "sweep" / key)]
        if val:
            args += ["--" + key, str(val)]
        r = run(parse(args))
        r["M4"].pop("timing")
        if key == "default":
            base = r
        if key == "repeat":
            assert base == r
            for f in (root / "sweep/default").glob("*.npy"):
                assert np.array_equal(np.load(f), np.load(root / "sweep/repeat" / f.name))
        rows[key] = {
            "parameters": r["parameters"],
            "mean": r["stages"][1]["mean"],
            "roi": r["roi_pct"],
            "psnr": r["M4"]["psnr_db"]["gaussian"]["gaussian"],
            "G": r["stages"][-1]["sharpness"],
            "changed": [
                a["stage"]
                for a, b in zip(r["stages"], base["stages"])
                if a["sha256"] != b["sha256"]
            ],
            "archive": r["M7"]["sha256"],
        }
    write_json(root / "sweep.json", rows)


if __name__ == "__main__":
    sweep(Path("outputs/audit26"))
