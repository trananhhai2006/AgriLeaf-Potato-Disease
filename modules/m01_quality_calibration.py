"""Hiệu chuẩn chỉ trên ảnh gốc và biến thể thuộc tập M1 hiệu chuẩn."""

from __future__ import annotations

from hashlib import sha256
import numpy as np
import pandas as pd

from . import m01_quality as old
from .m01_v2_experiment import OUT, LEVELS, SEED, dump, read, synth_ids, table

BLURS = ("gaussian_blur", "motion", "defocus")
FOCUS = ("sharpness", "lap", "ten")
NORMAL = ("g_norm", "lap_norm", "ten_norm")
FIELDS = (*FOCUS, *NORMAL, "leaf_sharpness", "local_sharpness", "mean", "rms", "entropy",
          "noise_flat", "noise_haar", "noise_hp", "noise_mad", "illumination",
          "local_brightness_spread", "shadow", "highlight", "black", "white", "impulse",
          "lab_a", "lab_b", "saturation", "jpeg_grid", "mask_delta", "ref_error")
SCORES = ("exposure", "contrast", "focus", "noise", "light", "information")
CANDIDATES = ("A", "B", "C", "D", "E", "D_leaf", "D_local", "D_both")


def robust(s: pd.Series) -> dict:
    """Trung vị, MAD và phân vị. Điểm chuẩn hóa không xác định nếu MAD = 0."""
    x = s.dropna().astype(float)
    if not len(x) or not np.isfinite(x).all():
        raise ValueError("Cột hiệu chuẩn rỗng hoặc vô hạn")
    med = float(x.median())
    return dict(median=med, mad=float((x-med).abs().median()),
                **{f"p{k}": float(x.quantile(k/100)) for k in (1, 2, 5, 10, 25, 75, 90, 95, 98, 99)})


def z(df: pd.DataFrame, key: str, params: dict) -> pd.Series:
    """Điểm Z bền vững, dùng IQR nếu MAD sụp về 0."""
    s = params["stats"][key]
    scale = s["mad"]/.67448975 or (s["p75"]-s["p25"])/1.3489795
    if not scale:
        return pd.Series(np.nan, index=df.index)
    return (df[key]-s["median"])/scale


def reliable(df: pd.DataFrame, p: dict) -> pd.Series:
    """Không dùng chỉ số vùng lá cho quyết định nếu có dấu hiệu bất ổn."""
    ok = df.mask_status.eq("provisional")
    if "mask_delta" in df:
        ok &= df.mask_delta.le(p["stats"]["mask_delta"]["p95"])
    if "ref_error" in df:
        ok &= df.ref_error.isna() | df.ref_error.le(p["stats"]["ref_error"]["p95"])
    return ok


