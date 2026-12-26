"""Recreate only the two documented calibration sources."""

from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np

from modules import m01_quality as m
from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram
from modules.m04_core.config import locked


def restore(root):
    for uid, name in [
        (
            "e026e107e041cfa5",
            "Potato___Late_blight/27f1b297-f65a-458f-80d9-0046fa4c8c11___RS_LB 4332.JPG",
        ),
        (
            "0ef10669364d0cca",
            "Potato___Early_blight/2c48971d-9f73-401d-a62a-f3729d08b6c2___RS_Early.B 7463.JPG",
        ),
    ]:
        assert m.image_id(name) == uid
        r = process_image(m.read_rgb(root / name), image_id=uid)
        print(uid, r.get("gamma"), sha256((root / name).read_bytes()).hexdigest())
        if uid.startswith("e"):
            target = Path("data/golden_ref.png")
            for level in [None, *range(10)]:
                params = [] if level is None else [cv2.IMWRITE_PNG_COMPRESSION, level]
                raw = cv2.imencode(".png", r["rgb"][:, :, ::-1], params)[1].tobytes()
                if (
                    sha256(raw).hexdigest()
                    == "d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205"
                ):
                    if not target.exists():
                        target.write_bytes(raw)
                    assert target.read_bytes() == raw
                    print("golden verified", level)
                    break
            else:
                raise ValueError("golden PNG mismatch")
            continue
        z = process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], r, mode="research")
        y = z["gray"]
        t = locked()["template"]
        digest = sha256(cv2.imencode(".png", y[192:216, 150:174])[1].tobytes()).hexdigest()
        print(z["method"], digest)
        assert t["sha256"] == digest
        p = Path("outputs/m03") / t["folder"] / "03_norm_local.npy"
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            np.save(p, y)
        assert np.array_equal(y, np.load(p))


if __name__ == "__main__":
    restore(Path("data/raw/PlantVillageDataset/PlantVillage"))
