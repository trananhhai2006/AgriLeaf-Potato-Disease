"""Đối chứng A–E, chỉ số nhị phân và kiểm tra khóa. Không hiệu chuẩn trong API."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from modules.m01_core.basic_metrics import ROOT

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


def binary(y: np.ndarray, pred: np.ndarray, risk: np.ndarray) -> dict:
    """AUC theo hạng trung bình, diện tích PR theo bậc thang tại mỗi ngưỡng."""
    y, pred, risk = np.asarray(y, bool), np.asarray(pred, bool), np.asarray(risk, float)
    if not (len(y) == len(pred) == len(risk)) or not np.isfinite(risk).all():
        raise ValueError("Thiếu điểm liên tục")
    tp, fp, fn, tn = [int(z.sum()) for z in (y & pred, ~y & pred, y & ~pred, ~y & ~pred)]
    def ratio(a: int, b: int) -> float | None:
        return a/b if b else None
    positive, negative = tp+fn, tn+fp
    if not positive or not negative:
        raise ValueError("Cần cả hai lớp can thiệp")
    ranks = rankdata(risk)
    roc = (ranks[y].sum()-positive*(positive+1)/2)/(positive*negative)
    order = np.argsort(-risk)
    ends = np.r_[np.diff(risk[order]) != 0, True]
    cumulative = np.cumsum(y[order])[ends]
    pr = (np.diff(np.r_[0,cumulative])/positive * cumulative/(np.flatnonzero(ends)+1)).sum()
    f1 = 2*tp/(2*tp+fp+fn)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, accuracy=(tp+tn)/len(y),
                precision=ratio(tp,tp+fp), recall=tp/positive, f1=f1,
                macro_f1=(f1+2*tn/(2*tn+fp+fn))/2,
                balanced=(tp/positive+tn/negative)/2, fpr=fp/negative, fnr=fn/positive,
                roc_auc=roc, pr_auc=pr)


def best_cut(y: np.ndarray, risk: np.ndarray) -> float:
    """Tối đa F1 ở các ranh giới điểm khác nhau, không tách các ca đồng hạng."""
    order = np.argsort(-risk)
    r,t = risk[order],y[order]
    ends = np.r_[r[1:]!=r[:-1],True]
    f1 = 2*t.cumsum()/(t.sum()+np.arange(1,len(t)+1))
    i = int(np.argmax(np.where(ends,f1,-1.)))
    return float((r[i]+r[i+1])/2 if i+1<len(r) else np.nextafter(r[i],-np.inf))


def check_fit(df: pd.DataFrame, design: dict) -> None:
    """Từ chối mã ngoài hiệu chuẩn, trùng biến thể hoặc lọt nguồn sang tập kia."""
    if set(design["fit"]) & set(design["hold"]) or set(design["fit"]+design["hold"]) & set(
            design["previous_fit"]+design["previous_hold"]):
        raise ValueError("Trùng mã ảnh nguồn")
    if set(df.image_id)!=set(design["fit"]+design["previous_fit"]):
        raise ValueError("Sai mã hiệu chuẩn")
    if df.duplicated(["image_id","kind","level"]).any():
        raise ValueError("Trùng biến thể")


def read_locked(path: Path = ROOT/"outputs/research/m01/v21") -> dict:
    """Từ chối thay đổi ngoài quy trình hiệu chuẩn."""
    folder = Path(path)
    buf = (folder/"parameters.json").read_bytes()
    if sha256(buf).hexdigest()!=json.loads((folder/"lock.json").read_text(encoding="utf8"))["sha256"]:
        raise ValueError("Sai mã băm cấu hình")
    p = json.loads(buf)
    if p["version"]!="2.1":
        raise ValueError("Sai phiên bản")
    return p
