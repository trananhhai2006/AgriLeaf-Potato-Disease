"""Local AgriLeaf lab. Run python web_demo.py and open http://127.0.0.1:8501/."""

import base64
import io
import json
import os
import tempfile
import threading
from pathlib import Path

import numpy as np
import httpx
from flask import Flask, abort, jsonify, render_template, request, send_file
from PIL import Image

import main_pipeline
from modules.controls import SLIDERS
from modules.m01_core.basic_metrics import histogram
from modules.m06_edges import DETECTORS
from web import prediction

DATA = main_pipeline.ROOT / "data"
MAX_BYTES = 8 * 1024**2
MAX_SIDE = 1024
SAMPLES = {
    "healthy": ("Lá khỏe", "healthy"),
    "early": ("Đốm vòng", "Early_blight"),
    "late": ("Mốc sương", "Late_blight"),
}
VIEWS = [
    "01_gray", "02_photo", "02_overlay", "02_roi_mask", "02_candidate", "02_leaf",
    "03_equalized", "03_matched", "03_local", "03_norm_local",
    "04_location", "04_spatial_clean", "04_noise_gaussian", "04_gaussian_gaussian",
    "05_freq_clean", "spectrum", "05_transfer", "05_filtered_spectrum", "05_ringing",
    "06_sharpened", "06_laplacian_trial", *("06_edge_" + name for name in DETECTORS),
]
DOWNLOADS = ("metrics.json", "metrics.csv", "03_cdf.csv", "07_archive.bin")

app = Flask(__name__, static_folder="web/static", template_folder="web")
app.config.update(
    HOSTED=os.environ.get("AGRILEAF_HOSTED") == "1",
    MAX_CONTENT_LENGTH=MAX_BYTES + 64 * 1024,
    MAX_FORM_PARTS=20,
    TRUSTED_HOSTS=["127.0.0.1", "localhost", "[::1]"],
    FRAME_ANCESTORS="'none'",
)
# Limit peak memory from FFT workspaces on large uploads.
processing = threading.Lock()
predicting = threading.Lock()


def sample_paths():
    found = {}
    for key, (_, group) in SAMPLES.items():
        path = DATA / "web_samples" / (key + ".jpg")
        # Keep raw research files and links to other folders out of shared demos.
        if app.config["HOSTED"] and path.resolve() != path:
            continue
        if not app.config["HOSTED"] and not path.is_file():
            folder = DATA / "raw" / "color" / ("Potato___" + group)
            path = next(iter(sorted(folder.glob("*.[jJ][pP][gG]"))), None)
        if path and path.is_file():
            found[key] = path
    return found


@app.after_request
def response_headers(response):
    response.headers["Cache-Control"] = "no-store"
    if app.config["HOSTED"]:
        response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
        response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        f"object-src 'none'; frame-ancestors {app.config['FRAME_ANCESTORS']}; base-uri 'none'"
    )
    return response


@app.get("/health")
def health():
    return "", 204


@app.get("/")
def index():
    return render_template(
        "index.html", samples={k: SAMPLES[k][0] for k in sample_paths()}, sliders=SLIDERS
    )


@app.get("/sample/<key>")
def sample(key):
    path = sample_paths().get(key)
    if not path:
        abort(404)
    return send_file(path, mimetype="image/jpeg", download_name=key + ".jpg")


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Ảnh vượt quá giới hạn 8 MB."), 413


class InvalidInput(ValueError):
    pass


def arguments(source, output):
    args = ["--input", str(source), "--output", str(output)]
    for name, slider in SLIDERS.items():
        if name not in request.form:
            continue
        value = request.form.get(name, type=type(slider.step))
        if value is None or not slider.minimum <= value <= slider.maximum:
            raise InvalidInput(
                f"Tham số {name} phải nằm trong khoảng {slider.minimum} đến {slider.maximum}."
            )
        args.extend(["--" + name, str(value)])
    family = request.form.get("family", "gaussian")
    if family not in {"gaussian", "ideal", "butterworth"}:
        raise InvalidInput("Bộ lọc tần số không hợp lệ.")
    try:
        return main_pipeline.parse(args + ["--family", family])
    except SystemExit as exc:
        raise InvalidInput("Kiểm tra thứ tự các ngưỡng và chọn kích thước lọc lẻ.") from exc


