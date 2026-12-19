"""Đối chứng trên can thiệp biết trước. Không dùng ảnh gốc làm nhãn âm."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from . import m01_quality_calibration as cal
from . import m01_quality as old
from . import m01_quality_policy as pol
from .m01_v2_experiment import LEVELS, table

TARGETS = {"blur": cal.BLURS, "dark": ("under",), "bright": ("over",),
           "low_contrast": ("contrast",), "noise": ("gaussian_noise",),
           "impulse": ("salt_pepper",), "uneven": ("uneven",), "jpeg": ("jpeg",),
           "color": ("cast",)}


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


def evidence(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Xếp hạng can thiệp. Không chuyển dấu hiệu màu thành chẩn đoán cân bằng trắng."""
    return pd.DataFrame(dict(blur=cal.blur_evidence(df,p)[p["method"]],
        dark=-df["mean"], bright=df["mean"], low_contrast=-df.variance,
        noise=df.noise_flat, impulse=df.impulse,
        uneven=df.illumination, jpeg=df.jpeg_grid,
        color=pd.concat([cal.z(df,k,p).abs() for k in ("lab_a","lab_b")],axis=1).max(axis=1)))


def stages(df: pd.DataFrame, p: dict) -> dict[str, pd.DataFrame]:
    """Bổ sung lần lượt từng nhóm dấu hiệu. Cột không được hỗ trợ luôn tắt trong phép loại bỏ."""
    base = pd.DataFrame(old.diagnose(df, p["v1"])).reindex(columns=TARGETS, fill_value=False)
    all_flags = pol.classify(df,p)
    risks = cal.blur_evidence(df,p)
    configs = {"V1": base}
    for name, key in [("sharp","D"),("leaf","D_leaf"),("local","D_both")]:
        configs[name] = base.assign(blur=risks[key] > p["cuts"][key])
    configs["noise"] = configs["local"].assign(noise=all_flags.noise, impulse=all_flags.impulse)
    configs["light"] = configs["noise"].assign(uneven=all_flags.uneven)
    configs["all_D"] = configs["light"].assign(jpeg=all_flags.jpeg, color=all_flags.color)
    configs["V2"] = all_flags[list(TARGETS)]
    return configs


def evaluate(base: pd.DataFrame, synth: pd.DataFrame, p: dict) -> None:
    """Tách theo tập và mức, báo cáo cả chuyển trạng thái so với chính ảnh nguồn."""
    results, summary, metrics, ablation, sensitivity, ordering = [], [], [], [], [], []
    for split, data in synth.groupby("calibration"):
        phase = "fit" if split else "hold"
        aligned = base.set_index("image_id").loc[data.image_id].set_axis(data.index)
        v1 = pd.DataFrame(old.diagnose(data,p["v1"]))
        v2 = pol.classify(data,p)
        original = pol.classify(aligned,p)
        before = pd.DataFrame(old.diagnose(aligned,p["v1"]))
        risks = cal.blur_evidence(data,p)
        raw = evidence(data,p)
        flags = stages(data,p)
        single = data.kind != "mixed"
        target = data.kind.isin(cal.BLURS)
        for k in cal.CANDIDATES:
            cut = p["cuts"][k]
            for change in (-.10,0,.10):
                # Thay đổi biên độ ngưỡng theo 10% trị tuyệt đối, không chọn lại.
                used = cut+abs(cut)*change
                test = risks[k] > used
                sensitivity.append(dict(split=phase,method=k,offset=change,cut=used,
                    **binary(target[single],test[single],risks.loc[single,k])))
        for method, pred in flags.items():
            per_key = []
            for k, kinds in TARGETS.items():
                y = data.kind.isin(kinds)
                if k == "blur":
                    risk = risks[{"V1":"A","sharp":"D","leaf":"D_leaf","V2":p["method"]}.get(method,"D_both")]
                else:
                    risk = raw[k]
                scores = binary(y[single],pred.loc[single,k],risk[single])
                per_key.append(scores)
                if method in ("V1","V2") and (method != "V1" or k in v1):
                    metrics.append(dict(split=phase,method=method,issue=k,**scores))
            truth = pd.DataFrame({k:data.kind.isin(v) for k,v in TARGETS.items()})
            ablation.append(dict(split=phase,stage=method,blur_balanced=per_key[0]["balanced"],
                macro_f1=np.mean([s["f1"] for s in per_key]),
                mean_balanced=np.mean([s["balanced"] for s in per_key]),
                hamming=(truth[single] != pred[single]).to_numpy().mean(),
                exact_match=(truth[single] == pred[single]).all(axis=1).mean()))
        for (kind, level), sub in data.groupby(["kind","level"]):
            ix = sub.index
            keys = [k for k, kinds in TARGETS.items() if kind in kinds] or ["blur","dark","noise"]
            for k in keys:
                row = dict(split=phase,kind=kind,level=level,issue=k,n=len(ix))
                for tag, test, ref in (("v1",v1,before),("v2",v2,original)):
                    if k not in test:
                        continue
                    orig = ref.loc[ix,k]
                    detected = test.loc[ix,k]
                    row.update({tag+"_flag":int(detected.sum()),tag+"_baseline":int(orig.sum()),
                                tag+"_new":int((detected & ~orig).sum()),
                                tag+"_eligible":int((~orig).sum())})
                results.append(row)
            for col in ("sharpness","lap","ten","g_norm","lap_norm","ten_norm","noise_mad",
                        "noise_flat","noise_hp","noise_haar","jpeg_grid","impulse","illumination",
                        "highlight","shadow","local_sharpness","leaf_sharpness","rms","mean","entropy"):
                delta = sub[col]-aligned.loc[ix,col]
                summary.append(dict(split=phase,kind=kind,level=level,metric=col,
                                    median=sub[col].median(),delta=delta.median(),sd=delta.std()))
        for kind, sub in data.groupby("kind"):
            paired = aligned.loc[sub.index]
            for key in ("sharpness","lap","ten","g_norm","lap_norm","ten_norm","noise_mad",
                        "noise_flat","noise_hp","noise_haar","jpeg_grid","impulse","illumination",
                        "highlight","shadow","local_sharpness","leaf_sharpness","rms","mean","entropy"):
                grid = sub.pivot(index="image_id",columns="level",values=key)
                anchor = base.set_index("image_id").loc[grid.index,key].to_numpy()
                seq = np.column_stack([anchor,grid.to_numpy()])
                valid = np.isfinite(seq).all(axis=1) & (np.ptp(seq,axis=1)>0)
                if not valid.any():
                    continue
                ranks = rankdata(seq[valid],axis=1)
                ranks -= ranks.mean(axis=1,keepdims=True)
                rho = (ranks @ np.array([-1.5,-.5,.5,1.5]))/np.sqrt(5*(ranks**2).sum(axis=1))
                d = np.diff(seq[valid],axis=1)
                ordering.append(dict(split=phase,kind=kind,metric=key,n=int(valid.sum()),
                    spearman=rho.mean(),sd=rho.std(),strict_down=(d<0).all(axis=1).mean(),
                    strict_up=(d>0).all(axis=1).mean()))
    for rows, name in [(results,"synthetic_validation"),(summary,"response_curves"),
                       (metrics,"synthetic_classification"),(ablation,"ablation_results"),
                       (sensitivity,"threshold_sensitivity"),(ordering,"monotonicity")]:
        table(pd.DataFrame(rows), name+".csv")
