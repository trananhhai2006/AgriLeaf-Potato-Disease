"""Offline round-trip and negative-test harness for ALF2."""

import argparse
import io
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np

from modules import archive as a
from modules.rle import rle_decode, rle_encode

ROOT = Path(__file__).resolve().parent


def reject():
    x = np.array([[1, 2, 2]], np.uint8)
    blob = a.encode(x, x, x, codec="huffman")[0]

    def patch(i, v):
        raw = blob[:i] + v + blob[i + len(v) : -4]
        return raw + struct.pack(">I", zlib.crc32(raw))

    cases = [
        (a.decode, (b"x",)),
        (a.decode, (blob[:-1],)),
        (a.decode, (blob[:-1] + bytes([blob[-1] ^ 1]),)),
        (a.decode, (patch(0, b"BAD!"),)),
        (a.decode, (patch(4, bytes(4)),)),
        (a.decode, (patch(13, b"\x03"),)),
        (a.decode, (patch(14, bytes(4)),)),
        (a.decode, (patch(26, bytes(2)),)),
        (a.lzw_decode, (b"\xff\xff", 1)),
        (a.lzw_decode, (b"X", 1)),
        (rle_decode, (rle_encode(b"A")[:-2] + b"\0A",)),
        (a.huffman_decode, (a.huffman_encode(b"ABBA")[:-1] + b"a", 4)),
    ]
    for f, args in cases:
        try:
            f(*args)
        except ValueError:
            continue
        raise AssertionError(f.__name__)
    return len(cases)


def verify(folder, inputs):
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(45607)
    cases = {}
    for k, shape in [
        ("single", (1, 1)),
        ("constant", (16, 32)),
        ("long", (1, 1025)),
        ("odd", (17, 29)),
        ("boundary", (401, 401)),
    ]:
        cases[k] = tuple(
            rng.integers(0, 256, shape, dtype=np.uint8)
            if k in ("odd", "boundary")
            else np.full(shape, 100 * i, np.uint8)
            for i in range(3)
        )
    for path in inputs:
        planes = tuple(
            cv2.imdecode(np.fromfile(path / (s + ".png"), np.uint8), 0)
            for s in ["06_sharpened", "02_roi_mask", "06_edges"]
        )
        cases[path.name] = planes
    rows = []
    files = []
    truth = []
    for name, planes in cases.items():
        y = planes[0].tobytes()
        for codec, fn in zip(a.CODECS, [a.huffman_encode, a.lzw_encode], strict=True):
            start = perf_counter()
            stream = fn(y)
            masks = [rle_encode(x.tobytes()) for x in planes[1:]]
            enc = (perf_counter() - start) * 1000
            blob, r = a.encode(*planes, codec=codec)
            assert blob[26:-4] == stream + b"".join(masks)
            path = folder / (name + "_" + codec + ".bin")
            path.write_bytes(blob)
            files.append(str(path))
            truth.extend(planes)
            start = perf_counter()
            out = a.decode(blob)
            dec = (perf_counter() - start) * 1000
            assert all(
                np.array_equal(x, z) and x.dtype == z.dtype
                for x, z in zip(planes, out, strict=True)
            )
            head = 0 if codec == "lzw" else 2 + 5 * int.from_bytes(stream[:2], "big")
            if name == "boundary" and codec == "lzw":
                assert len(stream) // 2 > 65281
            rows.append(
                {
                    "case": name,
                    "codec": codec,
                    "gray_payload": len(stream) - head,
                    "gray_metadata": head,
                    "rle_total": sum(map(len, masks)),
                    "container": 30,
                    "raw": len(y) * 3,
                    "png": sum(len(cv2.imencode(".png", x)[1]) for x in planes),
                    "total": len(blob),
                    "Cr": r["Cr"],
                    "Dr": r["Dr"],
                    "encode_ms": enc,
                    "decode_ms": dec,
                    "exact": True,
                }
            )
    result = io.BytesIO(
        subprocess.check_output(
            [sys.executable, "-I", "-B", str(ROOT / "validation/reader.py"), *files]
        )
    )
    for x in truth:
        z = np.load(result, allow_pickle=False)
        assert z.dtype == x.dtype and np.array_equal(x, z)
    assert not result.read() and any(r["Cr"] < 1 for r in rows)
    report = {"rejected": reject(), "verified": len(truth), "rows": rows}
    (folder / "benchmark.json").write_text(json.dumps(report, indent=2, allow_nan=False), "utf8")
    print(
        len(rows), "archives,", len(truth), "planes exact,", report["rejected"], "invalid rejected"
    )
    for r in rows:
        print(r["case"], r["codec"], r["total"], round(r["Cr"], 4))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("outputs/compression"))
    parser.add_argument("cases", nargs="*", type=Path)
    opt = parser.parse_args()
    verify(
        opt.out,
        opt.cases
        or [p for p in sorted((ROOT / "outputs").glob("*")) if (p / "07_archive.bin").exists()],
    )
