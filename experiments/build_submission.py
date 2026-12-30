"""Build a new submission from confirmed metadata and immutable measurement inputs."""

import argparse
import re
import shutil
import subprocess
import sys
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from experiments.report_data import NAMES, ROOT, ST, prepare, read
from experiments.submission_metadata import load_metadata
from main_pipeline import parse, run, write_json


def copy_runtime(dest: Path):
    """Keep the same standalone commands in the course archive."""
    for path in [
        Path("main_pipeline.py"),
        Path("live_demo.py"),
        Path("Demo.bat"),
        *Path("validation").rglob("*.py"),
        *Path("modules").rglob("*.py"),
        *Path("configs").glob("*.json"),
    ]:
        target = dest / (path.name if path.match("validation/verify_*.py") else path)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    shutil.copyfile("requirements/runtime.txt", dest / "requirements.txt")


def build(work: Path, group_id: str | None = None):
    try:
        meta = load_metadata(Path("submission.json"))
    except (TypeError, ValueError) as exc:
        sys.exit(f"submission.json: {exc}")
    group = group_id if group_id is not None else meta.get("group", "")
    if group and not re.fullmatch("[0-9]+", group):
        sys.exit("--group must contain digits only")
    # The external checker still requires a numeric group in the archive name.
    meta["group"] = group
    draft = not group
    code = "Nhom" + (group or "XX")
    title = code + "_AgriLeaf" + ("_DRAFT" if draft else "")
    dest = work / title
    dest.mkdir(parents=True)
    copy_runtime(dest)
    for path in (Path("validation/historical.npy"), Path("data/golden_ref.png"), Path("data/template.png")):
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest / path)
    shutil.copyfile("docs/DEMO_GUIDE.md", dest / "README.md")
    (dest / "docs").mkdir()
    for f in [
        "WHITEBOX_VALIDATION.md",
        "TEMPLATE_MATCHING_ANALYSIS.md",
        "DETAIL_PRESERVATION.md",
        "TUNING_RESULTS.md",
        "VAN_DAP_TONG_HOP.md",
        "KICH_BAN_BAO_VE.md",
        "LIVE_TUNING_CHEATSHEET.md",
        "CAU_HOI_PHAN_BIEN.md",
    ]:
        shutil.copyfile(Path("docs") / f, dest / "docs" / f)
    shutil.copyfile("docs/audit/MATH.md", dest / "docs/MATH.md")
    (dest / "data/raw").mkdir()
    sample = read(ST / "sample.json")["images"]
    sources = {}
    for label, row in zip(NAMES, sample[::10], strict=True):
        src = Path("data/raw") / row["path"]
        p = dest / "data/raw" / (label + ".jpg")
        if sha256(src.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("source mismatch")
        shutil.copyfile(src, p)
        metrics = run(
            parse(["--input", str(p), "--output", str(dest / "outputs" / label), "--seed", "45607"])
        )
        previous = read(ST / row["image_id"] / "metrics.json")
        for m in (metrics, previous):
            m["M4"].pop("timing")
        if metrics != previous:
            raise ValueError("Experiment drift: review before packaging " + label)
        sources[label] = {k: row[k] for k in ("sha256", "label", "image_id")}
    from experiments.detail import CAL

    p = dest / "data/raw/Calibration.jpg"
    shutil.copyfile(CAL, p)
    r = run(
        parse(["--input", str(p), "--output", str(dest / "outputs/Calibration"), "--seed", "45607"])
    )
    prior = read(ROOT / "calibration/metrics.json")
    for record in [r, prior]:
        record["M4"].pop("timing")
    if r != prior or not r["location"]["matches"]:
        raise ValueError("calibration drift")
    sources["Calibration"] = {
        "sha256": r["input_sha256"],
        "label": "calibration only",
        "image_id": "0ef10669364d0cca",
    }
    write_json(dest / "sources.json", sources)
    for f in [
        "matching.csv",
        "means.csv",
        "groups.csv",
        "detail.csv",
        "split.json",
        "compression/benchmark.json",
        "whitebox/results.csv",
    ]:
        shutil.copyfile(ROOT / f, dest / "docs" / Path(f).name)
    shutil.copyfile(
        ROOT / "compression" / (sample[0]["image_id"] + "_lzw.bin"),
        dest / "validation/Early_lzw.bin",
    )
    from experiments.academic import render

    assets = work / "figures"
    prepare(assets)
    shutil.copyfile(assets / "tables.json", dest / "docs/tables.json")
    shutil.copyfile(ST / "runs.csv", dest / "docs/runs.csv")
    render(Path("docs/audit/REPORT_SOURCE.md"), meta, assets, dest / ("BaoCao_" + code), draft)
    render(Path("docs/LIVE_TUNING_CHEATSHEET.md"), meta, assets, dest / "docs/OnTap", draft)
    archive = dest.with_suffix(".zip")
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as z:
        for f in sorted(dest.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(work).as_posix())
    result = subprocess.run(
        [sys.executable, "-m", "experiments.check_agrileaf", str(archive)],
        capture_output=True,
        text=True,
        check=False,
    )
    status = build_status(archive, draft, result)
    write_json(
        work / "result.json",
        {
            "file": archive.name,
            "sha256": sha256(archive.read_bytes()).hexdigest(),
            "draft": draft,
            "checker": result.returncode,
            "output": result.stdout,
            "stderr": result.stderr,
            "build_exit": status,
        },
    )
    print(archive)
    return status


def build_status(archive: Path, draft: bool, result: subprocess.CompletedProcess) -> int:
    """Keep the submission verdict separate from creation of a local draft."""
    naming_only = (
        draft
        and result.returncode == 1
        and not result.stderr
        and result.stdout.splitlines()
        == [
            "FAIL Use NhomXX_TenDeTai.zip with the actual numeric group ID",
            "Structure only: 1 errors, 0 review items, 4 output sets. Runtime and pixel checks pending.",
        ]
    )
    if not naming_only:
        print(result.stdout, result.stderr)
        return result.returncode
    # The external checker skips PDF validation when the group ID is absent.
    with ZipFile(archive) as z:
        pdf = f"{archive.stem}/BaoCao_NhomXX.pdf"
        if z.testzip() or pdf not in z.namelist() or not z.read(pdf).startswith(b"%PDF-"):
            print("Invalid draft ZIP or PDF.", file=sys.stderr)
            return 1
    print(
        "DRAFT: ZIP created with 4 output sets. Submission checker returned 1: "
        "numeric group ID missing. Not ready for submission."
    )
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", default=datetime.now().strftime("build_%Y%m%d_%H%M%S"))
    parser.add_argument("--group", help="Numeric group ID for a submission instead of a draft")
    args = parser.parse_args()
    if not re.fullmatch("[A-Za-z0-9_-]+", args.folder):
        parser.error("Use a new folder name without path separators")
    if args.group is not None and not re.fullmatch("[0-9]+", args.group):
        parser.error("--group must contain digits only")
    sys.exit(build(ROOT / args.folder, args.group))
