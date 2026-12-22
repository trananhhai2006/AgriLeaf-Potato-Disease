"""Hồi quy M4 2.0. Các kiểm tra ảnh thật chỉ đọc hồ sơ cục bộ."""

from copy import deepcopy
import numpy as np
import pytest
import pandas as pd
from modules.m04_spatial_filter import process_spatial
from modules.m04_core import safety
from modules.m04_core.config import locked, digest, checked
from modules.m04_core.evidence import evidence, detect
from modules.m04_core.noise_analysis import analyze
from modules.m04_core.rotation import rotated, locate, decide
from modules.m04_core.policy import blend, weights
from modules.m04_core.evaluation import colors
from experiments.m04.protocol import W, OLD, ST, OUT, CASES, corrupt, m, load, read, CONFIG


def fixture():
    y = np.arange(128, dtype="uint8")[None, :] + 60
    x = np.broadcast_to(y[..., None], (128, 128, 3)).copy()
    x[..., 1] += 30
    a = np.zeros(x.shape[:2], bool)
    a[8:-8, 8:-8] = True
    return (
        x,
        a,
        np.zeros_like(a),
        dict(
            image_id="unit",
            version="2.0",
            module="M3",
            config_sha256=locked()["m3_hash"],
            mask_trusted=True,
            review_required=False,
        ),
    )


def test_compare_resolution_and_configuration():
    v = dict(
        version="2.1",
        mode="research",
        mask_status="ok",
        config_version="locked",
        policy_flags=dict(noise=False, blur=True, a=None, jpeg=True),
        quality_flags={},
        evidence={"noise": {"risk": 0}},
        uncertainty={},
    )
    u = deepcopy(v)
    u["policy_flags"].update(noise=True, blur=False)
    u["quality_flags"]["raw"] = True
    u["evidence"]["noise"]["risk"] = 4
    d = safety.compare(v, u)
    assert d["resolved"] == ["blur"] and d["new"] == ["noise"] and d["existing"] == ["jpeg"]
    assert (
        d["unmeasured"] == ["a"]
        and d["raw_new"] == ["raw"]
        and d["transitions"]["noise"][1]["risk"] == 4
    )
    for key in ["version", "mask_status", "mode", "config_version"]:
        with pytest.raises(ValueError):
            safety.compare(v, dict(u, **{key: "different"}))


def test_new_flag_veto(monkeypatch):
    x, a, b, _ = fixture()
    x = corrupt(x, "unit", "gaussian", 15, 0)
    info = analyze(m.rgb_to_gray(x))
    ev = evidence(x, info)
    before = m.assess_quality(x, a, "research", mask_trusted=True)
    before["policy_flags"]["blur"] = False
    after = deepcopy(before)
    after["policy_flags"]["blur"] = True
    monkeypatch.setattr(safety, "evaluate", lambda *args: ({}, [], info[0]))

    def verify(z, mask, mode, mask_trusted):
        assert mask is a and mode == "research" and mask_trusted
        return after

    monkeypatch.setattr(m, "assess_quality", verify)
    y, p, _, q, _, trials, *_ = safety.route(x, a, b, info, ev, locked(), before)
    assert len(trials) == 2 and all("new_m1_flags" in t["reasons"] for t in trials)
    assert np.array_equal(y, x) and p["name"] == "identity" and q is before


@pytest.mark.parametrize("s", [2, 5, 15, 25])
def test_flat_sigma_and_blend(s):
    x, a, b, r = fixture()
    y = corrupt(x, "unit", "gaussian", s, 0)
    assert np.array_equal(y, corrupt(x, "unit", "gaussian", s, 0))
    e = evidence(y, analyze(m.rgb_to_gray(y)))[0]
    assert abs(e["flat"] - s) < max(1, s * 0.20)
    assert detect(e, locked()["evidence"]) == "gaussian"
    b[24:42, 20:51] = True
    y[b] = [45, 30, 22]
    z = blend(y, np.zeros_like(a, dtype="uint8"), weights(y, a, b))
    assert np.array_equal(z[b], y[b])
    assert colors(y, y, a, b)["delta_ab"] == 0


