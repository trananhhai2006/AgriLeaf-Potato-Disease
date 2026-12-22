"""Đọc độc lập tệp M5 bằng Pillow và NumPy. Kiểm tra lại liên kết, cờ, mã băm."""

from pathlib import Path
import json, sys
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.m05.data import OUT, LAB, CONFIG, read, write, save, rows, sha, m, CONFLICT, load
from modules.m05_frequency import process_frequency
from modules.m05_core.config import digest, locked


def verify():
    h = pd.read_csv(OUT / "m06_handoff.csv").set_index("image_id")
    source = rows()
    assert len(h) == h.index.nunique() == 2152 and set(h.index) == set(source.image_id)
    assert set(h[h.inherited_review].index) == set(source[source.review_required].image_id)
    assert CONFLICT <= set(h[h.review_required].index)
    assert read(OUT / "parameters.json") == read(CONFIG) == read(LAB / "locked.json")
    assert h.prior_periodic.isna().all() and h.new_flags.isna().all()
    digest5 = digest(locked())
    manifests = []
    sample = set(h.groupby("status").head(2).index) | CONFLICT
    for i, r in enumerate(source.itertuples(), 1):
        u = h.loc[r.image_id]
        folder = OUT / r.folder
        assert (
            u.folder == r.folder
            and u.m4_report == r.m1_report
            and u.leaf_mask == r.leaf_mask
            and u.lesion_mask == r.lesion_mask
        )
        files = ["05_freq_clean.npy", "05_rgb.png", "spectrum.png", "05_metrics.json"]
        assert [u.gray_output, u.rgb_output, u.spectrum_path, u.m1_report] == [
            r.folder + "/" + k for k in files
        ]
        v = read(folder / files[-1])
        json.dumps(v, allow_nan=False)
        assert (
            v["image_id"] == r.image_id and v["source"] == r.image and v["config_sha256"] == digest5
        )
        assert (
            v["m4_hash"] == r.rgb_sha
            and v["leaf_hash"] == r.leaf
            and v["lesion_hash"] == r.candidate
        )
        assert (
            v["inherited_review"] == r.review_required and v["review_required"] == u.review_required
        )
        assert v["selected_filter"] == u.selected_filter and v["status"] == u.status
        assert v["imaginary_error"] < 1e-7
        if r.review_required:
            assert u.review_required and u.selected_filter == "identity"
        a, b = v["quality_before"], v["quality_after"]
        assert all(a[k] == b[k] for k in ["mode", "version", "config_version", "mask_status"])
        assert not [k for k, val in b["policy_flags"].items() if val and not a["policy_flags"][k]]
        with Image.open(folder / files[1]) as img:
            assert img.mode == "RGB"
            x = np.array(img)
        with Image.open(folder / files[2]) as pic:
            assert pic.mode == "L"
            vis = np.array(pic)
        y = np.load(folder / files[0], allow_pickle=False)
        assert x.dtype == y.dtype == vis.dtype == np.uint8 and y.shape == vis.shape == (256, 256)
        assert np.array_equal(y, m.rgb_to_gray(x))
        if u.selected_filter == "identity":
            assert sha(x.tobytes()) == r.rgb_sha and sha(y.tobytes()) == r.gray_sha
        gray = y
        if r.image_id in sample or u.selected_filter != "identity":
            rgb, gray, leaf, lesion, q = load(r, True)
            out = process_frequency(rgb, leaf, lesion, q)
            assert np.array_equal(out["rgb"], x) and np.array_equal(out["spectrum"], vis)
        spec = np.log1p(abs(np.fft.fftshift(np.fft.fft2(gray))))
        assert np.max(np.abs(vis.astype(float) - 255 * spec / max(1e-12, spec.max()))) <= 0.5001
        manifests.append(
            dict(image_id=r.image_id, **{k: sha((folder / k).read_bytes()) for k in files})
        )
        if i % 400 == 0:
            print(i, flush=True)
    manifest = LAB / "outputs.csv"
    if manifest.exists():
        pd.testing.assert_frame_equal(pd.read_csv(manifest), pd.DataFrame(manifests))
    else:
        write(manifest, manifests)
    report = dict(
        images=len(h),
        files=len(h) * 4,
        missing=0,
        config_sha256=digest5,
        output_manifest=sha((LAB / "outputs.csv").read_bytes()),
        inherited=int(h.inherited_review.sum()),
        review=int(h.review_required.sum()),
        new_flags=0,
        real_world="PENDING HUMAN REVIEW",
        m4_inputs=read(LAB / "inputs.json"),
    )
    save(LAB / "checked.json", report)
    print(report)


if __name__ == "__main__":
    verify()
