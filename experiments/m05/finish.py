"""Đối chiếu mã băm và gộp bằng chứng từ các lượt chạy độc lập."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from .data import OUT, LAB, CONFIG, read, save, write, sha, CONFLICT
from .extras import audit_ideal


def finish(backup: Path):
    original = read(backup / "backup.json")
    current = read(backup / "verified.json")
    assert current["digest"] == original["digest"] == sha((backup / "manifest.json").read_bytes())
    assert current["n"] == original["n"] == len(read(backup / "manifest.json"))
    assert read(CONFIG) == read(OUT / "parameters.json") == read(LAB / "locked.json")
    assert read(CONFIG)["parameters"]["source_hash"] == sha((LAB / "sources.csv").read_bytes())
    v = read(LAB / "checked.json")
    assert v["config_sha256"] == read(CONFIG)["sha256"]
    assert v["output_manifest"] == sha((LAB / "outputs.csv").read_bytes())
    h = pd.read_csv(OUT / "m06_handoff.csv")
    t = pd.read_csv(OUT / "quality_comparison.csv")
    assert h.image_id.equals(t.image_id) and h.image_id.nunique() == len(h) == v["images"] == 2152
    assert set(h[h.review_required].image_id) >= CONFLICT
    assert h[h.inherited_review].selected_filter.eq("identity").all()
    subset = t[h.selected_filter == "identity"]
    assert np.array_equal(
        subset.filter(regex="^before_").values, subset.filter(regex="^after_").values
    )
    h["peaks"] = h.peak_count.gt(0)
    h["filtered"] = h.selected_filter.ne("identity")
    for key, name in [("label", "by_class"), ("inherited_review", "by_review")]:
        tab = h.groupby(key).agg(
            images=("image_id", "size"),
            filtered=("filtered", "sum"),
            peaks=("peaks", "sum"),
            periodic=("periodic", "sum"),
            uncertain=("spectral_uncertainty", "sum"),
            review=("review_required", "sum"),
            flags_before=("m1_before", "sum"),
            flags_after=("m1_after", "sum"),
            mean_delta_e=("delta_e", "mean"),
            edge=("edge", "mean"),
            texture=("texture", "mean"),
        )
        write(OUT / (name + ".csv"), tab.reset_index())
    audit_ideal()
    o = pd.read_csv(OUT / "oracle_analysis.csv")
    assert (
        len(o) == 1000
        and o.image_id.nunique() == 40
        and not o.duplicated(["image_id", "case"]).any()
    )
    scores = pd.read_csv(OUT / "synthetic_evaluation.csv")
    methods = set(
        "identity m4 ideal_lp gaussian_lp butterworth_lp adaptive_cutoff raw_peak ideal_notch gaussian_notch butterworth_notch band_reject adaptive_notch protected color blend ring_guard first_gate policy".split()
    )
    assert set(scores.method) == methods
    key = ["image_id", "case"]
    assert not scores.duplicated(key + ["method"]).any()
    assert set(scores.set_index(key).index) == set(o.set_index(key).index)
    assert scores.groupby(key).size().eq(len(methods)).all()
    assert set(scores.config_hash) == {v["config_sha256"]}
    v.update(methods=len(methods), comparisons=len(scores))
    assert len(pd.read_csv(OUT / "ringing_comparison.csv")) == 378
    v.update(
        protected=current,
        synthetic=read(LAB / "synthetic.json"),
        notebook=read(LAB / "notebook_checks.json"),
        batch=read(OUT / "run.json"),
        handoff_sha=sha((OUT / "m06_handoff.csv").read_bytes()),
    )
    save(OUT / "verification.json", v)
    print(v["images"], v["files"], v["protected"], v["handoff_sha"])


if __name__ == "__main__":
    finish(Path(sys.argv[1]))
