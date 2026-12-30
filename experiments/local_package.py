"""Build a new draft from an explicit allowlist and verify in a fresh directory."""

import csv
import shutil
import subprocess
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from main_pipeline import parse, run, write_json
from modules.archive import decode

from .local_report import report

ROOT = Path("outputs/audit26")
LABELS = {
    "Early": "Potato___Early_blight",
    "Healthy": "Potato___healthy",
    "Late": "Potato___Late_blight",
}


def verify(folder):
    arrays = decode((folder / "07_archive.bin").read_bytes())
    originals = [
        np.load(folder / "06_sharpened.npy"),
        np.asarray(Image.open(folder / "02_roi_mask.png")),
        np.asarray(Image.open(folder / "06_edges.png")),
    ]
    for a, b in zip(arrays, originals, strict=True):
        assert a.dtype == b.dtype and a.shape == b.shape and np.array_equal(a, b)
    return sha256(arrays[0].tobytes()).hexdigest()


def build(work):
    name = "NhomXX_AgriLeaf_DRAFT"
    dest = work / name
    dest.mkdir(parents=True)
    for f in [
        Path("main_pipeline.py"),
        Path("requirements.txt"),
        Path("requirements/runtime.txt"),
        Path("data/template.png"),
        Path("data/golden_ref.png"),
        *Path("modules").rglob("*.py"),
        *Path("configs").glob("*.json"),
    ]:
        (dest / f).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(f, dest / f)
    shutil.copyfile("docs/audit/DEMO.md", dest / "README.md")
    shutil.copyfile("docs/audit/MATH.md", dest / "MATH.md")
    with (ROOT / "manifest.csv").open() as f:
        evaluation = [r for r in csv.DictReader(f) if r["split"] == "evaluation"]
    (dest / "data/raw").mkdir()
    results = {}
    for key, label in LABELS.items():
        row = next(r for r in evaluation if r["label"] == label)
        p = dest / "data/raw" / (key + ".jpg")
        shutil.copyfile(Path("data/raw") / row["path"], p)
        assert sha256(p.read_bytes()).hexdigest() == row["sha256"]
        results[key] = run(parse(["--input", str(p), "--output", str(dest / "outputs" / key)]))
        results[key]["id"] = row["image_id"]
    write_json(
        dest / "sources.json",
        {
            k: {"label": LABELS[k], "image_id": r["id"], "sha256": r["input_sha256"]}
            for k, r in results.items()
        },
    )
    report(dest, results)
    z = work / (name + ".zip")
    with zipfile.ZipFile(z, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for f in sorted(dest.rglob("*")):
            if f.is_file():
                archive.write(f, f.relative_to(work).as_posix())
    return z, evaluation[-1]


def validate(z, external):
    work = z.parent
    fresh = work / "extract"
    fresh.mkdir()
    with zipfile.ZipFile(z) as a:
        assert a.testzip() is None
        a.extractall(fresh)
    unpacked = fresh / z.stem
    images = {k: verify(unpacked / "outputs" / k) for k in LABELS}
    outside = work / "outside"
    outside.mkdir()
    src = (Path("data/raw") / external["path"]).resolve()
    assert all(src.read_bytes() != p.read_bytes() for p in (unpacked / "data/raw").glob("*"))
    subprocess.run(
        [
            sys.executable,
            "-E",
            "-s",
            "-B",
            str((unpacked / "main_pipeline.py").resolve()),
            "--input",
            str(src),
            "--output",
            "new",
        ],
        cwd=outside,
        check=True,
    )
    images["external"] = verify(outside / "new")
    result = {
        "sha256": sha256(z.read_bytes()).hexdigest(),
        "verified_gray": images,
        "planes": 3 * len(images),
        "external_id": external["image_id"],
    }
    print(result)
    write_json(work / "verification.json", result)


if __name__ == "__main__":
    validate(*build(ROOT / sys.argv[1]))
