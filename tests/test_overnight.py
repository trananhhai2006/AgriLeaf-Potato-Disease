"""Supplemental synthetic contracts, independent of the historic M4/M5 cohorts."""

import cv2
import numpy as np
import pandas as pd
import pytest
from PIL import Image

from experiments.m04 import data
from main_pipeline import parse, run
from modules import archive as ar
from modules.demo import frequency
from modules.m01_core.basic_metrics import diagnose, measure, rgb_to_gray
from modules.m02_core import point_operations as op
from modules.m03_core.config import locked as m3
from modules.m03_core.histogram import distribution, match_lut
from modules.m04_core.config import locked as m4
from modules.m04_core.convolution import byte
from modules.m04_core.template_matching import match, similarity
from modules.m04_spatial_filter import process_spatial
from modules.m05_core.filters import six_steps
from modules.m05_frequency import process_frequency
from modules.m06_edges import _edges
from modules.rle import rle_encode


def test_hand_scales():
    assert rgb_to_gray((255 * np.eye(3, dtype="uint8"))[None]).tolist() == [[76, 150, 29]]
    x = np.array([[0, 255], [0, 255]], np.uint8)
    assert list(measure(x).values()) == pytest.approx([0.5, 0.25, 1, 0.5])
    for v, k in [(0, "dark"), (255, "bright")]:
        flags = diagnose(measure(np.full_like(x, v)), m3()["legacy"])
        assert flags[k] and flags["blur"] and flags["low_contrast"]
    y = np.arange(101, dtype=np.uint8).reshape(1, -1)
    assert op.endpoints(y) == (2, 98)
    assert op.apply_lut(y, op.make_lut(op.stretch, 2, 98))[0, [0, 50, 100]].tolist() == [
        0,
        128,
        255,
    ]
    assert (op.slicing(y, 0, 49) > 0).mean() == 50 / 101
    h, p, c = distribution(x)
    assert h[[0, 255]].tolist() == [2, 2] and c[254] == p[0] == 0.5 and c[255] == 1
    ref = distribution(np.array([[10, 20]], np.uint8))[0]
    assert match_lut(h, ref)[x].tolist() == [[10, 20], [10, 20]]


def test_alignment_with_offset():
    t = np.array([[1, 2], [3, 4]], np.uint8)
    assert similarity(t + 10, t, "zncc")[0, 0] == pytest.approx(1, abs=1e-6)
    assert similarity(t + 10, t)[0, 0] == pytest.approx(130 / np.sqrt(30 * 630), abs=1e-6)
    assert not match(t, np.tile(t, (4, 4)))["matches"]
    assert not match(np.tile(t, (8, 8)), np.zeros_like(t))["matches"]


@pytest.mark.parametrize("i", range(8))
def test_eight_compass_directions(i):
    a = np.zeros((3, 3), np.uint8)
    rim = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
    for j in range(3):
        a[rim[(i + j) % 8]] = 255
    assert _edges(a, "kirsch", 0, 1)[1][1, 1] == 3825


