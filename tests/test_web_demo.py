"""Local demo smoke and parity tests. No private images or downloads required."""

import base64
import io
import json
import tempfile
from zipfile import ZipFile

import numpy as np
import pytest
from PIL import Image

import main_pipeline

pytest.importorskip("flask")
import web_demo as web


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path / "data")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    with web.app.test_client() as client:
        yield client
    assert not list(tmp_path.glob("agrileaf-web-*"))


def photo(size=(36, 47), fmt="PNG"):
    buf = io.BytesIO()
    pixels = np.random.default_rng(712).integers(0, 256, (*size, 3), dtype=np.uint8)
    Image.fromarray(pixels).save(buf, fmt)
    return buf.getvalue()


def test_upload_matches_cli(client, tmp_path):
    raw = photo()
    params = {
        "gamma": "0.7", "low": "45", "high": "123", "kernel": "3", "sigma": "0.9",
        "family": "butterworth", "order": "3", "d0": "0.28", "amount": "0.25",
        "canny-low": "22", "canny-high": "110",
    }
    response = client.post("/api/process", data={
        "image": (io.BytesIO(raw), "../ảnh lá.png"), **params,
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["size"] == [47, 36]
    assert not list(tmp_path.glob("agrileaf-web-*"))
    src, out = tmp_path / "input.png", tmp_path / "cli"
    src.write_bytes(raw)
    args = ["--input", str(src), "--output", str(out)]
    for key, value in params.items():
        args.extend(["--" + key, value])
    main_pipeline.run(main_pipeline.parse(args))
    expected = json.loads((out / "metrics.json").read_text("utf8"))
    actual = json.loads(base64.b64decode(data["files"]["metrics.json"]))
    # Wall time naturally differs between executions.
    for report in (expected, actual):
        del report["M4"]["timing"]
    assert actual == expected
    assert actual["M7"]["verified_planes"] == 3
    for filename in ("metrics.csv", "03_cdf.csv", "07_archive.bin"):
        assert base64.b64decode(data["files"][filename]) == (out / filename).read_bytes()
    for name in web.VIEWS:
        assert base64.b64decode(data["images"][name]) == (out / (name + ".png")).read_bytes()
    for counts in data["histograms"].values():
        assert len(counts) == 256 and sum(counts) == 47 * 36


def test_hosted_interface_and_readiness(client, monkeypatch):
    monkeypatch.setitem(web.app.config, "HOSTED", True)
    assert client.get("/health").status_code == 204
    page = client.get("/").get_data(as_text=True)
    assert "Ảnh được gửi đến máy chủ" in page
    assert "Xử lý cục bộ" not in page
    assert "data-sample=" not in page
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/", headers={"Host": "invalid.example"}).status_code == 400


def test_hosted_samples_require_explicit_files(client, monkeypatch):
    folder = web.DATA / "raw" / "color" / "Potato___healthy"
    folder.mkdir(parents=True)
    (folder / "private.jpg").write_bytes(photo(fmt="JPEG"))
    monkeypatch.setitem(web.app.config, "HOSTED", False)
    assert b'data-sample="healthy"' in client.get("/").data
    monkeypatch.setitem(web.app.config, "HOSTED", True)
    response = client.get("/")
    assert b"data-sample=" not in response.data
    assert "noindex" in response.headers["X-Robots-Tag"]
    assert client.get("/sample/healthy").status_code == 404
    assert client.post("/api/process", data={"sample": "healthy"}).status_code == 400
    public = web.DATA / "web_samples"
    public.mkdir()
    raw = photo((8, 8), "JPEG")
    (public / "healthy.jpg").write_bytes(raw)
    with client.get("/sample/healthy") as response:
        assert response.data == raw


def test_local_samples_optional(client):
    response = client.get("/")
    assert response.status_code == 200 and b"data-sample=" not in response.data
    assert client.get("/sample/healthy").status_code == 404
    folder = web.DATA / "web_samples"
    folder.mkdir(parents=True)
    raw = photo((8, 8), "JPEG")
    (folder / "healthy.jpg").write_bytes(raw)
    assert b'data-sample="healthy"' in client.get("/").data
    with client.get("/sample/healthy") as response:
        assert response.data == raw
    assert client.post("/api/process", data={"sample": "healthy"}).status_code == 200


def test_resize_is_explicit_and_keeps_aspect_ratio(client):
    image = io.BytesIO(photo((24, 1536)))
    res = client.post("/api/process", data={"image": (image, "long.png")})
    data = res.get_json()
    assert data["original"] == [1536, 24] and data["size"] == [1024, 16]


@pytest.mark.parametrize("params", [
    {"gamma": "nan"}, {"kernel": "4"}, {"low": "23", "high": "23"},
    {"family": "unknown"}, {"canny-low": "200", "canny-high": "100"},
])
def test_reject_invalid_controls(client, params):
    data = {"image": (io.BytesIO(photo()), "leaf.png"), **params}
    response = client.post("/api/process", data=data)
    assert response.status_code == 400 and response.get_json()["error"]


def test_reject_bad_uploads(client):
    assert client.post("/api/process", data={"sample": "missing"}).status_code == 400
    for raw, code in [(b"bad", 400), (photo((7, 10)), 400), (bytes(web.MAX_BYTES + 1), 413)]:
        response = client.post("/api/process", data={"image": (io.BytesIO(raw), "leaf.jpg")})
        assert response.status_code == code and response.get_json()["error"]


def test_cleanup_on_failure(client, monkeypatch):
    def fail(args, timings):
        assert args.input.is_file()
        raise ValueError("bad configuration")

    monkeypatch.setattr(main_pipeline, "run", fail)
    res = client.post("/api/process", data={"image": (io.BytesIO(photo()), "leaf.png")})
    assert res.status_code == 422
    assert not web.processing.locked()


CONSENT = {"X-AgriLeaf-AI": "consent", "Sec-Fetch-Site": "same-origin"}


def test_external_prediction_requires_a_separate_action(client, monkeypatch):
    calls = []
    monkeypatch.setattr(web.prediction, "predict", lambda data: calls.append(data) or {"ok": True})
    raw = photo()
    payload = lambda: {"image": (io.BytesIO(raw), "private.jpg")}
    assert client.post("/api/process", data=payload()).status_code == 200
    assert client.post("/api/predict", data=payload()).status_code == 403
    cross = {**CONSENT, "Sec-Fetch-Site": "cross-site"}
    assert client.post("/api/predict", data=payload(), headers=cross).status_code == 403
    assert client.post("/api/predict", headers=CONSENT).status_code == 400
    assert not calls

    image = Image.open(io.BytesIO(raw))
    metadata = Image.Exif()
    metadata[270] = "private description"
    uploaded = io.BytesIO()
    image.save(uploaded, "JPEG", exif=metadata)
    uploaded.seek(0)
    response = client.post("/api/predict", headers=CONSENT,
                           data={"image": (uploaded, "private.jpg")})
    assert response.get_json() == {"ok": True}
    assert len(calls) == 1 and b"private" not in calls[0]
    with Image.open(io.BytesIO(calls[0])) as sent:
        assert sent.format == "PNG" and not sent.getexif()


def test_gradio_upload_and_result(monkeypatch):
    import httpx

    scores = {"Healthy": 91, "Early Blight": 6, "Late Blight": 3}
    raw = {"local": {"probabilities": scores}, "gpt_status": "ok",
           "final": {"advice": {"summary": "Mẫu", "observed_symptoms": ["Lá xanh"]}}}
    data = json.dumps([{}, "unused markdown", raw])
    calls = []

    def handle(req):
        assert req.url.host == "hai31-agrileaf-potato-disease.hf.space"
        calls.append((req.method, req.url.path))
        if len(calls) == 1:
            assert b'filename="leaf.png"' in req.content
            return httpx.Response(200, json=["/tmp/upload/leaf.png"])
        if len(calls) == 2:
            assert json.loads(req.content)["image"]["path"] == "/tmp/upload/leaf.png"
            return httpx.Response(200, json={"event_id": "abc"})
        return httpx.Response(200, text=f"event: heartbeat\ndata: null\n\nevent: complete\ndata: {data}\n\n")

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handle), **kw))
    out = web.prediction.predict(photo())
    assert calls == [("POST", "/gradio_api/upload"), ("POST", "/gradio_api/call/v2/predict"),
                     ("GET", "/gradio_api/call/predict/abc")]
    assert out["summary"] == "Mẫu" and out["observations"] == ["Lá xanh"]
    assert out["scores"][0] == {"name": "Lá khỏe", "score": 91}
    assert not out["review"]


