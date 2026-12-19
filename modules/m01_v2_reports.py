"""Bảng nghiên cứu, rà soát mù, đo chi phí và lưu báo cáo M1 V2."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import json
import os

import cv2
import numpy as np
import pandas as pd
import psutil

from . import m01_quality as old
from . import m01_quality_v2 as v
from . import m01_quality_metrics as q
from . import m01_quality_policy as pol
from . import m01_quality_calibration as cal
from .m01_v2_evaluation import evaluate
from .m01_v2_experiment import OUT, SECOND, Peak, SEED, _one, dump, inputs, read, table

LABELS = ["image_id","blur_label","noise_label","exposure_label","contrast_label",
          "illumination_label","clipping_label","overall_quality","reviewer","confidence","notes"]
METRICS = ["mean","variance","entropy","sharpness","rms","lap","ten","g_norm","lap_norm",
           "ten_norm","noise_mad","noise_hp","noise_haar","noise_flat","impulse","shadow",
           "black","white","highlight","illumination","jpeg_grid","red","green","blue",
           "hue_deg","saturation","value","lab_l","lab_a","lab_b"]


def features() -> pd.DataFrame:
    """Giữ độ chính xác số thực M1 khi nạp bảng."""
    return pd.read_csv(OUT/"features.csv",converters={k:float for k in old.METRICS})


def manual(df: pd.DataFrame) -> pd.DataFrame:
    """Lấy cả 104 ca cũ, bất đồng và ca đối chứng. Không thay nhãn đã nhập."""
    pool = df.sort_values("image_id")
    keep = set(pool.loc[pool.v1_blur | pool.flag_blur, "image_id"])
    for condition, n in [(pool.mask_status!="provisional",5),(pool.v1_dark,16),
                         (pool.v1_bright,16),(pool.v1_low_contrast,12),
                         (pool.label=="Potato___healthy",20), (pool.v1_count==0,24)]:
        keep.update(pool[condition & ~pool.image_id.isin(keep)].image_id.head(n))
    keep.update(pool[~pool.image_id.isin(keep)].image_id.head(260-len(keep)))
    names = pool[pool.image_id.isin(keep)].sample(frac=1,random_state=SEED)
    manifest = names[["image_id","image","calibration"]]
    path = OUT/"manual_quality_labels.csv"
    if path.exists():
        labels = pd.read_csv(path,dtype=str,keep_default_na=False)
        if list(labels.columns) != LABELS or set(labels.image_id)!=keep:
            raise ValueError("Bảo vệ bộ nhãn đã có. Danh sách không trùng")
    else:
        labels = pd.DataFrame("",index=range(len(names)),columns=LABELS)
        labels["image_id"] = names.image_id.to_numpy()
        labels.to_csv(path,index=False,encoding="utf-8-sig",mode="x")
    table(manifest,"manual_review_manifest.csv")
    return names


def statistics(df: pd.DataFrame) -> None:
    """Báo cáo phân vị và số quan sát có dữ liệu. Độ lệch chuẩn giữa ảnh dùng n-1."""
    cols = [k for k in df.select_dtypes(include="number")
            if k not in ("elapsed_s","io_s")]
    def describe(a: pd.DataFrame) -> pd.DataFrame:
        return a.describe(percentiles=[.01,.05,.25,.5,.75,.95,.99]).T.rename_axis("metric").reset_index()
    table(describe(df[cols]),"quality_statistics.csv")
    table(pd.concat([describe(g[cols]).assign(label=label) for label,g in df.groupby("label")]),
          "quality_by_class.csv")
    scopes = []
    for prefix, scope in [("","global"),("leaf_","leaf"),("local_","local")]:
        keys = [prefix+k for k in METRICS] if scope!="local" else [k for k in cols if k.startswith("local_")]
        section = df[keys].rename(columns=lambda k:k.removeprefix(prefix))
        scopes.append(describe(section).assign(scope=scope))
    table(pd.concat(scopes),"quality_by_scope.csv")
    for name, keys in {
        "noise_analysis":["noise_mad","noise_hp","noise_haar","noise_flat","impulse","jpeg_grid",
                          "leaf_noise_flat","leaf_noise_haar","local_noise","flag_noise","flag_impulse"],
        "illumination_analysis":["mean","illumination","leaf_illumination","local_brightness_spread",
            "shadow","highlight","black","white","leaf_shadow","leaf_highlight","flag_clipping","flag_uneven"],
        "mask_sensitivity":[k for k in df if k.startswith(("erode_","dilate_","shift_","ref_","mask_"))]+["leaf_area","leaf_reliable"],
        "blur_analysis":["v1_blur","flag_blur","v1_count","blur_risk","mask_delta","leaf_area",
            "candidate_area","local_sharpness","local_sharpness_spread","leaf_reliable","local_contrast",
            *[a+k for a in ("","leaf_") for k in METRICS[:15]]],
    }.items():
        table(df[["image_id","image","label","calibration",*keys]],name+".csv")
    key = ["mean","variance","entropy","sharpness","lap","ten","rms","g_norm","lap_norm",
           "ten_norm","leaf_sharpness","local_sharpness","noise_flat","leaf_area","mask_delta",
           "illumination","candidate_area"]
    table(df[key].corr(method="spearman").rename_axis("metric").reset_index(),"correlation.csv")
    groups = {"v1_blur":df.v1_blur,"v1_clear":df.v1_count==0,
              "late_blur":df.v1_blur & df.label.eq("Potato___Late_blight"),
              "late_clear":df.v1_count.eq(0) & df.label.eq("Potato___Late_blight"),
              "both":df.v1_blur & df.flag_blur,"only_v1":df.v1_blur & ~df.flag_blur,
              "only_v2":~df.v1_blur & df.flag_blur}
    extra = ["leaf_mean","leaf_rms","block_entropy_candidate","block_entropy_remaining",
             "block_entropy_ridge","block_entropy_background","leaf_entropy","noise_haar","jpeg_grid"]
    table(pd.DataFrame([dict(group=g,n=int(m.sum()),**df.loc[m,key+extra].median().to_dict())
                       for g,m in groups.items()]),"blur_groups.csv")
    table(df[[k for k in df if k.startswith("score_")]].corr(method="spearman")
          .rename_axis("metric").reset_index(),"score_correlation.csv")


def export(df: pd.DataFrame, params: dict, ordered: list[dict], review: pd.DataFrame,
           examples: list[str]) -> float:
    """Xuất JSON, bản đồ mẫu, và các kế hoạch không tự thực thi."""
    start = perf_counter()
    chosen = set(review.image_id) | set(examples)
    rows = []
    selected = set(review.image_id)
    for row, policy in zip(df.to_dict("records"), ordered):
        directory = OUT/row["image"]
        uid = row["image_id"]
        ident = dict(image_id=uid,image=row["image"])
        def clean(x: object) -> object:
            return None if pd.isna(x) else x
        measurements = {k:clean(val) for k,val in row.items()
                        if not k.startswith(("flag_","score_","v1_"))}
        dump(directory/"01_v2_metrics.json",measurements)
        dump(directory/"01_v2_quality_report.json", dict(**ident, method=params["method"],
            flags={k[5:]:row[k] for k in row if k.startswith("flag_") and k!="flag_count"},
            flag_count=row["flag_count"],
            scores={k[6:]:clean(row[k]) for k in row if k.startswith("score_")},
            score_status=params["score_status"], mask_confidence=row["mask_confidence"],
            v1={k:row["v1_"+k] for k in old.FLAGS}, state=policy["state"]))
        dump(directory/"01_v2_recommendation.json",{**ident,**policy})
        dump(directory/"01_v2_review_status.json",dict(**ident, selected=uid in selected,
            validation="PENDING HUMAN REVIEW", required=policy["review_required"],
            uncertain=policy["uncertain"], severity_review=bool(row["flag_severe_blur"])))
        if uid in chosen or policy["review_required"]:
            y = np.load(old.OUTPUT/row["image"]/"01_gray.npy",allow_pickle=False)
            leaf = v.load_mask(SECOND/row["image"]/"02_leaf_mask.png")
            np.savez_compressed(directory/"quality_maps.npz",**q.maps(y,leaf))
        for step in policy["steps"]:
            rows.append(dict(**ident,**step))
    table(pd.DataFrame(rows),"recommendations.csv")
    return perf_counter()-start


def report() -> None:
    """Áp dụng cấu hình khóa, đánh giá và ghi kết quả."""
    cv2.setNumThreads(1)
    start = perf_counter()
    with Peak() as peak:
        p = cal.locked()
        base = features()
        measured = pol.classify(base,p)
        scores = cal.score(base,p)
        df = pd.concat([base,measured.add_prefix("flag_"),scores],axis=1).copy()
        df["leaf_reliable"] = cal.reliable(df,p)
        df["mask_confidence"] = np.where(df.leaf_reliable,"provisional","uncertain")
        df["blur_risk"] = cal.blur_evidence(df,p)[p["method"]]
        df["v1_count"] = df[["v1_"+k for k in old.FLAGS]].sum(axis=1)
        df["flag_count"] = measured[pol.FLAGS].sum(axis=1)
        df["core_count"] = measured[list(old.FLAGS)].sum(axis=1)
        decisions = [pol.recommend(d) for d in measured.to_dict("records")]
        df["state"] = [d["state"] for d in decisions]
        df["review"] = [d["review_required"] for d in decisions]
        df["uncertain"] = [d["uncertain"] for d in decisions]
        df["targets"] = ["|".join(dict.fromkeys(t["target"] for t in d["steps"])) for d in decisions]
        table(df, "quality_metrics.csv")
        statistics(df)
        review = manual(df)
        examples = [df.loc[cond].iloc[0].image_id for cond in [
            df.v1_blur & df.flag_blur, df.v1_blur & ~df.flag_blur, ~df.v1_blur & df.flag_blur,
            (df.label=="Potato___healthy") & (df.state=="Keep"), df.leaf_area==1]]
        synth = pd.concat([pd.read_csv(OUT/f"synthetic_{s}.csv") for s in ("fit","hold")],
                          ignore_index=True)
        evaluate(base,synth,p)
        compare = []
        for phase, g in [("all",df),("fit",df[df.calibration]),("hold",df[~df.calibration])]:
            for version, prefix, num in [("V1","v1_","v1_count"),("V2-core","flag_","core_count"),
                                          ("V2-extended","flag_","flag_count")]:
                flags = pol.FLAGS if version=="V2-extended" else old.FLAGS
                compare.append(dict(split=phase,version=version,images=len(g),any_flags=int((g[num]>0).sum()),
                    multiple=int((g[num]>1).sum()), **{k:int(g[prefix+k].sum()) for k in flags}))
        table(pd.DataFrame(compare),"v1_v2_comparison.csv")
        duration = export(df,p,decisions,review,examples)
    stages = {s:read(OUT/(s+".json")) for s in ["extraction","time_fit","time_hold"]}
    summary = dict(**stages, report_seconds=perf_counter()-start, export_seconds=duration,
        report_peak_rss=peak.peak, real_validation="PENDING HUMAN REVIEW", examples=examples,
        review_sample=len(review), review=int(df.review.sum()), uncertain=int(df.uncertain.sum()),
        state=df.state.value_counts().to_dict(), alerts=measured.sum().to_dict(),
        targets={k:int(df.targets.str.contains(k,regex=False).sum()) for k in
                 ("M2","M3","M4","M5","M6","Keep","Review")},
        threshold_hash=(OUT/"parameters.sha256").read_text(),
        python=os.sys.version.split()[0], opencv=cv2.__version__,numpy=np.__version__,pandas=pd.__version__)
    dump(OUT/"run.json",summary)
    print(summary["state"],summary["targets"],duration)


def benchmark() -> None:
    """Năm lượt trên cùng lô ảnh hiệu chuẩn. Tách tính toán, đọc, ghi, truyền tham số."""
    import tempfile
    cv2.setNumThreads(1)
    sample = inputs().query("calibration").sample(12, random_state=SEED).to_dict("records")
    arrays = []
    for row in sample:
        name = row["image"]
        rgb = old.read_rgb(old.SOURCE/name)
        y = old.rgb_to_gray(rgb)
        leaf = v.load_mask(SECOND/name/"02_leaf_mask.png")
        arrays.append((rgb,y,y/255.,leaf))
    times = []
    def measure(key: str, fn, n: int = 12) -> None:
        fn()
        values = []
        with Peak() as peak:
            for _ in range(5):
                t = perf_counter()
                fn()
                values.append((perf_counter()-t)*1000/n)
        times.append(dict(task=key,images=n,repeats=5,ms=float(np.median(values)),
                          iqr_ms=float(np.percentile(values,75)-np.percentile(values,25)),
                          rss_mib=peak.peak/2**20))
    tasks = {
        "v1":lambda rgb,y,x,m:old.measure(y),
        "v2":lambda rgb,y,x,m:v.features(rgb,m),
        "numpy_derivatives":lambda rgb,y,x,m:q.derivatives(x,False),
        "opencv_derivatives":lambda rgb,y,x,m:q.derivatives(x),
        "mean":lambda rgb,y,x,m:x.mean(), "variance":lambda rgb,y,x,m:x.var(),
        "rms":lambda rgb,y,x,m:x.std(), "entropy":lambda rgb,y,x,m:q.entropy(y),
        "gradient":lambda rgb,y,x,m:np.hypot(*old.gradients(x)).mean(),
        "lap":lambda rgb,y,x,m:cv2.Laplacian(x,-1).var(),
        "ten":lambda rgb,y,x,m:(cv2.Sobel(x,-1,1,0)**2+cv2.Sobel(x,-1,0,1)**2).mean(),
        "high_pass":lambda rgb,y,x,m:cv2.Laplacian(x,-1).std()/np.sqrt(20),
        "mad":lambda rgb,y,x,m:q.mad(cv2.Laplacian(x,-1))/np.sqrt(20)/q.MAD_SCALE,
        "haar":lambda rgb,y,x,m:q.haar_noise(x,m),
        "noise_flat":lambda rgb,y,x,m:_quiet(x),
        "clipping":lambda rgb,y,x,m:((y<=5).mean(),(y>=250).mean(),(y==0).mean(),(y==255).mean()),
        "illumination":lambda rgb,y,x,m:q.light_field(x,m),
        "color":lambda rgb,y,x,m:q.color(rgb,m),
        "entropy_16":lambda rgb,y,x,m:v.regions(y,m,np.zeros_like(m)),
    }
    def _quiet(x: np.ndarray) -> float:
        lap,gx,gy = q.derivatives(x)
        e = gx**2+gy**2
        return q.mad(lap[e<=np.quantile(e,.25)])/np.sqrt(20)/q.MAD_SCALE
    for key, func in tasks.items():
        measure(key,lambda:[func(*a) for a in arrays])
    variations = []
    for win, step in [(64,64),(32,32),(32,16),(16,16)]:
        name = f"grid_{win}_{step}"
        measure(name,lambda:[q.maps(y,m,win,step) for _,y,_,m in arrays])
        for _,y,_,m in arrays:
            before = q.maps(y,m,win,step)
            after = q.maps(np.roll(y,1,axis=1), np.roll(m,1,axis=1),win,step)
            for key, grid in before.items():
                variations.append(dict(grid=name,metric=key,bytes=sum(t.nbytes for t in before.values()),
                    valid=float(np.isfinite(grid).mean()),median=float(np.nanmedian(grid)),
                    shift_mae=float(np.nanmean(np.abs(after[key]-grid)))))
    table(pd.DataFrame(variations).groupby(["grid","metric"]).mean().reset_index(),"window_stability.csv")
    errors = [max(float(np.max(np.abs(a-b))) for a,b in zip(q.derivatives(x,False),q.derivatives(x)))
              for _,_,x,_ in arrays]
    measure("read_rgb",lambda:[old.read_rgb(old.SOURCE/r["image"]) for r in sample])
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        def write_test() -> None:
            for i,row in enumerate(sample):
                b = Path(temp)/str(i)
                b.mkdir(exist_ok=True)
                for f in (OUT/row["image"]).glob("*.json"):
                    (b/f.name).write_bytes(f.read_bytes())
        from pathlib import Path
        measure("read_write_json",write_test)
    measure("sequential_io_features",lambda:[_one(r) for r in sample])
    with ThreadPoolExecutor(2) as pool:
        measure("parallel_io_features",lambda:list(pool.map(_one,sample)))
    table(pd.DataFrame(times),"benchmark.csv")
    dump(OUT/"numerical_check.json",dict(max_error=max(errors),images=len(errors)))
    print(pd.DataFrame(times).round(4).to_string(index=False))
