from zipfile import ZipFile

import numpy as np
import pytest
from PIL import Image

from main_pipeline import parse, run
from modules import archive as ar
from modules import demo
from modules.m04_core.template_matching import match
from modules.m06_edge_sharpen import compare
from modules.m06_edges import _edges


@pytest.mark.parametrize("shape", [(1, 1), (3, 301), (35, 37), (301, 401)])
def test_both_codecs(shape):
    y = np.random.default_rng(607).integers(0, 256, shape, dtype="uint8")
    for gray in (y, np.full_like(y, 255)):
        for enc, dec in [(ar.huffman_encode, ar.huffman_decode), (ar.lzw_encode, ar.lzw_decode)]:
            raw = gray.tobytes()
            encoded = enc(raw)
            assert dec(encoded, len(raw)) == raw
            with pytest.raises(ValueError):
                dec(encoded[:-1], len(raw))
        planes = (gray, np.zeros_like(y), (y > 128).astype("uint8") * 255)
        blob, info = ar.encode(*planes)
        assert info["Cr"] == 3 * y.size / len(blob)
        assert info["Dr"] == 1 - 1 / info["Cr"]
        for a, b in zip(planes, ar.decode(blob), strict=True):
            assert a.dtype == b.dtype and np.array_equal(a, b)
        for cut in (0, 25, len(blob) - 1):
            with pytest.raises(ValueError):
                ar.decode(blob[:cut])


@pytest.mark.parametrize("kind", ["roberts", "kirsch"])
def test_compass(kind):
    a = np.full((11, 13), 255, np.uint8)
    assert not _edges(a, kind, 1, 2)[1].any()
    a[:, :6] = 0
    e, z = _edges(a, kind, 1, 2)
    assert not e[:, [0, -1]].any() and e[:, 5].all()
    assert z[0, 5] == pytest.approx(np.sqrt(2) * 255 if kind == "roberts" else 15 * 255)
    for b in [a, a.T, 255 - a, 255 - a.T]:
        assert _edges(b, kind, 1, 2)[1].max() == pytest.approx(z.max())


def test_location_and_protection(tmp_path, monkeypatch):
    y = np.random.default_rng(90).integers(0, 256, (63, 57), dtype="uint8")
    t = y[17:41, 13:37]
    loc = match(y, t, scales=(1.0,))
    b = loc["matches"][0]
    assert (b["x"], b["y"]) == (13, 17)
    assert match(np.zeros_like(y), t)["status"] == "no_match"
    monkeypatch.setattr(demo, "TEMPLATE", tmp_path / "absent")
    assert demo.locate(y)["status"] == "missing_template"
    lesion = y > 128
    out, maps, trial, meta = compare(
        y, {"leaf_mask": ~(y == 0), "lesion_mask": lesion, "review_required": True}, loc
    )
    assert len(maps) == len(meta["box_edge_pixels"]) == 6
    assert np.array_equal(out, y) and np.array_equal(trial[lesion], y[lesion])


def task(path, out, *args):
    return run(parse(["--input", str(path), "--output", str(out), *args]))


@pytest.mark.parametrize("suffix", ["png", "jpg"])
def test_cli(tmp_path, suffix):
    y = np.random.default_rng(9).integers(0, 256, (65, 67, 3), dtype="uint8")
    if suffix == "png":
        y[:] = 97
    p = tmp_path / ("ảnh lá." + suffix)
    Image.fromarray(y).save(p)
    a, b = tmp_path / "A", tmp_path / "B"
    x = task(p, a)
    z = task(p, b)
    for v in (x, z):
        v["M4"].pop("timing")
    assert x == z
    for f in a.glob("*.npy"):
        assert np.array_equal(np.load(f), np.load(b / f.name))
    assert x["M7"]["verified_planes"] == 3
    if suffix == "png":
        assert not np.ptp(np.load(a / "06_sharpened.npy"))


def test_errors(tmp_path):
    p = tmp_path / "bad.png"
    with pytest.raises(SystemExit):
        task(p, tmp_path / "out")
    p.write_bytes(b"broken")
    with pytest.raises(OSError):
        task(p, tmp_path / "out")
    for opt, val in [
        ("gamma", "nan"),
        ("kernel", "4"),
        ("seed", "-1"),
        ("low", "80"),
        ("high", "260"),
        ("d0", "0"),
    ]:
        with pytest.raises(SystemExit):
            task(p, tmp_path / "out", "--" + opt, val)


def test_directory_and_zip(tmp_path):
    from experiments.m06_m07.benchmark import CLASSES, build

    root = tmp_path / "PlantVillage"
    z = tmp_path / "old.zip"
    with ZipFile(z, "w") as archive:
        for i, c in enumerate(CLASSES):
            p = root / c / "example.JPG"
            p.parent.mkdir(parents=True)
            rgb = np.random.default_rng(i).integers(0, 256, (64, 64, 3), dtype=np.uint8)
            Image.fromarray(rgb).save(p)
            archive.write(p, "base/plantvillage dataset/color/" + c + "/example.JPG")
    a = build(root, tmp_path / "folder", per_class=1)
    b = build(z, tmp_path / "zipped", per_class=1)
    assert a["images"] == b["images"] == 3
    assert a["png_bytes_total"] == b["png_bytes_total"]


def test_small_matrices():
    from experiments.local_math import verify

    assert "DFT" in verify()


def test_growth_and_alternate_codec():
    from modules.m07_compression import decode_archive, encode_archive

    rng = np.random.default_rng(607)
    gray = rng.integers(0, 256, (65, 65), dtype=np.uint8)
    mask = (gray > 127).astype(np.uint8) * 255
    blob, m = encode_archive(gray, mask, mask)
    assert m["Cr"] < 1 and m["Dr"] < 0 and m["codec"] == "huffman"
    assert np.array_equal(decode_archive(blob)[0], gray)
    blob, m = encode_archive(np.zeros_like(gray), mask, mask)
    assert m["codec"] == "lzw" and not decode_archive(blob)[0].any()
    for i in [0, 3, 12, 13]:
        bad = bytearray(blob)
        bad[i] = 255
        with pytest.raises(ValueError):
            decode_archive(bytes(bad))


def test_real_api_new_detectors():
    from modules.m05_core.config import digest, locked
    from modules.m06_edge_sharpen import process_edges

    y = np.zeros((16, 16, 3), np.uint8)
    y[:, 8:] = 255
    a = np.ones(y.shape[:2], bool)
    cfg = locked()
    report = {
        "version": cfg["version"],
        "module": "M5",
        "image_id": "step",
        "config_sha256": digest(cfg),
        "review_required": False,
        "mask_trusted": True,
    }
    for kind in ["kirsch", "roberts"]:
        assert process_edges(y, a, ~a, report, detector=kind)["edge_map"][:, 7].all()
