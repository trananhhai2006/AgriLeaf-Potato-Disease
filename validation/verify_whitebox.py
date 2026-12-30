"""Run all analytic fixtures without the training corpus or pytest."""

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from modules import archive as a
from modules import rle
from modules.demo import spatial
from modules.m01_core import basic_metrics as m
from modules.m02_core import point_operations as op
from modules.m03_core import histogram as hist
from modules.m03_core import local
from modules.m04_core import convolution as c
from modules.m04_core import filters
from modules.m04_core import template_matching as tm
from modules.m05_core import filters as f
from modules.m05_core import fourier
from modules.m06_edges import _edges, _sharpen
from validation.whitebox.canny import canny, compass, conv, hysteresis


def suite():
    rows = []

    def check(label, target, result, tol=0):
        x, y = map(np.asarray, (target, result))
        e = float(np.max(abs(x.astype(complex) - y))) if x.shape == y.shape else None
        rows.append(
            {
                "case": label,
                "expected": str(x.tolist()),
                "actual": str(y.tolist()),
                "error": e,
                "tolerance": tol,
                "passed": e is not None and e <= tol,
            }
        )

    y = np.array([[0, 255], [0, 255]], np.uint8)
    check("M1 rgb_to_gray", [76, 150, 29], m.rgb_to_gray((np.eye(3, dtype="uint8") * 255)[None])[0])
    check("M1 gradients", [[[0, 0], [0, 0]], [[1, 0], [1, 0]]], m.gradients(y / 255))
    v = m.measure(y)
    check("M1 mean variance H G", [0.5, 0.25, 1, 0.5], list(v.values()))
    check(
        "M1 diagnose",
        [0, 0, 1, 0, 1],
        list(
            m.diagnose(
                v, {"dark": 0.5, "bright": 0.5, "low_contrast": 0.3, "low_entropy": 1, "blur": 0.6}
            ).values()
        ),
    )
    y = np.array([[0, 51], [102, 255]], np.uint8)
    for name, z, t in [
        ("negative", op.negative(y), [255, 204, 153, 0]),
        ("log", op.logarithm(y), [0, 182, 213, 255]),
        ("gamma", op.gamma_correct(y, 2), [0, 10, 41, 255]),
        ("LUT", op.apply_lut(y, op.make_lut(op.gamma_correct, 2)), [0, 10, 41, 255]),
        ("stretch", op.stretch(y, *op.endpoints(y)), [0, 50, 104, 255]),
        ("slice1", op.slicing(y, 51, 102), [0, 255, 255, 0]),
        ("slice2", op.slicing(y, 51, 102, 2), [0, 255, 255, 255]),
    ]:
        check("M2 " + name, t, z.ravel())
    check("M2 percentiles", [3.06, 245.82], op.endpoints(y), 1e-10)
    check("M2 ROI %", 50, 100 * np.mean(op.slicing(y, 51, 102) > 0))
    x = np.array([[0, 0], [1, 2]], np.uint8)
    h, p, q = hist.distribution(x, levels=3)
    check("M3 hist PDF CDF", [[2, 1, 1], [0.5, 0.25, 0.25], [0.5, 0.75, 1]], [h, p, q])
    check("M3 equal", [0, 1, 2], hist.equal_lut(h))
    check(
        "M3 match",
        [7, 8, 8],
        hist.match_lut(np.pad(h, (0, 253)), np.bincount([7, 8], minlength=256))[:3],
    )
    ramp = np.arange(9, dtype=np.uint8).reshape(3, 3)
    check("M3 sliding", 142, local.sliding(ramp, 3)[1, 1])
    check("M3 clip + redistribute", [4, 2, 1, 1], local.redistribute(np.array([7, 1, 0, 0]), 2))
    for engine in ["numpy", "opencv"]:
        for flip, t in [(False, 240), (True, 120)]:
            check(
                f"M4 correlate flip={flip} {engine}",
                t,
                c.correlate(ramp + 1, ramp, convolve=flip, engine=engine)[1, 1],
                1e-10,
            )
    for fast in [False, True]:
        for method, t in [("cosine", 2 / np.sqrt(5)), ("zncc", 1)]:
            check(
                f"M4 {method} {fast}",
                t,
                tm.similarity(
                    np.array([[1, 0]], np.uint8), np.array([[2, 1]], np.uint8), method, fast
                )[0, 0],
                1e-6,
            )
    for name, v in [
        ("mean", np.ones(3) / 3),
        ("binomial", np.array([1, 2, 1]) / 4),
        ("gaussian", np.array([1, 1.6487212707001282, 1]) / 3.648721270700128),
    ]:
        check("M4 " + name, v, c.kernel(name, 3), 1e-10)
        for eng in ["numpy", "opencv"]:
            check(
                "M4 separable " + name + " " + eng,
                4,
                c.separable(ramp, v, v, engine=eng)[1, 1],
                1e-10,
            )
    check("M4 median", [4, 4], [filters.median(ramp)[1, 1], cv2.medianBlur(ramp, 3)[1, 1]])
    mse = np.mean((np.array([0.0, 2]) - np.array([0.0, 0])) ** 2)
    check("M4 MSE PSNR", [2, 45.120503652], [mse, 10 * np.log10(255**2 / mse)], 1e-8)
    samples = {}
    _, r = spatial(ramp, 3, 45607, samples.__setitem__)
    for noise, values in r["psnr_db"].items():
        for key, db in values.items():
            z = samples["04_" + noise + "_" + key]
            delta = sum((int(a0) - int(b0)) ** 2 for a0, b0 in zip(ramp.flat, z.flat, strict=True))
            if delta:
                check(
                    "M4 PSNR " + noise + " " + key, 20 * np.log10(765 / np.sqrt(delta)), db, 1e-10
                )
            else:
                check("M4 PSNR " + noise + " " + key, True, db == "inf")
    u = [[1, 2], [3, 4]]
    F = [[10, -2], [-4, 0]]
    for direct in [True, False]:
        check("M5 DFT " + str(direct), F, fourier.dft2(u, direct=direct), 1e-10)
    check("M5 fft2", F, np.fft.fft2(u))
    for name, z in [("shift", fourier.shift(F)), ("forward", fourier.forward(u))]:
        check("M5 " + name, [[0, -4], [-2, 10]], z)
    check("M5 inverse", u, fourier.dft2(F, inverse=True), 1e-10)
    for name, s, t in [
        ("ideal", 0, 1),
        ("gaussian", 0.36787944117144233, 0.6065306597126334),
        ("butterworth", 0.2, 0.5),
    ]:
        target = np.array([[s, t], [t, 1.0]])
        for hp in [False, True]:
            check(
                "M5 " + name + (" HP" if hp else " LP"),
                1 - target if hp else target,
                f.transfer((2, 2), name, 0.5, high=hp),
                1e-10,
            )
        check(
            "M5 LP+HP " + name,
            u,
            sum(f.six_steps(np.array(u), name, 0.5, high=i)[5] for i in [True, False]),
            1e-10,
        )
    for name, n in [("roberts", 20), ("prewitt", 360), ("sobel", 640)]:
        check("M6 " + name, np.sqrt(n), _edges(ramp, name, 50, 150)[1][1, 1], 1e-5)
    for i in range(8):
        z = np.zeros(9, np.uint8)
        z[np.roll([0, 1, 2, 5, 8, 7, 6, 3], -i)[:3]] = 1
        check("M6 compass " + str(i), 15, compass(z.reshape(3, 3))[i, 1, 1])
        check("M6 Kirsch " + str(i), 15, _edges(z.reshape(3, 3), "kirsch", 0, 1)[1][1, 1])
    z = np.zeros_like(ramp)
    z[1, 1] = 40
    check("M6 Laplacian", 320, _edges(z, "laplacian", 0, 1)[1][1, 1])
    check(
        "M6 sharpening",
        80,
        _sharpen(np.repeat(z[:, :, None], 3, axis=2), z > 0, z < 0, "laplacian", 0.5, 1)[0][
            1, 1, 0
        ],
    )
    check(
        "M6 Laplace signed",
        -320,
        conv(z.astype(float), np.array([[2, 0, 2], [0, -8, 0], [2, 0, 2]]))[1, 1],
    )
    k = np.outer([1, 1, 1], [-1, 0, 1])
    check("M6 Prewitt xy", [6, 18], [conv(ramp, k)[1, 1], conv(ramp, k.T)[1, 1]])
    step = np.tile(np.array([0, 0, 100, 100, 100], np.uint8), (5, 1))
    dx, dy, mag, ang, n, edges = canny(step)
    check(
        "M6 Canny dx dy magnitude angle NMS",
        [400, 0, 400, 0, 400, 0],
        [dx[2, 1], dy[2, 1], mag[2, 1], ang[2, 1], n[2, 1], n[2, 2]],
    )
    check("M6 Canny interior", [[1, 0, 0]] * 3, edges[1:-1, 1:-1])
    check("M6 OpenCV interior", [[1, 0, 0]] * 3, (cv2.Canny(step, 50, 150) > 0)[1:-1, 1:-1])
    check(
        "M6 weak links", [[1, 1, 1, 0, 0]], hysteresis(np.array([[151, 80, 60, 50, 80]]), 50, 150)
    )
    stream = rle.rle_encode(b"A" * 256 + b"B")
    check("M7 RLE", [255, 65, 1, 65, 1, 66], list(stream[14:]))
    check("M7 RLE inverse", True, rle.rle_decode(stream) == b"A" * 256 + b"B")
    check("M7 Huffman tree", [65, 66], a.tree({65: 2, 66: 2}))
    tree = a.tree({65: 3, 66: 2, 67: 1})
    codes = {}

    def walk(node, path):
        if isinstance(node, int):
            codes[node] = path
        else:
            walk(node[0], path + "0")
            walk(node[1], path + "1")

    walk(tree, "")
    check(
        "M7 prefix-free",
        True,
        all(not s.startswith(t) for k, s in codes.items() for j, t in codes.items() if j != k),
    )
    h = a.huffman_encode(b"ABBA")
    check("M7 Huffman 0110 padding", [0, 2, 65, 0, 0, 0, 2, 66, 0, 0, 0, 2, 96], list(h))
    check("M7 Huffman inverse", True, a.huffman_decode(h, 4) == b"ABBA")
    codes = a.lzw_encode(b"ABABABA")
    check("M7 LZW AB BA ABA", [65, 66, 256, 258], np.frombuffer(codes, ">u2"))
    check("M7 LZW inverse", True, a.lzw_decode(codes, 7) == b"ABABABA")
    _blob, r = a.encode(x, x, x)
    check("M7 Cr Dr", [12 / 78, 1 - 78 / 12], [r["Cr"], r["Dr"]], 1e-10)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("outputs/whitebox"))
    folder = parser.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    rows = suite()
    for r in rows:
        print("PASS" if r["passed"] else "FAIL", r["case"], r["error"], "" if r["passed"] else r)
    (folder / "results.json").write_text(json.dumps(rows, indent=2, allow_nan=False), "utf8")
    with (folder / "results.csv").open("w", newline="") as stream:
        w = csv.DictWriter(stream, rows[0])
        w.writeheader()
        w.writerows(rows)
    print(sum(r["passed"] for r in rows), "/", len(rows))
    raise SystemExit(int(not all(r["passed"] for r in rows)))
