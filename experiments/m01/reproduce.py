"""Khôi phục mã nghiên cứu trong thư mục mới, tách khỏi kết quả đã nghiệm thu."""
from __future__ import annotations

import argparse
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

from modules.m01_quality import ROOT

TAG = "m01-v2.1-before-consolidation"
COMMIT = "e4ec2022e558b0dd6c3e0dd52cba2fcf036818a5"
STAGES = (
    "m01_quality",
    "m01_v2_experiment extract", "m01_v2_experiment fit", "m01_v2_experiment evaluate",
    "m01_v2_experiment report", "m01_v2_blur_study", "m01_v2_experiment benchmark",
    "m01_v21_collect fit", "m01_v21_spatial fit", "m01_v21_calibration",
    "m01_v21_collect hold", "m01_v21_spatial hold", "m01_v21_evaluation",
    "m01_v21_experiment", "m01_v21_performance",
)


def restore(folder: Path) -> None:
    """Chỉ giải nén mã nguồn đúng mốc đã kiểm tra. Không sửa nhánh Git."""
    folder = folder.resolve()
    if folder.is_relative_to(ROOT.resolve()) or folder.exists():
        raise ValueError("Cần thư mục mới bên ngoài dự án")
    git = ["git", "-C", str(ROOT)]
    commit = subprocess.check_output([*git, "rev-parse", TAG + "^{commit}"], text=True).strip()
    if commit != COMMIT:
        raise ValueError("Tag khôi phục không đúng mốc")
    data = subprocess.check_output([*git, "archive", "--format=zip", COMMIT])
    folder.mkdir(parents=True, exist_ok=False)
    with ZipFile(BytesIO(data)) as archive:
        archive.extractall(folder)


def replay(folder: Path) -> None:
    """Tạo hẳn bản sao đầu vào để mã lịch sử không thể ghi đè tệp gốc."""
    folder = folder.resolve()
    restore(folder)
    for path in ("data/raw", "outputs/m02"):
        source = ROOT / ("outputs/research/m02/v1" if path == "outputs/m02" else path)
        shutil.copytree(source, folder / path, dirs_exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(folder), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    for stage in STAGES:
        print(stage, flush=True)
        subprocess.run([sys.executable, "-m", *("modules." + stage).split()],
                       check=True, cwd=folder, env=env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--full", action="store_true", help="Sao chép đầu vào và tái chạy tất cả nghiên cứu")
    options = parser.parse_args()
    (replay if options.full else restore)(options.folder)