def test_reject_colored_points_and_large_clusters():
    x, a, b, _ = fixture()
    x[42, 42] = [255, 220, 242]
    x[55, 55] = 255
    x[64:69, 64:69] = 255
    b[42, 42] = b[55, 55] = True
    b[64:69, 64:69] = True
    hot = safety.intact_support(x, b, np.zeros_like(a))
    assert hot.sum() == 1 and hot[55, 55]
    ev = evidence(
        corrupt(x, "unit", "mixed", 12, 0.02),
        analyze(m.rgb_to_gray(corrupt(x, "unit", "mixed", 12, 0.02))),
    )
    assert detect(ev[0], locked()["evidence"]) == "mixed"


def test_selective_median_preserves_unrelated_pixels():
    x, a, b, _ = fixture()
    y = corrupt(x, "unit", "impulse", 0, 0.01)
    ev = evidence(y, analyze(m.rgb_to_gray(y)))
    z, p, bad = safety.propose(y, a, b, "impulse", ev, locked())
    assert bad.any() and p["name"] == "switch"
    assert np.array_equal(z[~bad], y[~bad]) and np.all(np.any(z[bad] != y[bad], axis=1))


@pytest.mark.parametrize("angle,scale", [(0, 0.5), (90, 1.0), (270, 1.5), (45, 2.0), (180, 0.75)])
def test_rotation_coordinates(angle, scale):
    g = np.random.default_rng(10)
    t = g.integers(20, 230, (24, 24), dtype="uint8")
    target, v = rotated(t, angle, scale)
    if angle == 90:
        assert np.array_equal(target, np.rot90(t))
    if angle == 45:
        assert not v.all()
    y = np.full((128, 128), 120, "uint8")
    h, w = target.shape
    y[32 : 32 + h, 18 : 18 + w][v] = target[v]
    opt = locked()["pose"]
    box = locate(y, t, None, opt)["matches"][0]
    assert (box["x"], box["y"], box["rotation"], box["scale"]) == (18, 32, angle, scale)
    assert box["zncc"] > 0.999
    assert not v.flags.writeable and not target.flags.writeable
    assert not locate(y, t, np.zeros_like(y, bool), opt)["matches"]


def test_match_ambiguity_and_degenerate():
    opt = locked()["pose"]
    t = np.arange(144, dtype="uint8").reshape(12, 12)
    for a, b in [(t, t * 0), (t * 0, t), (t[:4, :4], t)]:
        assert locate(a, b, None, opt)["status"] == "no_match"
    v = dict(similarity_score=0.96, zncc=0.91)
    w = decide([v, dict(v, zncc=0.90)], opt)
    assert not w["matches"] and w["status"] == "uncertain_match"
    for value in (0, -1, np.nan, 5):
        with pytest.raises(ValueError):
            rotated(t, 30, value)


@pytest.mark.parametrize("field", ["review_required", "audit", "m3_review", "inherited_review"])
def test_review_cannot_be_cleared(field):
    x, a, b, r = fixture()
    x = corrupt(x, "unit", "impulse", 0, 0.03)
    copy = x.copy()
    result = process_spatial(x, a, b, dict(r, **{field: True}))
    assert result["review_required"] and result["inherited_review"]
    assert result["candidate_evaluations"] == [] and result["safety_gate_results"]["blocked"]
    assert np.array_equal(x, copy) and np.array_equal(result["rgb"], copy)
    assert result["new_quality_flags"] == [] and not np.shares_memory(result["rgb"], x)


def test_configuration_and_split_lock():
    cfg = deepcopy(locked())
    orig = digest(cfg)
    cfg["evidence"]["floor"] = 0
    with pytest.raises(ValueError):
        checked(dict(sha256=orig, parameters=cfg))
    if not (W / "sources.csv").exists():
        pytest.skip("Cần hồ sơ nguồn")
    d = pd.read_csv(W / "sources.csv")
    assert d.groupby("split").size().to_dict() == dict(calibration=60, validation=30, held=30)
    assert d.rgb_sha256.nunique() == d.m3_hash.nunique() == d.image_id.nunique() == 120
    assert not set(d.rgb_sha256) & set(pd.read_csv(ST / "sources.csv").rgb_sha256)
    assert len(CASES) == len(set(CASES)) == 26
    assert read(W / "locked.json") == read(CONFIG)


