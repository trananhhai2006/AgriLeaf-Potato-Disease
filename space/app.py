"""Run the existing AgriLeaf UI and endpoints on a Gradio Space."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = "1"

import spaces
import numpy as np
import torch
from a2wsgi import WSGIMiddleware
from gradio import Server
from starlette.routing import Route


@spaces.GPU(duration=10)
def filter_bank(plane, masks):
    """Apply the M5 filter bank as one batched inverse FFT."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    source = torch.as_tensor(plane, dtype=torch.float64, device=device)
    spectrum = torch.fft.fftshift(torch.fft.fft2(source))
    filtered = spectrum * torch.as_tensor(masks, device=device)
    images = torch.fft.ifft2(torch.fft.ifftshift(filtered, dim=(-2, -1))).real
    return images.cpu().numpy()


def m5_sweep(sample: str = "healthy") -> dict:
    """Compare the RMS change of 12 low-pass filters on a public leaf sample."""
    from modules.m01_core.basic_metrics import read_rgb, rgb_to_gray
    from modules.m05_core.filters import transfer
    from modules.m05_core.fourier import pad
    from web_demo import sample_paths

    path = sample_paths().get(sample)
    if path is None:
        raise ValueError("Choose an available sample: healthy, early or late.")
    gray = rgb_to_gray(read_rgb(path))
    plane, crop = pad(gray)
    families = ("ideal", "gaussian", "butterworth")
    cutoffs = (0.08, 0.18, 0.28, 0.38)
    masks = np.stack([transfer(plane.shape, family, d) for family in families for d in cutoffs])
    filtered = filter_bank(plane, masks)[:, crop[0], crop[1]]
    rms = np.sqrt(np.mean((filtered - gray) ** 2, axis=(1, 2)))
    return {"sample": sample, "cutoffs": list(cutoffs),
            "rms": dict(zip(families, rms.reshape(len(families), -1).tolist()))}


def serve():
    from web_demo import app

    host = os.getenv("HF_SPACE_HOST") or os.getenv("SPACE_HOST", "")
    app.config.update(HOSTED=True, FRAME_ANCESTORS="https://huggingface.co")
    app.config["TRUSTED_HOSTS"].extend(h.strip() for h in host.split(",") if h.strip())
    server = Server(title="AgriLeaf", docs_url=None, redoc_url=None, openapi_url=None)
    server.api(m5_sweep, concurrency_limit=1)
    web = WSGIMiddleware(app, workers=4)
    # Leave Gradio's startup and internal endpoints on its own router.
    for route in ("/", "/health", "/static/{path:path}", "/sample/{key}", "/api/{name}"):
        server.router.routes.append(Route(route, web))
    server.launch(server_port=7860, ssr_mode=False, enable_monitoring=False)


if __name__ == "__main__":
    # Only the source bundle built alongside this entry point is extracted.
    with TemporaryDirectory(prefix="agrileaf-space-") as root:
        with ZipFile(Path(__file__).with_name("agrileaf.zip")) as bundle:
            bundle.extractall(root)
        sys.path.insert(0, root)
        serve()
