import numpy as np
import pytest

from modules.archive import encode
from modules.m04_core.template_matching import match
from validation.reader import decode
from validation.whitebox.canny import canny
from validation.verify_compression import reject
from validation.verify_whitebox import suite


def test_independent():
    rows = suite()
    assert len(rows) >= 78 and all(row["passed"] for row in rows)


def test_reject():
    assert reject() == 12


@pytest.mark.parametrize("codec", ["huffman", "lzw"])
def test_independent_codec(codec):
    planes = np.random.default_rng(42).integers(0, 256, (3, 37, 101), dtype=np.uint8)
    blob, r = encode(*planes, codec=codec)
    assert r["codec"] == codec and np.array_equal(np.stack(list(decode(blob))), planes)


def test_direction():
    x = np.tile(np.array([0, 0, 80, 80, 80], np.uint8), (5, 1))
    assert np.array_equal(canny(x, smooth=True)[-1].T, canny(x.T, smooth=True)[-1])
    assert canny(x.T)[3][2, 2] == 90


def test_candidates():
    y = np.random.default_rng(42).integers(0, 256, (33, 51), dtype=np.uint8)
    t = y[7:20, 23:36].copy()
    r = match(y, t, scales=(1,))
    assert r["matches"] and r["candidate"]["x"] == 23 and r["candidate"]["y"] == 7
    r = match(y, np.rot90(t), scales=(1,))
    assert r["candidate"] and not r["matches"] and r["reason"] == "below_zncc"
    assert match(y, t * 0)["candidate"] is None
