"""Đối chứng trên biến thể. Nhãn thể hiện can thiệp, không phải chất lượng thực tế."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from . import m01_v21_calibration as cal
from . import m01_v21_data as data
from .m01_v21_data import OUT, TYPES, save, v1, v2
from .m01_v2_evaluation import binary
from .m01_v21_noise import band

NAMES = dict(impulse="impulse_noise",noise="gaussian_noise",blur="blur",uneven="illumination",
             jpeg="jpeg",color="color_cast")


def counts(y: np.ndarray, h: np.ndarray) -> dict:
    """Tổng hợp kể cả tổ hợp chỉ có một loại nhãn, chỉ số vô nghĩa trả thiếu."""
    a,b = np.asarray(y,bool),np.asarray(h,bool)
    tp,fp,fn,tn = (int(x.sum()) for x in (a&b,~a&b,a&~b,~a&~b))
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None,
                f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)


def multi(y: pd.DataFrame, h: pd.DataFrame) -> dict:
    """Ghi riêng độ bao phủ. Với chỉ số toàn bộ, cờ chưa hỗ trợ được coi là không bật."""
    yn,hn = y.to_numpy(bool),h.fillna(False).to_numpy(bool)
    macro = [counts(yn[:,i],hn[:,i])["f1"] for i in range(yn.shape[1])]
    return dict(micro_f1=counts(yn,hn)["f1"],macro_f1=float(np.mean([x for x in macro if x is not None])),
                hamming=float((yn!=hn).mean()),exact=float((yn==hn).all(1).mean()),
                coverage=float(h.notna().to_numpy().mean()))


def decisions(a: pd.DataFrame, p: dict) -> tuple:
    """Tái sử dụng đặc trưng đã đo, chọn đúng nhánh áp dụng trong API."""
    base,r0 = cal.baseline(a,p["previous"])
    h1 = pd.DataFrame(v1.diagnose(a,p["previous"]["v1"])).reindex(columns=TYPES)
    h1 = h1.astype("boolean")
    r1 = r0.copy()
    r1["blur"] = -a.sharpness
    versions = {"V1":h1,"V2":base}
    risks = {"V1":r1,"V2":r0}
    options = {}
    for issue,models in p["models"].items():
        for key,m in models.items():
            if key=="V2":
                flag,risk = base[issue],r0[issue]
            else:
                x = cal.transform(a[m["keys"]].to_numpy(float),m["keys"])
                risk = pd.Series(cal.predict(x,m)-m["cut"],index=a.index)
                flag = risk>0
            options[issue,key] = flag,risk
    g = p["gate"]
    branch = (a.dct_zero<g["dct_zero"]) & (a.dct_noise>g["dct_noise"]) & (a.impulse_joint<g["impulse_joint"])
    for mode in ("fast","research","adaptive"):
        h,r = base.astype("boolean"),r0.copy()
        for issue in cal.ISSUES:
            key = p["fast"].get(issue) if mode=="fast" else p["chosen"][issue][mode]
            if key is None:
                h[issue],r[issue] = pd.NA,np.nan
                continue
            h[issue],r[issue] = options[issue,key]
        if mode=="adaptive":
            flag,score = options["noise","band"]
            h.loc[branch,"noise"],r.loc[branch,"noise"] = flag[branch],score[branch]
        versions[mode],risks[mode] = h.astype("boolean"),r
    return versions,risks,options,branch


def interval(uid: pd.Series, y: pd.Series, pred: pd.Series) -> tuple:
    """Khoảng phân vị 95% của F1, lấy lại 500 mẫu theo ảnh gốc."""
    h = pred.astype(bool)
    groups = pd.DataFrame(dict(tp=y&h,fp=~y&h,fn=y&~h)).groupby(uid).sum().to_numpy()
    rng = np.random.default_rng(data.SEED)
    tp,fp,fn = groups[rng.integers(0,len(groups),(500,len(groups)))].sum(axis=1).T
    return tuple(np.quantile(2*tp/np.maximum(1,2*tp+fp+fn),[.025,.975]))


def validate() -> None:
    """Đánh giá duy nhất cấu hình đã khóa trên hai họ nguồn giữ riêng."""
    p = cal.locked()
    a = cal.load_phase("hold")
    if set(a.image_id)!=set(p["design"]["hold"]+p["design"]["previous_hold"]):
        raise ValueError("Sai tập giữ riêng")
    y = cal.labels(a)
    h,r,opt,branch = decisions(a,p)
    legacy = a.cohort=="legacy"
    mixed = a.kind.map(lambda k:len(data.truth(k))>1)
    scopes = {"legacy_single":legacy&~mixed,"legacy_all":legacy,"new_single":~legacy&~mixed,
              "new_mixed":~legacy&mixed,"new_all":~legacy}
    final,stages,bykind,modes,sensitivity,checks,problem = [],[],[],[],[],[],[]
    comparisons = {key:[] for key in cal.ISSUES}
    for scope,use in scopes.items():
        for mode,pred in h.items():
            modes.append(dict(scope=scope,mode=mode,n=int(use.sum()),
                missed_vs_research=int((h["research"][use].astype(bool)&~pred[use].fillna(False).astype(bool)).sum().sum()),
                gate=int(branch[use].sum()) if mode=="adaptive" else None,
                **multi(y[use],pred[use])))
            for issue in TYPES:
                t,guess = y[issue][use],pred[issue][use]
                if guess.isna().any() or not t.any() or t.all():
                    continue
                stats = binary(t,guess,r[mode][issue][use])
                lo,hi = interval(a.image_id[use],t,guess)
                final.append(dict(scope=scope,mode=mode,issue=issue,n=len(t),f1_lo=lo,f1_hi=hi,**stats))
        for (issue,method),(flag,score) in opt.items():
            t = y[issue][use]
            if not t.any() or t.all():
                continue
            comparisons[issue].append(dict(scope=scope,method=method,**binary(t,flag[use],score[use])))
        cumulative = h["V2"].copy()
        for name,key,method in [("V1",None,None),("V2",None,None),("impulse","impulse",None),
                ("gaussian","noise",None),("light","uneven",None),("corrected","blur","corrected"),
                ("multiscale","blur","multiscale"),("joint","blur","joint"),("complete",None,None)]:
            if key:
                cumulative[key] = opt[key,method or p["chosen"][key]["research"]][0]
            selected = h["V1"] if name=="V1" else h["research"] if name=="complete" else cumulative
            stages.append(dict(scope=scope,stage=name,**multi(y[use],selected[use]),
                blur_f1=counts(y.blur[use],selected.blur[use])["f1"]))
        for issue in cal.ISSUES:
            t = y[issue][use]
            if not t.any() or t.all():
                continue
            for shift in (-.5,0,.5):
                z = r["research"][issue][use]
                sensitivity.append(dict(scope=scope,issue=issue,logit_shift=shift,**binary(t,z>shift,z)))
    for (cohort,kind,level),sub in a.groupby(["cohort","kind","level"]):
        ix = sub.index
        for mode,pred in h.items():
            detail = multi(y.loc[ix],pred.loc[ix])
            for issue in TYPES:
                if pred.loc[ix,issue].notna().all():
                    bykind.append(dict(cohort=cohort,kind=kind,level=level,mode=mode,issue=issue,
                                       n=len(ix),**detail,**counts(y.loc[ix,issue],pred.loc[ix,issue])))
    for mode in ("adaptive","research"):
        pred = h[mode]
        for k in TYPES:
            for i in a.index[pred[k]!=y[k]]:
                problem.append(dict(mode=mode,image_id=a.image_id[i],cohort=a.cohort[i],
                    kind=a.kind[i],level=a.level[i],issue=k,error="FN" if y[k][i] else "FP",
                    margin=r[mode][k][i]))
    for key,rows in comparisons.items():
        save(NAMES[key]+"_comparison.csv",pd.DataFrame(rows))
    for key,rows in dict(synthetic_validation=final,mixed_degradation_results=bykind,
                         threshold_sensitivity=sensitivity,ablation_results=stages,
                         mode_comparison=modes,failure_cases=problem).items():
        save(key+".csv",pd.DataFrame(rows))
    df = pd.DataFrame(final)
    save("held_source_evaluation.csv",df[df.scope.str.startswith("new")])
    prior = pd.read_csv(v2.OUT/"synthetic_classification.csv").query("split=='hold'")
    for u in prior.itertuples():
        check = df[(df.scope=="legacy_single")&(df["mode"]==u.method)&(df.issue==u.issue)].iloc[0]
        for col in ("tp","fp","fn","tn"):
            if check[col]!=getattr(u,col):
                raise ValueError(f"Sai đối chứng {u.method} {u.issue} {col}")
    for mode in ("V1","V2","fast","adaptive","research"):
        for issue in TYPES:
            checks.append(pd.DataFrame({mode+"_"+issue:h[mode][issue]}))
    save("predictions.csv",pd.concat([a[["cohort","image_id","kind","level"]],y,*checks],axis=1))
    probes(a,h,y)
    print(df[(df.scope=="new_all")&(df["mode"]=="adaptive")][["issue","precision","recall","f1"]])


def probes(a: pd.DataFrame, h: dict, y: pd.DataFrame) -> None:
    """Đo gia tăng nhiễu theo cặp và các yếu tố gây lẫn. Không lấy ảnh gốc làm âm."""
    from .m01_v21_features import Frame
    source = data.sources().set_index("image_id")
    rows = []
    for uid,group in a[a.kind=="gaussian_noise"].groupby("image_id"):
        item = source.loc[uid]
        rgb = v1.read_rgb(v1.SOURCE/item.image)
        base = band(v1.rgb_to_gray(rgb))["dct_noise"]
        for t in group.itertuples():
            levels = data.LEVELS if t.cohort=="new" else data.prior.LEVELS
            added = levels["gaussian_noise"][t.level-1]
            estimate = np.sqrt(max(t.dct_noise**2-base**2,0))
            rows.append(dict(cohort=t.cohort,image_id=uid,level=t.level,sigma_added=added,
                estimate_increment=estimate,abs_error=abs(estimate-added),original_band=base))
    noise = pd.DataFrame(rows)
    save("noise_error.csv",noise)
    summary = []
    for key,b in noise.groupby("cohort"):
        diffs = b.pivot(index="image_id",columns="level",values="estimate_increment").to_numpy()
        summary.append(dict(cohort=key,mae=b.abs_error.mean(),
            spearman=spearmanr(b.estimate_increment,b.sigma_added).statistic,
            monotone=(np.diff(diffs,axis=1)>0).all(1).mean()))
    save("noise_summary.csv",pd.DataFrame(summary))
    # Đo cục bộ trên năm mã đầu theo thứ tự để giới hạn chi phí.
    samples = []
    for uid in sorted(a.loc[a.cohort=="new","image_id"].unique())[:5]:
        item = source.loc[uid]
        rgb = v1.read_rgb(v1.SOURCE/item.image)
        m = v2.load_mask(v2.SECOND/item.image/"02_leaf_mask.png")
        for row in a[a.image_id==uid].itertuples():
            f = Frame(data.variant(rgb,uid,row.kind,row.level),m,item.mask_confidence=="provisional")
            samples.append(dict(image_id=uid,kind=row.kind,level=row.level,
                local_entropy=float(np.nanmedian(f.maps()["entropy"])),dct_noise=row.dct_noise,**f.d))
    save("mixed_measures.csv",pd.DataFrame(samples))
    a = a.copy()
    a["area"] = a.image_id.map(source.candidate_area)
    a["mask"] = a.image_id.map(source.mask_confidence)
    a["texture"] = a.image_id.map(pd.read_csv(v2.OUT/"quality_metrics.csv").set_index("image_id").leaf_entropy)
    summary = []
    for field in ("area","mask","texture","rms","jpeg_grid"):
        groups = a[field] if field=="mask" else pd.qcut(a[field],4,duplicates="drop")
        for k,group in a.groupby(groups,observed=True):
            ix = group.index
            for issue in ("blur","noise","impulse","uneven"):
                summary.append(dict(field=field,bin=str(k),issue=issue,n=len(group),
                                   **counts(y.loc[ix,issue],h["adaptive"].loc[ix,issue])))
    save("confounders.csv",pd.DataFrame(summary))


if __name__=="__main__":
    validate()
