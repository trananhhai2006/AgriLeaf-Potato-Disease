"""Tạo bản sao ngoài dự án hoặc kiểm tra lại các tệp được bảo vệ."""

from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import time
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def protected():
    for folder in ["outputs/m04", "data", "outputs/m03", "outputs/m02", "outputs/m01"]:
        root = Path(folder)
        if not root.is_dir():
            raise FileNotFoundError(root)
        yield from (p for p in root.rglob("*") if p.is_file())
    for root in (Path("modules"), Path("configs")):
        for p in root.glob("m0[1234]*"):
            if p.is_file():
                yield p
            else:
                yield from p.rglob("*.py")


def main(dest, check):
    start = time.perf_counter()
    dest = dest.resolve()
    if dest.is_relative_to(Path.cwd()):
        raise ValueError("Đặt bản sao ngoài thư mục dự án")
    manifest = dest / "manifest.json"
    if check:
        hashes = {p.as_posix(): sha(p.read_bytes()) for p in protected()}
        if hashes != json.loads(manifest.read_bytes()):
            raise ValueError("Nguồn hoặc tệp được bảo vệ thay đổi")
    else:
        dest.mkdir(parents=True, exist_ok=False)
        subprocess.run(
            [
                "git",
                "archive",
                "--format=zip",
                "-o",
                str(dest / "source.zip"),
                "m04-complete-before-m05",
            ],
            check=True,
        )
        with zipfile.ZipFile(dest / "source.zip") as code:
            if code.testzip() is not None:
                raise ValueError("Bản sao mã nguồn lỗi")
        hashes = {}
        archive = dest / "protected.zip"
        with zipfile.ZipFile(archive, "x", allowZip64=True) as z:
            for p in protected():
                buf = p.read_bytes()
                hashes[p.as_posix()] = sha(buf)
                z.writestr(p.as_posix(), buf)
        manifest.write_text(json.dumps(hashes, sort_keys=True), encoding="utf8")
        with zipfile.ZipFile(archive) as z:
            if set(z.namelist()) != set(hashes) or any(
                sha(z.read(k)) != v for k, v in hashes.items()
            ):
                raise ValueError("Sai mã băm tệp lưu trữ")
    info = dict(
        n=len(hashes), digest=sha(manifest.read_bytes()), seconds=time.perf_counter() - start
    )
    (dest / ("verified.json" if check else "backup.json")).write_text(
        json.dumps(info), encoding="utf8"
    )
    print(info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    main(args.directory, args.check)
