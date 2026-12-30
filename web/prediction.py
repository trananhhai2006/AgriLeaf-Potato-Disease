"""Anonymous, opt-in requests to the public AgriLeaf Gradio Space."""

import json
import math
import re
import ssl
import time
from pathlib import Path

import httpx

API = "https://hai31-agrileaf-potato-disease.hf.space/gradio_api"
LABELS = {"Healthy": "Lá khỏe", "Early Blight": "Đốm vòng", "Late Blight": "Mốc sương"}


def predict(png):
    # The hostname is fixed. Do not follow redirects or forward browser credentials.
    ca = Path("/etc/cloudflare/certs/cloudflare-containers-ca.crt")
    tls = ssl.create_default_context()
    if ca.is_file():
        tls.load_verify_locations(cafile=str(ca))
    deadline = time.monotonic() + 80
    with httpx.Client(base_url=API, verify=tls, timeout=15, trust_env=False) as client:
        upload = client.post("/upload", files={"files": ("leaf.png", png, "image/png")})
        paths = upload.raise_for_status().json()
        if not isinstance(paths, list) or len(paths) != 1 or not isinstance(paths[0], str):
            raise ValueError("Invalid file handle")
        image = {"path": paths[0], "meta": {"_type": "gradio.FileData"}}
        job = client.post("/call/v2/predict", json={"image": image}).raise_for_status().json()
        event_id = job.get("event_id") if isinstance(job, dict) else None
        if not isinstance(event_id, str) or not re.fullmatch(r"[\w-]{1,100}", event_id):
            raise ValueError("Invalid job")
        with client.stream("GET", "/call/predict/" + event_id, timeout=45) as response:
            response.raise_for_status()
            event = ""
            for line in response.iter_lines():
                if time.monotonic() > deadline:
                    raise TimeoutError
                if line.startswith("event:"):
                    event = line[6:].strip()
                    if event == "error":
                        raise ValueError("Space failed")
                elif event == "complete" and line.startswith("data:"):
                    return normalize(json.loads(line[5:]))
    raise ValueError("Incomplete prediction")


def normalize(outputs):
    if not isinstance(outputs, list) or len(outputs) != 3 or not isinstance(outputs[2], dict):
        raise ValueError("Invalid result")
    raw = outputs[2]
    local = raw.get("local")
    if not isinstance(local, dict) or not isinstance(local.get("probabilities"), dict):
        raise ValueError("Missing classifier result")
    scores = local["probabilities"]
    if set(scores) != set(LABELS) or any(
        type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 100
        for v in scores.values()
    ) or abs(sum(scores.values()) - 100) > 0.1:
        raise ValueError("Invalid scores")
    ranked = sorted(scores, key=scores.get, reverse=True)
    final = raw.get("final")
    final = final if isinstance(final, dict) else {}
    advice = final.get("advice") if raw.get("gpt_status") == "ok" else None
    advice = advice if isinstance(advice, dict) else {}
    consistency = final.get("visual_consistency")
    mismatch = consistency == "inconsistent"
    review = bool(final.get("requires_review") or local.get("low_confidence")
                  or scores[ranked[0]] < 70 or mismatch or consistency == "uncertain")

    def lines(key):
        items = advice.get(key)
        if not isinstance(items, list):
            items = [items]
        return [s.strip()[:1400] for s in items[:8] if isinstance(s, str) and s.strip()]

    return {
        "scores": [{"name": LABELS[k], "score": scores[k]} for k in ranked],
        "review": review, "mismatch": mismatch,
        "summary": " ".join(lines("summary")),
        "observations": lines("observed_symptoms") if not mismatch else [],
        "recommendations": lines("prevention") if not review else [],
        "warning": " ".join(lines("warning")) if not mismatch else "",
    }
