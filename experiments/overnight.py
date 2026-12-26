"""Run the CLI core on disjoint held images and named synthetic variants."""

import csv
import json
import sys
import threading
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
import psutil
from PIL import Image

from experiments.local_package import verify
from main_pipeline import parse, run, write_json
from modules.m04_core.convolution import byte
from modules.m06_edges import DETECTORS, _edges

SEED = 45607


def select(manifest):
    with manifest.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len({r["sha256"] for r in rows}) == len(rows) and not any(r["conflict"] for r in rows)
    rng = np.random.default_rng(SEED)
    chosen = []
    for label in sorted({r["label"] for r in rows}):
        pool = [
            r
            for r in rows
            if r["label"] == label
            and r["split"] == "evaluation"
            and r["limits_eligible"] == "False"
        ]
        chosen.extend(rng.choice(pool, 10, replace=False))
    return chosen


def edges(y, seed):
    noisy = byte(y + np.random.default_rng(seed).normal(0, 5, y.shape))

    def stats(a):
        n, _, sizes, _ = cv2.connectedComponentsWithStats(a.astype("uint8"), connectivity=8)
        large = sizes[1:, 4]
        return n - 1, float(large[large >= 20].sum() / max(int(a.sum()), 1))

    result = {}
    for k in DETECTORS:
        a, b = [_edges(v, k, 50, 150)[0] for v in (y, noisy)]
        n, share = stats(a)
        result[k] = {
            "components": n,
            "long_share": share,
            "noise_components": stats(b)[0],
            "jaccard": float((a & b).sum() / max(int((a | b).sum()), 1)),
        }
    return result


def variants(rgb):
    y = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return {
        "xám": y,
        "alpha": np.dstack((rgb, y)),
        "nhỏ": cv2.resize(rgb, (9, 8)),
        "lớn": cv2.resize(rgb, (1280, 720)),
        "dọc": cv2.resize(rgb, (63, 277)),
        "tối": byte(rgb * 0.15),
        "sáng": byte(rgb * 0.2 + 204),
        "nhòe": cv2.GaussianBlur(rgb, (17, 17), 4),
        "nhiễu": byte(rgb + np.random.default_rng(SEED).normal(0, 30, rgb.shape)),
        "hằng": np.full((51, 73), 91, np.uint8),
    }


def memory(stop, values):
    proc = psutil.Process()
    while not stop.is_set():
        try:
            values.append(sum(p.memory_info().rss for p in [proc, *proc.children()]))
        except psutil.NoSuchProcess:
            continue
        stop.wait(0.025)


def main(out):
    out.mkdir(parents=True)
    rows = select(Path("outputs/audit26/manifest.csv"))
    write_json(out / "sample.json", {"seed": SEED, "images": rows})
    records = []

    def one(p, uid, label, real):
        folder = out / uid
        times = {}
        record = {"uid": uid, "label": label, "real": real}
        stop = threading.Event()
        rss = [0]
        t = threading.Thread(target=memory, args=(stop, rss))
        t.start()
        try:
            r = run(parse(["--input", str(p), "--output", str(folder), "--seed", str(SEED)]), times)
            stop.set()
            assert verify(folder) == r["stages"][-1]["sha256"]
            record.update(
                times,
                peak_MiB=max(rss) / 2**20,
                ok=True,
                exact=True,
                template=r["location"]["status"],
                decision=r["M6"]["decision"],
                Cr=r["M7"]["Cr"],
                Dr=r["M7"]["Dr"],
                roi=r["roi_pct"],
                psnr_salt=r["M4"]["psnr_db"]["salt_pepper"]["median"],
                gain=r["M4"]["timing"]["gain"],
            )
            if real:
                write_json(
                    folder / "continuity.json",
                    edges(np.load(folder / "06_sharpened.npy"), SEED + len(records)),
                )
        except (AssertionError, ValueError, RuntimeError, OSError, cv2.error) as exc:
            record.update(ok=False, error=type(exc).__name__)
            print(uid, repr(exc), flush=True)
        finally:
            stop.set()
            t.join()
        records.append(record)
        write_json(out / "runs.json", records)

    for row in rows:
        p = Path("data/raw") / row["path"]
        assert sha256(p.read_bytes()).hexdigest() == row["sha256"]
        one(p, row["image_id"], row["label"], True)
    original = Path("data/raw") / rows[0]["path"]
    for name, img in variants(np.asarray(Image.open(original).convert("RGB"))).items():
        p = out / ("Lá thử " + name + ".png")
        Image.fromarray(img).save(p)
        one(p, "case_" + name, name, False)
    for name in ["broken", "absent"]:
        p = out / (name + ".jpg")
        if name == "broken":
            p.write_bytes(b"bad image")
        try:
            run(parse(["--input", str(p), "--output", str(out / name)]))
        except (OSError, SystemExit):
            assert not (out / name).exists()
        else:
            raise AssertionError(name)
    repeated = run(
        parse(["--input", str(original), "--output", str(out / "repeat"), "--seed", str(SEED)])
    )
    base = out / rows[0]["image_id"]
    prev = json.loads((base / "metrics.json").read_bytes())
    for r in (prev, repeated):
        r["M4"].pop("timing")
    assert prev == repeated
    for f in base.glob("*.npy"):
        assert np.array_equal(np.load(f), np.load(out / "repeat" / f.name))
    with (out / "runs.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in records for k in r)))
        w.writeheader()
        w.writerows(records)
    ok = [r for r in records if r["real"] and r["ok"]]
    summary = {
        "real_ok": len(ok),
        "synthetic_ok": sum(not r["real"] and r["ok"] for r in records),
        "invalid_rejected": 2,
        "repeat": True,
        "match": sum(r["template"] == "match" for r in ok),
        "fallback": sum(r["decision"] != "applied" for r in ok),
        "peak_MiB": max(r["peak_MiB"] for r in ok),
        "ms": {
            k: np.percentile([r[k] for r in ok], [50, 95]).tolist()
            for k in ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "total"]
        },
    }
    write_json(out / "summary.json", summary)
    print(summary)
    assert all(r["ok"] for r in records)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
