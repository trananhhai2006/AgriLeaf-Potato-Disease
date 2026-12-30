"""Run an isolated rehearsal against the actual extracted files."""

import json
import os
import re
import subprocess
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

from experiments.check_agrileaf import OUT


def verify(work, python):
    archive = next(work.glob("*.zip"))
    result = json.loads((work / "result.json").read_bytes())
    assert result["sha256"] == sha256(archive.read_bytes()).hexdigest()
    unpack = work / "extracted"
    unpack.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for f in z.namelist():
            assert f.startswith(archive.stem + "/") and ".." not in Path(f).parts
            assert not re.search(
                r"(?:__pycache__|\.venv|\.git/|\.env|\.zip$|\.pyc$|\.key$|\.log$)", f, re.IGNORECASE
            )
            if f.endswith((".py", ".json", ".csv", ".md", ".bat", ".txt")):
                assert not re.search(rb"(?i)[A-Z]:[\\/]+Users[\\/]", z.read(f))
        z.extractall(unpack)
    root = (unpack / archive.stem).resolve()
    out = work / "outside"
    out.mkdir()

    def call(*args):
        return subprocess.check_output(
            [str(python), "-E", "-s", "-B", "-X", "utf8", *map(str, args)],
            cwd=out,
            text=True,
            encoding="utf8",
            env={
                **os.environ,
                "MPLCONFIGDIR": str(out.resolve() / "mpl"),
                "XDG_CACHE_HOME": str(out.resolve() / "cache"),
            },
        )

    script = root / "main_pipeline.py"
    assert (root / "requirements.txt").read_bytes() == Path("requirements/runtime.txt").read_bytes()
    for name, args in {
        "install": [
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-index",
            "-r",
            root / "requirements.txt",
        ],
        "pip": ["-m", "pip", "check"],
        "math": [root / "verify_whitebox.py"],
        "codec": [root / "verify_compression.py"],
    }.items():
        (work / (name + ".txt")).write_text(call(*args), "utf8")
    assert "--canny-high" in call(script, "--help")
    manifest = json.loads(Path("outputs/final_excellence/serial/sample.json").read_bytes())
    src = (Path("data/raw") / manifest["images"][1]["path"]).resolve()
    assert all(
        sha256(src.read_bytes()).digest() != sha256(p.read_bytes()).digest()
        for p in (root / "data/raw").glob("*")
    )
    sample = out / "Ảnh lá mới.jpg"
    sample.write_bytes(src.read_bytes())
    folders = list((root / "outputs").iterdir())
    reports = []
    for i, options in enumerate(
        [
            ["--gamma", "1"],
            [
                "--gamma",
                "0.7",
                "--low",
                "12",
                "--high",
                "122",
                "--kernel",
                "3",
                "--d0",
                "0.12",
                "--order",
                "5",
                "--family",
                "butterworth",
                "--sigma",
                ".8",
                "--canny-low",
                "20",
                "--canny-high",
                "90",
                "--amount",
                "0",
            ],
        ]
    ):
        if i:
            from PIL import Image

            sample = out / "Thử mới 2.png"
            with Image.open(Path("data/raw") / manifest["images"][12]["path"]) as im:
                im.resize((321, 203)).save(sample)
        path = (out / str(i)).resolve()
        call(script, "--input", sample.name, "--output", path, *options)
        folders.append(path)
        reports.append(json.loads((path / "metrics.json").read_bytes()))
    for stage in [1, 3, 4]:
        assert reports[0]["stages"][stage]["sha256"] != reports[1]["stages"][stage]["sha256"]
    assert reports[0]["roi_pct"] != reports[1]["roi_pct"]
    checks = []
    for path in folders:
        assert all((path / name).stat().st_size for name in OUT)
        data = call("-c", CHECK, root, path)
        checks.append(json.loads(data))
    values = {
        "sha256": result["sha256"],
        "python": call("-V").strip(),
        "help": True,
        "source": manifest["images"][1]["image_id"],
        "checks": checks,
        "verified": len(checks) * 3,
        "tuning": [
            {"mu": r["stages"][1]["mean"], "roi": r["roi_pct"], "G": r["M6"]["G"]["applied"]}
            for r in reports
        ],
    }
    (work / "rehearsal.json").write_text(json.dumps(values, indent=2))
    print(values)


CHECK = """
import sys,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
root,p=map(Path,sys.argv[1:])
sys.path.insert(0,str(root))
from modules import archive
from validation.reader import decode
from modules import demo
for module in list(sys.modules.values()):
 if getattr(module,"__file__",None) and getattr(module,"__name__","").startswith(("modules.","validation.")):assert Path(module.__file__).resolve().is_relative_to(root)
assert Path(archive.__file__).resolve().is_relative_to(root)
a=archive.decode((p/'07_archive.bin').read_bytes())
b=[np.load(p/'06_sharpened.npy'),np.asarray(Image.open(p/'02_roi_mask.png')),np.asarray(Image.open(p/'06_edges.png'))]
assert all(x.dtype==y.dtype==np.uint8 and x.shape==y.shape and np.array_equal(x,y) for x,y in zip(a,b,strict=True))
for x,y in zip(decode((p/'07_archive.bin').read_bytes()),b,strict=True):assert np.array_equal(x,y) and x.dtype==y.dtype
if p.name=="Early":
 for x,y in zip(decode((root/"validation/Early_lzw.bin").read_bytes()),b,strict=True):assert np.array_equal(x,y)
for file in p.glob("*.png"):
 with Image.open(file) as im:im.verify()
for file in p.glob("*.csv"):assert file.stat().st_size>10
r=json.loads((p/'metrics.json').read_bytes())
assert r['M7']['Cr']==sum(x.nbytes for x in b)/(p/'07_archive.bin').stat().st_size
for row in r['stages']:
 x=np.load(p/(row['stage']+'.npy'))
 assert x.dtype==np.uint8 and np.array_equal(x,np.asarray(Image.open(p/(row['stage']+'.png'))))
 v=x.astype(float)/255
 q=np.bincount(x.ravel());q=q[q>0]/x.size
 g=np.hypot(np.diff(v,axis=0,append=v[-1:]),np.diff(v,axis=1,append=v[:,-1:])).mean()
 assert np.allclose([row[k] for k in ['mean','variance','entropy','sharpness']],[v.mean(),v.var(),-q@np.log2(q),g],rtol=0,atol=1e-10)
 assert hashlib.sha256(x.tobytes()).hexdigest()==row['sha256']
x=np.load(p/'03_norm_local.npy').astype(float)
for kind,scores in r["M4"]["psnr_db"].items():
 for key,value in scores.items():
  mse=np.mean((np.asarray(Image.open(p/("04_"+kind+"_"+key+".png")))-x)**2)
  assert (not mse and value=="inf") or abs(value-10*np.log10(255**2/mse))<1e-9
print(json.dumps([p.name,list(a[0].shape),r['M7']['Cr']]))
"""

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