def read_input():
    upload = request.files.get("image")
    if upload is None:
        path = sample_paths().get(request.form.get("sample"))
        if path is None:
            raise InvalidInput("Hãy chọn một ảnh JPG hoặc PNG.")
        raw = path.read_bytes()
    else:
        raw = upload.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        abort(413)
    try:
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG"]) as image:
            original = image.size
            if min(original) < 8 or getattr(image, "is_animated", False):
                raise InvalidInput("Cần ảnh tĩnh, mỗi chiều ít nhất 8 pixel.")
            if image.width * image.height > 24_000_000:
                raise InvalidInput("Ảnh vượt quá 24 megapixel. Hãy chọn ảnh nhỏ hơn.")
            rgb = image.convert("RGB")
            if max(original) > MAX_SIDE:
                rgb.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
                if min(rgb.size) < 8:
                    raise InvalidInput("Tỷ lệ ảnh quá dài. Hãy cắt ảnh quanh vùng lá.")
            # Match the CLI's unrotated RGB pixels in the browser, including EXIF photos.
            png = io.BytesIO()
            rgb.info.clear()
            rgb.save(png, format="PNG")
            preview = png.getvalue()
            if original != rgb.size:
                raw = preview
            return raw, preview, original, rgb.size
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InvalidInput("Không đọc được ảnh. Vui lòng chọn tệp JPG hoặc PNG hợp lệ.") from exc


def encode(data):
    return base64.b64encode(data).decode("ascii")


def process():
    raw, preview, original, size = read_input()
    with tempfile.TemporaryDirectory(prefix="agrileaf-web-") as folder:
        source = Path(folder) / "source"
        out = Path(folder) / "result"
        source.write_bytes(raw)
        timings = {}
        main_pipeline.run(arguments(source, out), timings)
        # Return the original bytes from the CLI, including its verified ALF2 archive.
        files = {name: encode((out / name).read_bytes()) for name in DOWNLOADS}
        images = {k: encode((out / (k + ".png")).read_bytes()) for k in VIEWS}
        images["original"] = encode(preview)
        histograms = {
            name: histogram(np.load(out / (name + ".npy"), allow_pickle=False)).tolist()
            for name in ("01_gray", "02_photo", "03_norm_local")
        }
        return jsonify(
            size=size, original=original, timings=timings, images=images, files=files,
            qa=json.loads((out / "qa_baseline.json").read_text(encoding="utf8")),
            histograms=histograms,
        )


@app.post("/api/predict")
def classify():
    if (request.headers.get("X-AgriLeaf-AI") != "consent"
            or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"):
        return jsonify(error="Hãy xác nhận gửi ảnh bằng nút Phân tích AI."), 403
    if not predicting.acquire(blocking=False):
        return jsonify(error="AI đang xử lý ảnh khác. Vui lòng thử lại sau ít giây."), 429
    try:
        _, preview, _, _ = read_input()
        return jsonify(prediction.predict(preview))
    except InvalidInput as exc:
        return jsonify(error=str(exc)), 400
    except (TimeoutError, httpx.TimeoutException):
        return jsonify(error="AI phản hồi quá lâu. Hãy thử lại sau."), 504
    except (httpx.HTTPError, ValueError, OSError):
        return jsonify(error="Chưa nhận được kết quả từ Hugging Face. Bạn vẫn có thể dùng M1–M7."), 502
    finally:
        predicting.release()


@app.post("/api/process")
def analyze():
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        abort(403)
    if not processing.acquire(blocking=False):
        return jsonify(error="Đang xử lý một ảnh khác. Hãy thử lại sau ít giây."), 429
    try:
        return process()
    except InvalidInput as exc:
        return jsonify(error=str(exc)), 400
    except (ValueError, OSError, RuntimeError):
        app.logger.exception("Pipeline failure")
        return jsonify(error="Không xử lý được ảnh. Hãy kiểm tra ảnh và cấu hình tham chiếu."), 422
    finally:
        processing.release()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8501, debug=False)
