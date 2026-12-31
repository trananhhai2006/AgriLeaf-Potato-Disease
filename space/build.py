"""Build a flat upload folder for the Hugging Face Space, without raw data."""

import argparse
import shutil
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "outputs" / "space"
SOURCES = ("main_pipeline.py", "web_demo.py", "configs/*.json", "modules/*.py",
           "web/*.py", "web/*.html", "web/static/*.css", "web/static/*.js", "web/static/*.svg")


def build(samples=False):
    DEST.mkdir(parents=True, exist_ok=True)
    for name in ("app.py", "README.md"):
        shutil.copyfile(ROOT / "space" / name, DEST / name)
    runtime = (ROOT / "requirements/runtime.txt").read_text(encoding="utf8")
    # The web path uses neither plotting nor the RGB evaluation notebooks.
    runtime = "\n".join(line for line in runtime.splitlines()
                        if not line.startswith(("matplotlib==", "scikit-image==")))
    runtime = runtime.replace("opencv-python==", "opencv-python-headless==")
    web = (ROOT / "requirements/web.txt").read_text(encoding="utf8")
    requirements = web.replace("-r runtime.txt", runtime.strip())
    (DEST / "requirements.txt").write_text(
        requirements.rstrip() + "\na2wsgi==1.10.10\n", encoding="utf8"
    )
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *SOURCES], cwd=ROOT
    ).decode().split("\0")
    if samples:
        names.extend(f"data/web_samples/{key}.jpg" for key in ("healthy", "early", "late"))
    with ZipFile(DEST / "agrileaf.zip", "w", compression=ZIP_DEFLATED) as archive:
        for name in filter(None, names):
            path = ROOT / name
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Missing or linked file: {name}")
            archive.write(path, name)
    print(DEST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", action="store_true", help="Include three public demo JPGs")
    build(parser.parse_args().samples)
