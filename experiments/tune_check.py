"""Measure isolated one-control changes on a held image."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from main_pipeline import run, write_json
from modules.controls import Options


def check(stress, out):
    row = json.loads((stress / "sample.json").read_bytes())["images"][0]
    source = Path("data/raw") / row["path"]
    options = {
        "gamma": (0.65, "02_photo"),
        "low": (5, "02_roi_mask"),
        "high": (130, "02_roi_mask"),
        "kernel": (3, "04_spatial_clean"),
        "sigma": (1.8, "04_spatial_clean"),
        "d0": (0.09, "05_freq_clean"),
        "order": (8, "05_butterworth_low"),
        "family": ("butterworth", "05_freq_clean"),
        "amount": (0.0, "06_sharpened"),
        "canny-low": (10, "06_edges"),
        "canny-high": (70, "06_edges"),
        "seed": (42, "04_noise_gaussian"),
    }
    results = {}
    for flag, (value, name) in {"base": (None, ""), **options}.items():
        dest = out / flag
        overrides = {"gamma": 1.0}
        if flag != "base":
            overrides[flag.replace("-", "_")] = value
        r = run(Options(source, dest, **overrides))
        if name:

            def digest(path, name=name):
                return sha256((path / (name + ".png")).read_bytes()).hexdigest()

            assert digest(out / "base") != digest(dest), flag
        results[flag] = {
            "parameters": r["parameters"],
            "artifact": name,
            "roi": r["roi_pct"],
            "mu": r["stages"][1]["mean"],
            "G": r["M6"]["G"]["applied"],
            "canny": r["M6"]["edge_pixels"]["canny"],
            "Cr": r["M7"]["Cr"],
        }
        write_json(out / "controls.json", results)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