def blur_evidence(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Giá trị lớn hơn là bằng chứng thiếu nét mạnh hơn. Không dùng nhãn bệnh."""
    g = df.sharpness
    stats = p["stats"]["sharpness"]
    scaled = {k: -z(df, k, p) for k in (*FOCUS, *NORMAL, "leaf_sharpness", "local_sharpness")}
    whole = pd.DataFrame({k: scaled[k] for k in FOCUS}).median(axis=1)
    norm = pd.DataFrame({k: scaled[k] for k in NORMAL}).median(axis=1)
    ok = reliable(df, p)
    leaf = scaled["leaf_sharpness"].where(ok)
    local = scaled["local_sharpness"].where(ok)
    def combine(*parts: pd.Series) -> pd.Series:
        return pd.concat([whole, *parts], axis=1).mean(axis=1)
    return pd.DataFrame(dict(A=-g, B=stats["median"]-g, C=scaled["sharpness"],
        D=whole, E=norm.fillna(whole), D_leaf=combine(leaf), D_local=combine(local),
        D_both=combine(leaf, local)))


def components(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Điểm thực nghiệm 0–100. Ba độ lệch chuẩn bền vững tương ứng 0 điểm."""
    risks = pd.DataFrame(dict(exposure=z(df,"mean",p).abs(), contrast=-z(df,"rms",p),
        focus=blur_evidence(df,p)["D"], noise=z(df,"noise_flat",p),
        light=z(df,"illumination",p), information=-z(df,"entropy",p)))
    return 100*(1-risks.clip(0,3)/3)


def score(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """So sánh đều, nghịch tổng tương quan và tăng gấp đôi trọng số nét."""
    parts = components(df, p)
    weights = pd.Series(p["weights"])
    sharp = weights.copy()
    sharp["focus"] *= 2
    values = parts.add_prefix("score_")
    values["score_equal"] = parts.mean(axis=1, skipna=False)
    values["score_corr"] = parts @ weights
    values["score_sharp"] = parts @ (sharp/sharp.sum())
    return values.clip(0, 100)


def fit(df: pd.DataFrame, synth: pd.DataFrame, limits: dict) -> tuple[dict, pd.DataFrame]:
    """So sánh quy tắc bằng độ chính xác cân bằng nhận loại can thiệp giả lập."""
    if (not df.calibration.all() or not synth.calibration.all() or
            not set(synth.image_id).issubset(df.image_id) or not df.image_id.is_unique):
        raise ValueError("Dữ liệu ngoài tập hiệu chuẩn")
    p = dict(stats={k: robust(df[k]) for k in FIELDS}, v1=limits)
    base = blur_evidence(df, p)
    p["cuts"] = {k: float(base[k].quantile(.95)) for k in CANDIDATES}
    p["cuts"].update(A=-limits["blur"], B=2*p["stats"]["sharpness"]["mad"], C=2.)
    corr = components(df, p).corr(method="spearman").abs()
    w = 1 / corr.sum().clip(lower=1)
    p["weights"] = (w/w.sum()).to_dict()
    # Không gán ảnh gốc là âm. Đối chứng là các can thiệp đơn khác.
    single = synth[synth.kind != "mixed"]
    target = single.kind.isin(BLURS)
    risks = blur_evidence(single, p)
    rows = []
    for method in CANDIDATES:
        flag = risks[method] > p["cuts"][method]
        tpr, tnr = float(flag[target].mean()), float((~flag[~target]).mean())
        rows.append(dict(method=method, threshold=p["cuts"][method],
                         detection=tpr, specificity=tnr, balanced=(tpr+tnr)/2,
                         original_rate=float((base[method] > p["cuts"][method]).mean())))
    result = pd.DataFrame(rows)
    p["method"] = result.loc[result.balanced.idxmax(), "method"]
    p["severe"] = float(base[p["method"]].quantile(.99))
    p["severe"] = max(p["severe"], p["cuts"][p["method"]])
    return p, result


def freeze() -> None:
    """Ghi vết tập, quy tắc và dấu kiểm trước khi chạy tập giữ riêng."""
    df = pd.read_csv(OUT/"features.csv", converters={k:float for k in old.METRICS})
    train = df[df.calibration].copy()
    sim = pd.read_csv(OUT/"synthetic_fit.csv")
    if sorted(sim.image_id.unique()) != synth_ids(df, True):
        raise ValueError("Sai tập biến thể hiệu chuẩn")
    p, results = fit(train, sim, read(old.OUTPUT/"run.json")["thresholds"])
    p.update(fit_ids=synth_ids(df, True), hold_ids=synth_ids(df, False),
             calibration_ids=sorted(train.image_id), seed=SEED, levels=LEVELS,
             mask_radius=2, window=32, shadow_max=5, highlight_min=250,
             review_status="PENDING HUMAN REVIEW", score_status="Experimental Score")
    table(results, "calibration_results.csv")
    dump(OUT/"parameters.json", p)
    digest = sha256((OUT/"parameters.json").read_bytes()).hexdigest()
    (OUT/"parameters.sha256").write_text(digest, encoding="ascii")
    print(results.to_string(index=False), p["method"], digest)


def locked() -> dict:
    """Từ chối tham số bị thay đổi sau khóa."""
    path = OUT/"parameters.json"
    if sha256(path.read_bytes()).hexdigest() != (OUT/"parameters.sha256").read_text():
        raise ValueError("Tham số đã thay đổi")
    return read(path)