def test_codec_wire_vectors():
    assert rle_encode(bytes(256))[-4:] == bytes([255, 0, 1, 0])
    assert ar.huffman_encode(b"ABBA")[-1:] == bytes([0x60])
    assert ar.lzw_encode(b"ABABABA").hex() == "0041004201000102"
    for x in [np.zeros((17, 31), np.uint8), np.arange(255, dtype=np.uint8).reshape(15, 17)]:
        m = (x > 63).astype(np.uint8) * 255
        data, meta = ar.encode(x, m, m)
        assert np.array_equal(ar.decode(data)[0], x)
        assert len(data) == meta["selected_bytes"]
        for i in [26, len(data) // 2, -5]:
            bad = bytearray(data)
            bad[i] ^= 1
            with pytest.raises(ValueError):
                ar.decode(bad)


def test_sampling_protocol(monkeypatch):
    # Synthetic allocation only. No source list is persisted.
    rows = []
    for split in ["calibration", "validation", "held"]:
        for label in ["a", "b", "healthy"]:
            for i in range(25):
                uid = f"{split}.{label}.{i}"
                rows.append({"split": split, "label": label, "image_id": uid, "rgb_sha256": uid})
    monkeypatch.setattr(data, "eligible", lambda x: x)
    x = pd.DataFrame(rows)
    out = data.cohort(x)
    assert out.equals(data.cohort(x))
    assert out.groupby("split").size().to_dict() == {
        "calibration": 50,
        "validation": 25,
        "held": 25,
    }
    assert out.image_id.nunique() == 100


@pytest.mark.parametrize("uid", ["cb183430d7d4a9dc", "bb8afc21170d60d4", "synthetic"])
def test_handoff_veto(uid):
    x = np.random.default_rng(101).integers(45, 170, (64, 65, 3), np.uint8)
    a = np.zeros(x.shape[:2], bool)
    a[5:-5, 5:-5] = True
    b = np.zeros_like(a)
    q = {
        "module": "M3",
        "version": "2.0",
        "config_sha256": m4()["m3_hash"],
        "image_id": uid,
        "review_required": uid == "synthetic",
        "mask_trusted": True,
    }
    z = process_spatial(x, a, b, q)
    assert z["prior_conflict"] == (uid != "synthetic") and z["review_required"]
    assert np.array_equal(z["rgb"], x)
    v = process_frequency(z["rgb"], a, b, z)
    assert v["inherited_review"] and v["review_required"] and np.array_equal(v["rgb"], x)
    with pytest.raises(ValueError):
        process_frequency(x, a, b, dict(z, config_sha256="bad"))


def test_demo_filters_match_independent_six_steps():
    y = np.random.default_rng(607).integers(0, 256, (37, 43), dtype=np.uint8)
    images = {}
    clean, trace = frequency(y, 0.18, images.__setitem__, order=3, selected="butterworth")
    for family in ("ideal", "gaussian", "butterworth"):
        for high, key in ((False, "low"), (True, "high")):
            *_, crop, err = six_steps(y, family, 0.18, order=3, high=high)
            np.testing.assert_array_equal(images[f"05_{family}_{key}"], byte(crop + 128 if high else crop))
            np.testing.assert_allclose(trace[family][key]["rms"], np.sqrt(np.mean(crop**2)))
            np.testing.assert_allclose(trace[family][key]["imag_error"], err)
    np.testing.assert_array_equal(clean, images["05_butterworth_low"])


def test_tuning_and_lineage(tmp_path):
    src = tmp_path / "input.png"
    y = np.random.default_rng(3).integers(0, 256, (85, 87), np.uint8)
    Image.fromarray(y).save(src)

    def go(key, *args):
        return run(parse(["--input", str(src), "--output", str(tmp_path / key), *args]))

    go("a", "--gamma", "1")
    b = go(
        "b",
        "--gamma",
        ".5",
        "--low",
        "80",
        "--high",
        "150",
        "--kernel",
        "3",
        "--sigma",
        ".7",
        "--d0",
        ".1",
        "--order",
        "4",
        "--family",
        "butterworth",
        "--amount",
        "0",
        "--canny-low",
        "10",
        "--canny-high",
        "40",
    )

    def read(name):
        return np.load(tmp_path / "b" / (name + ".npy"))

    photo = read("02_photo")
    assert np.array_equal(photo, np.floor(np.sqrt(y / 255.0) * 255 + 0.5))
    gray, roi, edges = ar.decode((tmp_path / "b/07_archive.bin").read_bytes())
    assert np.array_equal(roi, 255 * ((photo >= 80) & (photo <= 150)))
    clean = cv2.GaussianBlur(read("03_norm_local").astype(float), (3, 3), 0.7)
    assert np.array_equal(read("04_spatial_clean"), np.floor(clean + 0.5))
    filtered = six_steps(read("04_spatial_clean"), "butterworth", 0.1, 4)[5]
    assert np.array_equal(gray, np.clip(np.floor(filtered + 0.5), 0, 255))
    assert np.array_equal(gray, read("05_freq_clean")) and not b["M6"]["laplacian_applied"]
    assert np.array_equal(edges, cv2.Canny(gray, 10, 40))
    assert b["M6"]["G"]["applied"] == measure(gray)["sharpness"]
    assert not np.array_equal(gray, np.load(tmp_path / "a/06_sharpened.npy"))


@pytest.mark.parametrize(
    "flag,x",
    [
        ("sigma", "nan"),
        ("order", "33"),
        ("amount", "inf"),
        ("canny-high", "30"),
        ("canny-low", "-1"),
    ],
)
def test_bad_tuning(flag, x, tmp_path):
    with pytest.raises(SystemExit):
        parse(["--input", __file__, "--output", str(tmp_path), "--" + flag, x])


@pytest.mark.parametrize("stage", [4, 5])
def test_locked_split_logic_only(stage, monkeypatch, tmp_path):
    """In-memory synthetic candidates, not an attempt to recreate source evidence."""
    from experiments.m04 import protocol
    from experiments.m05 import data as data5

    target = protocol if stage == 4 else data5
    items = []
    for split in ["calibration", "validation", "held"]:
        for label in ["early", "late", "healthy"]:
            if stage == 5 and split == "validation" and label == "healthy":
                continue
            for i in range(40):
                uid = f"synthetic-{split}-{label}-{i}"
                items.append(
                    {
                        "image_id": uid,
                        "rgb_sha256": uid,
                        "image": uid,
                        "rgb_hash": uid,
                        "rgb_sha": uid,
                        "label": label,
                        "split": split,
                        "review_required": i == 0,
                        "calibration": split == "calibration",
                    }
                )
    x = pd.DataFrame(items)
    reserved = x.iloc[1::40]
    flagged = x[x.review_required]

    def table(path):
        if path.name == "sources.csv":
            return reserved
        if path.name == "inspection_queue.csv":
            return flagged
        if path.name in ("inputs.csv", "quality.csv", "optical_fit.csv"):
            return x
        raise AssertionError(path.name)

    out = []
    monkeypatch.setattr(target, "records", lambda: x)
    monkeypatch.setattr(target, "eligible", lambda df: df)
    monkeypatch.setattr(target.pd, "read_csv", table)
    monkeypatch.setattr(target, "write", lambda _, result: out.append(result))
    if stage == 4:
        protocol.split_sources()
        assert len(set(protocol.CASES)) == 26
    else:
        monkeypatch.setattr(data5, "rows", lambda: x)
        monkeypatch.setattr(data5, "LAB", tmp_path)
        data5.split()
    result = out[0]
    assert not set(result.image_id) & (set(reserved.image_id) | set(flagged.image_id))
    assert result.groupby("split").size().to_dict() == dict(
        zip(["calibration", "validation", "held"], [60, 30, 30] if stage == 4 else [70, 40, 40])
    )