@pytest.mark.parametrize("uid,count", [("cb183430d7d4a9dc", 1106), ("bb8afc21170d60d4", 1111)])
def test_real_conflict(uid, count):
    if not (OLD / "m05_handoff.csv").exists():
        pytest.skip("Cần hồ sơ M4 cũ")
    from experiments.m04.data import records

    row = next(r for r in records().itertuples() if r.image_id == uid)
    x, a, b, q = load(row, True)
    prior = m.read_rgb(OLD / row.folder / "04_rgb.png")
    assert np.any(x != prior, axis=2).sum() == count
    before, after = [m.assess_quality(v, a, "research", mask_trusted=True) for v in (x, prior)]
    assert "noise" in safety.compare(before, after)["new"]
    ev = evidence(x, analyze(m.rgb_to_gray(x)))
    assert detect(ev[0], locked()["evidence"]) == "uncertain"
    out = process_spatial(x, a, b, q)
    assert out["prior_conflict"] and out["review_required"] and out["cross_module_conflict"]
    assert np.array_equal(out["rgb"], x) and not out["new_quality_flags"]


def test_handoff_and_backup():
    if not (OUT / "run.json").exists():
        pytest.skip("Cần lô M4")
    h = pd.read_csv(OUT / "m05_handoff.csv")
    assert h.image_id.nunique() == len(h) == 2152
    assert set(pd.read_csv(OLD / "inspection_queue.csv").image_id) <= set(
        h[h.review_required].image_id
    )
    assert h.new_flags.isna().all() and h.prior_conflict.sum() == 2
    assert {
        "gray_output",
        "rgb_output",
        "texture_ratio",
        "review_reasons",
        "delta_ab",
        "cross_module_conflict",
        "m5_decision",
    } <= set(h)


def test_release_veto_without_quarantine(monkeypatch):
    x, a, b, _ = fixture()
    info = analyze(m.rgb_to_gray(x))
    before = m.assess_quality(x, a, "research", mask_trusted=True)
    after = deepcopy(before)
    before["policy_flags"]["noise"] = False
    after["policy_flags"]["noise"] = True
    detected = x.copy()
    detected[40, 40] = 0

    def accepted(*args):
        return (
            detected,
            dict(name="switch", k=3, alpha=1),
            info[0],
            [dict(metrics={}, reasons=[])],
            0.0,
            0.0,
        )

    monkeypatch.setattr("modules.m04_core.policy.choose", accepted)
    monkeypatch.setattr(m, "assess_quality", lambda *args, **kwargs: after)
    y, p, _, q, _, trials, *_ = safety.guarded(x, a, b, info, locked(), before, False)
    assert np.array_equal(x, y) and p["name"] == "identity" and q is before
    assert "new_m1_flags" in trials[0]["reasons"]


def test_protected_manifest(tmp_path, monkeypatch):
    import sys
    from experiments.m04 import manifest

    protected = tmp_path / "source.bin"
    protected.write_bytes(b"original")
    destination = tmp_path / "manifest.json"
    monkeypatch.setattr(manifest, "files", lambda: iter([protected]))
    monkeypatch.setattr(manifest, "W", tmp_path)
    monkeypatch.setattr(sys, "argv", ["manifest", "record", str(destination)])
    manifest.main()
    with pytest.raises(FileExistsError):
        manifest.main()
    monkeypatch.setattr(sys, "argv", ["manifest", "verify", str(destination)])
    manifest.main()
    assert read(tmp_path / "protected.json")["count"] == 1
    protected.write_bytes(b"other")
    with pytest.raises(ValueError):
        manifest.main()
