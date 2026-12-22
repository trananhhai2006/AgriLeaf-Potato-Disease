"""Đo xen kẽ API hai mốc trên cùng mẫu, không tính đọc đĩa."""

from importlib.util import spec_from_file_location, module_from_spec
from importlib import import_module
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess, sys, zipfile, shutil
import cv2
import pandas as pd
from modules.m04_spatial_filter import process_spatial
from .protocol import W, SEED
from .data import ROOT, TEMPLATE, records, load, write


def run():
    cv2.setNumThreads(1)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        archive = path / "old.zip"
        subprocess.run(
            [
                "git",
                "archive",
                "-o",
                str(archive),
                "87c25e9bcf6793c400c90cc2d01d461560824708",
                "modules",
                "configs",
            ],
            check=True,
            cwd=ROOT,
        )
        with zipfile.ZipFile(archive) as z:
            z.extractall(path)
        (path / "data").mkdir()
        shutil.copyfile(TEMPLATE, path / "data/template.png")
        pkg = spec_from_file_location("baseline", path / "modules/__init__.py")
        sys.modules["baseline"] = module_from_spec(pkg)
        pkg.loader.exec_module(sys.modules["baseline"])
        old = import_module("baseline.m04_spatial_filter").process_spatial
        calls = [("prior", old), ("policy", process_spatial)]
        src = records()
        subset = pd.concat(
            [
                src.sample(32, random_state=SEED),
                src[src.image_id.isin(["cb183430d7d4a9dc", "bb8afc21170d60d4"])],
            ]
        ).drop_duplicates("image_id")
        rows = []
        for i, r in enumerate(subset.itertuples()):
            args = load(r)
            if not i:
                for _, func in calls:
                    func(*args)
            for j in range(2):
                for method, func in calls[:: (-1 if (i + j) % 2 else 1)]:
                    out = func(*args)
                    rows.append(
                        dict(
                            method=method,
                            iteration=j,
                            image_id=r.image_id,
                            ms=out["processing_time_ms"],
                            **out["timings"],
                        )
                    )
        df = pd.DataFrame(rows)
        write(W / "paired_runtime.csv", df)
        print(df.groupby("method")[["ms", "template_ms", "noise_ms"]].quantile([0.5, 0.95]))


if __name__ == "__main__":
    run()