def test_review_and_optional_gemini():
    scores = {"Healthy": 57.34, "Early Blight": 29.03, "Late Blight": 13.63}
    raw = {"local": {"probabilities": scores}, "gpt_status": "error"}
    out = web.prediction.normalize([{}, "", raw])
    assert out["review"] and not out["summary"] and len(out["scores"]) == 3
    scores.update({"Healthy": 99, "Early Blight": 0, "Late Blight": 1})
    raw.update(gpt_status="ok", final={"visual_consistency": "inconsistent",
                                       "advice": {"summary": "Không phải lá", "prevention": ["x"]}})
    out = web.prediction.normalize([{}, "", raw])
    assert out["review"] and out["mismatch"] and not out["recommendations"]
    scores["Healthy"] = float("nan")
    with pytest.raises(ValueError):
        web.prediction.normalize([{}, "", raw])


def test_ai_timeout_unlocks_and_never_blocks_pipeline(client, monkeypatch):
    def timeout(_):
        assert not web.processing.locked()
        raise TimeoutError

    monkeypatch.setattr(web.prediction, "predict", timeout)
    data = {"image": (io.BytesIO(photo()), "leaf.png")}
    assert client.post("/api/predict", headers=CONSENT, data=data).status_code == 504
    assert not web.predicting.locked()
    with web.predicting:
        assert client.post("/api/predict", headers=CONSENT).status_code == 429


def test_space_bundle_uses_only_public_files(tmp_path, monkeypatch):
    from space import build

    target = tmp_path / "space"
    monkeypatch.setattr(build, "DEST", target)
    build.build()
    assert {f.name for f in target.iterdir()} == {
        "README.md", "app.py", "requirements.txt", "agrileaf.zip"
    }
    with ZipFile(target / "agrileaf.zip") as bundle:
        files = set(bundle.namelist())
        assert {"web_demo.py", "main_pipeline.py", "web/index.html", "web/static/app.js",
                "modules/m01_core/basic_metrics.py", "configs/m01_quality.json"} <= files
        assert not any(name.startswith(("data/", "outputs/", ".git/")) for name in files)
    deps = (target / "requirements.txt").read_text("utf8")
    assert "opencv-python-headless==" in deps and "a2wsgi==" in deps and "-r " not in deps
