"""Create figures and quantitative tables from the fixed overnight cohort."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import cv2
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from modules.m01_core.basic_metrics import measure
from modules.m03_core.local import tiled

ROOT = Path("outputs/final_excellence")
ST = ROOT / "serial"
TUNE = ROOT / "tuning"
NAMES = ["Early", "Late", "Healthy"]


def read(path):
    return json.loads(path.read_bytes())


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    sample = read(ST / "sample.json")["images"]
    runs = read(ST / "runs.json")[:30]
    assert len(sample) == len(runs) == 30 and all(r["exact"] for r in runs)
    paths = [ST / r["uid"] for r in runs]
    metrics = [read(p / "metrics.json") for p in paths]
    assert all(m["input_sha256"] == s["sha256"] for m, s in zip(metrics, sample))
    subset = [metrics[i] for i in (0, 10, 20)]
    base = paths[0]
    edges = [read(p / "continuity.json") for p in paths]
    timing = read(ST / "summary.json")["ms"]
    tune = read(TUNE / "controls.json")
    charts = {}
    tables = {}

    def plot(key, fig):
        path = folder / (key + ".png")
        fig.tight_layout(pad=0.7)
        fig.savefig(path, dpi=160, facecolor="white")
        plt.close(fig)
        charts[key] = path

    def panel(key, labels, files, n=3):
        fig, axes = plt.subplots(
            len(files) // n, n, figsize=(9, 3 * len(files) // n + 0.35), squeeze=False
        )
        for ax, label, f in zip(axes.flat, labels, files, strict=True):
            ax.imshow(
                np.asarray(Image.open(f)) if isinstance(f, Path) else f,
                cmap="gray",
                vmin=0,
                vmax=255,
            )
            ax.set_title(label, fontsize=11)
            ax.axis("off")
        plot(key, fig)

    def grid(key, names, labels, n=3):
        panel(key, labels, [base / (k + ".png") for k in names.split()], n)

    def matrix(key, headers, rows):
        tables[key] = [headers.split("|")] + [
            [f"{v:.4f}" if isinstance(v, float) else str(v) for v in r] for r in rows
        ]

    fig, ax = plt.subplots(figsize=(9, 3.5))
    ax.axis("off")
    for i, text in enumerate(
        [
            "M1\nXám và QA",
            "M2\nLUT và ROI",
            "M3\nCDF, CLAHE",
            "M4\nLọc và mẫu",
            "M5\nFFT",
            "M6\nNét và biên",
            "M7\nALF2",
        ]
    ):
        x, y = (0.11 + 0.26 * i, 0.75) if i < 4 else (0.89 - 0.26 * (i - 4), 0.21)
        ax.text(
            x,
            y,
            text,
            ha="center",
            va="center",
            color="white",
            fontsize=12,
            bbox={"boxstyle": "round,pad=.7", "fc": "#135950", "ec": "none"},
        )
        if i in (0, 1, 2, 4, 5):
            sign = 1 if i < 3 else -1
            ax.annotate(
                "", (x + 0.17 * sign, y), (x + 0.09 * sign, y), arrowprops={"arrowstyle": "->"}
            )
    ax.annotate("", (0.89, 0.38), (0.89, 0.58), arrowprops={"arrowstyle": "->"})
    ax.text(0.01, 0.09, "ROI từ M2\nđi thẳng tới M7", fontsize=11)
    plot("flow", fig)
    panel("classes", NAMES, [Path("data/raw") / sample[i]["path"] for i in (0, 10, 20)])
    grid("gray", "01_gray 02_negative 02_log", ["Xám M1", "Âm bản", "Log"])
    panel(
        "gamma",
        ["Gamma 1", "Gamma 0,65", "Stretch 2–98%"],
        [TUNE / "base/02_photo.png", TUNE / "gamma/02_photo.png", base / "02_stretch.png"],
    )
    grid(
        "roi",
        "02_roi_mask 02_overlay 02_candidate",
        ["ROI sáng 33–78", "Phủ ROI", "Nghi tổn thương"],
    )
    grid("match", "02_photo 03_equalized 03_matched", ["Gamma", "Cân bằng", "Khớp tham chiếu"])
    grid("local", "03_matched 03_local 03_norm_local", ["Sau matching", "AHE", "CLAHE"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    for k, label in [("02_photo", "M2"), ("03_matched", "Khớp"), ("03_norm_local", "CLAHE")]:
        h = np.bincount(np.array(Image.open(base / (k + ".png"))).ravel(), minlength=256)
        for i, ax in enumerate(axes):
            ax.plot((h.cumsum() if i else h) / h.sum(), label=label, lw=1)
            ax.set(xlabel="Mức xám", ylabel="CDF" if i else "Xác suất")
            ax.legend(fontsize=8)
    plot("hist", fig)
    src = np.load("outputs/m03/processing/Potato___Early_blight/0ef10669364d0cca/03_norm_local.npy")
    marked = cv2.cvtColor(src, cv2.COLOR_GRAY2RGB)
    cv2.rectangle(marked, (150, 192), (173, 215), (255, 167, 0), 2)
    panel(
        "position",
        ["Mẫu 24 × 24", "Nguồn hiệu chuẩn", "Ảnh nhòe tổng hợp"],
        [Path("data/template.png"), marked, ST / "case_nhòe/04_location.png"],
    )
    grid(
        "noise",
        "03_norm_local 04_noise_salt_pepper 04_noise_gaussian",
        ["Chuẩn M3", "Muối tiêu 5%", "Gaussian σ = 15"],
    )
    grid(
        "fourier",
        "05_pad spectrum 05_transfer 05_filtered_spectrum 05_inverse 05_freq_clean",
        ["Đệm", "Log biên độ", "Mặt nạ H", "Phổ sau lọc", "Nghịch đảo", "Cắt"],
        3,
    )
    grid(
        "filters",
        " ".join(
            f"05_{k}_{mode}"
            for mode in ["low", "high"]
            for k in ["ideal", "gaussian", "butterworth"]
        ),
        [s + " " + t for s in ["Thấp", "Cao"] for t in ["lý tưởng", "Gaussian", "Butterworth"]],
    )
    from modules.m05_core.filters import six_steps

    fig, ax = plt.subplots(figsize=(9, 3))
    step = np.tile((np.arange(256) >= 128) * 255.0, (64, 1))
    ax.plot(step[0], "k--", label="Bước")
    for k in metrics[0]["M5"]:
        ax.plot(six_steps(step, k, 0.18, padding="none")[5][0], label=k)
    ax.set(xlim=(102, 154), xlabel="Cột (pixel)", ylabel="Cường độ trước cắt")
    ax.legend(fontsize=8)
    plot("ring", fig)
    kinds = list(edges[0])
    grid("edges", " ".join("06_edge_" + k for k in kinds), kinds)
    panel(
        "sharp",
        ["Trước", "Ứng viên", "Áp dụng"],
        [paths[10] / (s + ".png") for s in ("05_freq_clean", "06_laplacian_trial", "06_sharpened")],
    )
    panel(
        "cases",
        ["Thiếu sáng", "Quá sáng", "Nhiễu"],
        [ST / ("Lá thử " + s + ".png") for s in ["tối", "sáng", "nhiễu"]],
    )
    grid("archive", "06_sharpened 02_roi_mask 06_edges", ["Xám M6", "ROI M2", "Canny M6"])
    for key, x, series, ylabel in [
        (
            "runtime",
            list(timing),
            {"P50": [v[0] for v in timing.values()], "P95": [v[1] for v in timing.values()]},
            "Thời gian (ms)",
        ),
        (
            "size",
            NAMES,
            {k: [m["M7"]["archive_bytes"][k] for m in subset] for k in ("huffman", "lzw")}
            | {"PNG": [m["M7"]["png_bytes"] for m in subset]},
            "Dung lượng (byte)",
        ),
        (
            "edgeplot",
            kinds,
            {
                "Gốc": [np.mean([r[k]["components"] for r in edges]) for k in kinds],
                "Thêm nhiễu": [np.mean([r[k]["noise_components"] for r in edges]) for k in kinds],
            },
            "Số thành phần 8 liên thông",
        ),
    ]:
        fig, ax = plt.subplots(figsize=(9, 3.3))
        for i, (s, vals) in enumerate(series.items()):
            ax.bar(
                np.arange(len(x)) + (i - (len(series) - 1) / 2) * 0.24,
                vals,
                0.24,
                label=s,
                color=["#146456", "#d48231", "#6384b1"][i],
            )
        ax.set_xticks(range(len(x)), x)
        ax.set_ylabel(ylabel)
        ax.legend(fontsize=9, loc="upper left" if key == "runtime" else "best")
        plot(key, fig)
    matrix(
        "qa",
        "Ảnh|µ|σ²|E (bit)|G",
        [
            [n, *[m["stages"][0][k] for k in ["mean", "variance", "entropy", "sharpness"]]]
            for n, m in zip(NAMES, subset)
        ],
    )
    matrix(
        "tuning",
        "Biến đổi|µ M2|ROI (%)|G M6|Pixel biên",
        [[k, r["mu"], r["roi"], r["G"], r["canny"]] for k, r in tune.items()],
    )
    matrix(
        "stage",
        "Bước|µ|σ²|E (bit)|G",
        [
            [s["stage"], s["mean"], s["variance"], s["entropy"], s["sharpness"]]
            for s in metrics[0]["stages"]
        ],
    )
    matrix(
        "roi",
        "Ảnh|Gamma|ROI (%)|Khớp mẫu",
        [
            [k, m["parameters"]["gamma"], m["roi_pct"], m["location"]["status"]]
            for k, m in zip(NAMES, subset)
        ],
    )
    matrix(
        "local",
        "Phương pháp|µ|σ²|E (bit)|G",
        [[k, *m.values()] for k, m in metrics[0]["M3"].items() if isinstance(m, dict)],
    )
    y = np.asarray(Image.open(base / "03_matched.png"))
    shadow = y.copy()
    shadow[:, :128] //= 2
    noisy = shadow.copy()
    noisy[:, :128] = np.clip(
        noisy[:, :128] + np.random.default_rng(45607).normal(0, 4, (256, 128)), 0, 255
    ).round()
    rows = []
    for key, clip in [("Bóng", 0), ("AHE", None), ("CLAHE", 2.0)]:

        def apply(a, clip=clip):
            return (a if clip == 0 else tiled(a, 8, clip, optimized=bool(clip)))[:, :128]

        v = apply(shadow)
        rows.append(
            [
                key,
                float(v.std()),
                measure(v)["sharpness"],
                float(abs(v.astype(float) - apply(noisy)).mean()),
            ]
        )
    matrix("shadow", "Nửa trái|Độ lệch chuẩn|G|MAE nhiễu", rows)
    matrix(
        "psnr",
        "Bộ lọc|Muối tiêu|Gaussian",
        [
            [
                k,
                *[
                    np.mean([m["M4"]["psnr_db"][n][k] for m in metrics])
                    for n in ["salt_pepper", "gaussian"]
                ],
            ]
            for k in ["mean", "binomial", "gaussian", "median"]
        ],
    )
    matrix(
        "sep",
        "Ảnh|2D (ms)|Tách (ms)|Tỷ số",
        [[k, *m["M4"]["timing"].values()] for k, m in zip(NAMES, subset)],
    )
    matrix(
        "ring",
        "Họ|Min|Max|RMS thấp|RMS cao",
        [
            [k, v["min_step"], v["max_step"], v["low"]["rms"], v["high"]["rms"]]
            for k, v in metrics[0]["M5"].items()
        ],
    )
    matrix(
        "edges",
        "Toán tử|Số cụm|Tỷ lệ dài|Cụm nhiễu|IoU",
        [[k, *np.mean([list(r[k].values()) for r in edges], axis=0)] for k in kinds],
    )
    matrix(
        "sharp",
        "Ảnh|G trước|G thử|G thực|Áp dụng",
        [
            [k, *m["M6"]["G"].values(), "Có" if m["M6"]["laplacian_applied"] else "Không"]
            for k, m in zip(NAMES, subset)
        ],
    )
    matrix(
        "size",
        "Ảnh|Huffman|LZW|PNG|Cr|Dr",
        [
            [k, *v["archive_bytes"].values(), v["png_bytes"], v["Cr"], v["Dr"]]
            for k, m in zip(NAMES, subset)
            for v in [m["M7"]]
        ],
    )
    matrix("runtime", "Khối|P50 (ms)|P95 (ms)", [[k, *v] for k, v in timing.items()])
    matrix(
        "cases",
        "Biến thể|ROI (%)|M4|M6",
        [[r["label"], r["roi"], r["template"], r["decision"]] for r in read(ST / "runs.json")[30:]],
    )
    matrix(
        "lossless",
        "Nguồn|Ảnh đạt|Mảng đúng|Kiểu",
        [
            [label, len(group), sum(3 * int(r["exact"]) for r in group), "uint8"]
            for label, group in [("Thật", runs), ("Biến đổi", read(ST / "runs.json")[30:])]
        ],
    )
    matrix(
        "white",
        "Bước|Đầu vào|Kỳ vọng và thực đo",
        [
            ["M1", "[0,255] lặp hai hàng", "µ=0,5 và G=0,5"],
            ["M2", "Gamma 2 tại 51", "10"],
            ["M3", "[0,255] tới [10,20]", "10 và 20"],
            ["M4", "1…9 và 0…8, 3×3", "240, lật hạt cho 120"],
            ["M5", "DFT 2×2 của 1…4", "10, −2, −4, 0"],
            ["M6", "3 điểm 255 trên vành", "Kirsch 3825"],
            ["M7", "256 số 0 liên tiếp", "RLE (255,0) (1,0)"],
            ["M7", "ABBA đồng tần suất", "0110 và 4 bit đệm"],
            ["M7", "LZW ABABABA", "65, 66, 256, 258"],
        ],
    )
    import pandas as pd

    means = pd.read_csv(ROOT / "means.csv")
    avg = means[means.region == "all"]
    matrix(
        "abl",
        "Mã|G|H (bit)|Biên (%)|PSNR|SSIM|ms",
        [[r.variant, r.G, r.H, 100 * r.edge_ret, r.PSNR, r.SSIM, r.ms] for r in avg.itertuples()],
    )
    matrix(
        "grad",
        "Ảnh|M1|M3|M4|M5|M6",
        [
            [label, *[m["stages"][j]["sharpness"] for j in [0, 2, 3, 4, 5]]]
            for label, m in zip(NAMES, subset)
        ],
    )
    panel(
        "crops",
        list("ABCDEF"),
        [np.array(Image.open(ROOT / (s + ".png")))[70:166, 75:171] for s in "ABCDEF"],
    )
    fig, ax = plt.subplots(figsize=(9, 3))
    for group, label in zip(
        ["all", "leaf", "lesion", "outside"], ["Khung", "Lá", "Nghi tổn thương", "Nền"]
    ):
        df = means[means.region == group]
        ax.plot(df.variant, df.G_ret * 100, marker="o", label=label)
    ax.set(ylabel="G so với M3 (%)", xlabel="Cấu hình")
    ax.legend()
    plot("retention", fig)
    panel(
        "boxes",
        ["Hiệu chuẩn", "Early đánh giá", "Late đánh giá"],
        [
            ROOT / "calibration/04_location.png",
            base / "04_location.png",
            paths[10] / "04_location.png",
        ],
    )
    hp = []
    ring = []
    for family in ["ideal", "gaussian", "butterworth"]:
        response = six_steps(np.load(base / "04_spatial_clean.npy"), family, 0.18, high=True)[5]
        np.save(folder / (family + "_hp.npy"), response)
        hp.append(np.clip(128 + 8 * response, 0, 255))
        ripple = six_steps(step, family, 0.18, padding="none")[5] - step
        ring.append(np.clip(128 + 4 * ripple[8:56, 104:152], 0, 255))
    panel(
        "boost",
        ["Lý tưởng", "Gaussian", "Butterworth", "Gợn lý tưởng", "Gợn Gaussian", "Gợn Butterworth"],
        hp + ring,
    )
    data = read(ROOT / "compression/benchmark.json")["rows"]
    matrix(
        "payload",
        "Ca|Mã|Dữ liệu|Bảng|RLE|Tổng|Cr",
        [
            [
                key,
                r["codec"],
                r["gray_payload"],
                r["gray_metadata"],
                r["rle_total"],
                r["total"],
                r["Cr"],
            ]
            for key, uid in zip(
                ["1 px", "Lẻ", *NAMES], ["single", "odd", *[s["image_id"] for s in sample[::10]]]
            )
            for r in data
            if r["case"] == uid
        ],
    )
    (folder / "tables.json").write_text(
        json.dumps(tables, ensure_ascii=False, indent=2), encoding="utf8"
    )
    return charts, tables
