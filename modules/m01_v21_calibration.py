"""Hiệu chuẩn tuyến tính có điều chuẩn trên phép can thiệp, tách theo mã ảnh."""
from __future__ import annotations

from hashlib import sha256
import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

from . import m01_quality_calibration as old
from . import m01_quality_policy as policy
from . import m01_v21_data as data
from .m01_v21_data import OUT, save, TYPES, v1, v2
from .m01_v2_evaluation import binary

# Mỗi nhóm là một giả thuyết riêng, trước khi nhìn tập giữ riêng.
CANDIDATES = {
    "impulse": {"A3":"median3","A5":"median5","A7":"median7","B":"adaptive_median",
                "C":"local_mad","D":"isolated cluster","E":"impulse_joint impulse_leaf isolated cluster dct_zero",
                "density":"impulse_joint"},
    "noise": {"A":"hp","B":"haar","C":"patch","D":"noise_lap","E":"multiscale coarse",
              "band":"dct_noise dct_zero dct_tail dct_spread",
              "F":"dct_noise dct_zero dct_tail dct_spread patch haar coarse impulse_joint",
              "sparse":"dct_zero dct_tail dct_spread impulse_joint"},
    "uneven": {"A8":"field8 leaf_field8","A20":"field20 leaf_field20","A36":"field36 leaf_field36",
               "B":"field8 field20 field36 scale_gap leaf_field20","C":"log_light","D":"morph",
               "E":"frame_slope roi_slope bg_slope bg_residual bg_span frame_span roi_span",
               "F":"value_field lstar_field field8 field36 leaf_field20 log_light frame_slope roi_slope bg_slope bg_span bg_residual roi_span frame_residual cast_spread",
               "regional":"outer_log outer_trend outer_scatter outer_fit inside_log inside_trend outside_log outside_trend outside_scatter outside_fit alignment",
               "combined":"outer_log outer_trend outer_fit inside_log inside_trend outside_log outside_trend outside_scatter outside_fit alignment frame_slope roi_slope bg_slope bg_residual bg_span frame_span cast_spread",
               "tiles":"frame_slope frame_residual bg_slope bg_residual bg_span roi_slope roi_span frame_span mean cast_spread"},
    "blur": {"corrected":"correct_t correct_l dct_noise","multiscale":"ratio1 ratio2 smooth_t",
             "profile":"edge_width edge_strength consistency","denoise":"denoise_t",
             "joint":"correct_t correct_l ratio1 ratio2 smooth_t edge_width consistency dct_zero dct_spread jpeg_grid impulse_joint",
             "structural":"ratio1 ratio2 smooth_t consistency edge_width denoise_t dct_zero dct_noise jpeg_grid ringing impulse_joint g_norm lap_norm ten_norm",
             "simple":"g_norm lap_norm ten_norm dct_noise dct_zero dct_spread"},
    "jpeg":{"blocks":"jpeg_grid","ring":"ringing","bands":"jpeg_grid dct_zero dct_tail dct_spread lap_norm",
            "joint":"jpeg_grid dct_zero dct_tail dct_spread lap_norm ringing ratio1 consistency"},
    "color":{"ratios":"ratio_rb ratio_g","hsv":"saturation","lab":"lab_a lab_b",
             "zones":"cast_center cast_spread ratio_rb ratio_g saturation lab_a lab_b"}}
ISSUES = tuple(CANDIDATES)
GROUP_KEYS = {
    "spatial": "outer_log outer_trend outer_scatter outer_fit inside_log inside_trend inside_scatter inside_fit outside_log outside_trend outside_scatter outside_fit alignment",
    "band": "dct_noise dct_zero dct_tail dct_spread",
    "impulse": "median3 median5 median7 adaptive_median local_mad isolated cluster impulse_joint impulse_leaf",
    "gaussian": "hp haar patch noise_lap coarse multiscale",
    "edge": "correct_t correct_l ratio1 ratio2 smooth_t edge_width edge_strength consistency denoise_t ringing",
    "field": "value_field lstar_field field8 field20 field36 scale_gap leaf_field8 leaf_field20 leaf_field36 log_light morph",
    "scene": "frame_slope frame_span frame_residual roi_slope roi_span bg_slope bg_span bg_residual cast_spread cast_center ratio_rb ratio_g lab_a lab_b saturation jpeg_grid",
    "reference": "noise_flat noise_haar illumination local_brightness_spread impulse"}
LOOKUP = {k:g for g,keys in GROUP_KEYS.items() for k in keys.split()}
LOG = set((GROUP_KEYS["impulse"]+" "+GROUP_KEYS["gaussian"]+" dct_noise dct_spread g_norm lap_norm ten_norm correct_l correct_t smooth_t denoise_t").split())
V2_GROUPS = dict(impulse=["reference"], noise=["reference"], uneven=["reference"],
                 color=["scene"],jpeg=["scene"],blur=[])


def labels(frame: pd.DataFrame) -> pd.DataFrame:
    """Nhãn đa vấn đề được suy ra duy nhất từ danh sách thao tác."""
    return pd.DataFrame({k:frame.kind.map(lambda name: k in data.truth(name)) for k in TYPES})


def baseline(df: pd.DataFrame, p: dict) -> tuple[pd.DataFrame,pd.DataFrame]:
    """Tính các cờ V2 và điểm liên tục theo quy ước đối chứng cũ."""
    from .m01_v2_evaluation import evidence
    a = df.copy()
    for col in ("leaf_sharpness","local_sharpness"):
        if col not in a:
            a[col] = np.nan
    if "mask_status" not in a:
        a["mask_status"] = "unavailable"
    return policy.classify(a,p)[list(TYPES)], evidence(a,p)


def transform(x: np.ndarray, keys: list[str]) -> np.ndarray:
    """Log bớt ảnh hưởng ngoại lệ, thêm khoảng cách màu hai phía so với tâm."""
    a = x.copy()
    for j,k in enumerate(keys):
        if k in LOG:
            a[:,j] = np.log1p(np.maximum(a[:,j],0)*(65536 if LOOKUP.get(k)=="impulse" else 1))
    return a


def matrix(x: np.ndarray, model: dict) -> np.ndarray:
    """Chuẩn hóa theo tâm và độ lệch chuẩn hiệu chuẩn, thiếu dùng tâm."""
    z = np.nan_to_num((x-model["center"])/model["scale"],nan=0.).clip(-8,8)
    return np.c_[z,abs(z)] if model["issue"]=="color" else z


def fit_linear(x: np.ndarray, y: np.ndarray, keys: list, issue: str) -> dict:
    """Điểm tuyến tính, cực tiểu hóa tổn thất logistic cộng phạt L2 cố định."""
    center = np.nanmedian(x,axis=0)
    scale = np.nanstd(x,axis=0)
    model = dict(issue=issue,keys=keys,center=center.tolist(),scale=np.maximum(scale,1e-8).tolist(),
                 groups=sorted({LOOKUP[k] for k in keys if k in LOOKUP}))
    a = matrix(x,model)
    def cost(w: np.ndarray) -> tuple:
        s = a @ w[1:]+w[0]
        err = expit(s)-y
        return np.logaddexp(0.,s).sum()-y@s+.5*(w[1:]@w[1:]), np.r_[err.sum(),a.T@err+w[1:]]
    sol = minimize(cost,np.zeros(a.shape[1]+1),method="L-BFGS-B",jac=True,
                   options={"maxiter":300})
    if not sol.success:
        raise RuntimeError(sol.message)
    model.update(intercept=float(sol.x[0]),coef=sol.x[1:].tolist())
    return model


def predict(x: np.ndarray, m: dict) -> np.ndarray:
    """Điểm liên tục trước khi áp ngưỡng, không diễn giải như xác suất ảnh tốt."""
    return matrix(x,m)@m["coef"]+m["intercept"]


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


def load_phase(stage: str) -> pd.DataFrame:
    """Ghép hai họ kịch bản, giữ nguyên số liệu đối chứng V2 khi đã có."""
    tables = []
    for cohort in ("new","legacy"):
        name = f"{cohort}_{stage}"
        if sha256((OUT/(name+".csv")).read_bytes()).hexdigest()!=data.prior.read(OUT/(name+".json"))["sha256"]:
            raise ValueError("Bảng đã thay đổi")
        a = pd.read_csv(OUT/(name+".csv"))
        if cohort=="legacy":
            keys = ["image_id","kind","level"]
            b = pd.read_csv(v2.OUT/f"synthetic_{stage}.csv")
            for k in ("noise_flat","noise_haar","local_brightness_spread","illumination","impulse"):
                a[k] = b.set_index(keys)[k].reindex(pd.MultiIndex.from_frame(a[keys])).to_numpy()
        tables.append(a.assign(cohort=cohort))
    all_rows = pd.concat(tables,ignore_index=True)
    extra = pd.read_csv(OUT/f"spatial_{stage}.csv")
    joined = all_rows.merge(extra,on=["image_id","kind","level"],validate="one_to_one")
    if len(joined)!=len(all_rows):
        raise ValueError("Thiếu hàng đối chứng chiếu sáng")
    return joined


def calibrate() -> None:
    """So sánh bốn nếp gộp theo ảnh, khóa trước khi sinh biến thể giữ riêng."""
    plan = data.design()
    a = load_phase("fit")
    check_fit(a,plan)
    y = labels(a)
    p = old.locked()
    b,r = baseline(a,p)
    models,chosen,rows = {},{},[]
    folds = a.image_id.map(lambda k:int(k,16)%4).to_numpy()
    mixed = a.kind.map(lambda k: len(data.truth(k))>1).to_numpy()
    for issue,candidates in CANDIDATES.items():
        target = y[issue].to_numpy()
        options = dict(V2=None,**candidates)
        models[issue] = {}
        quality = {}
        for key,columns in options.items():
            if columns is None:
                risk,flag = r[issue].to_numpy(),b[issue].to_numpy()
                model = dict(issue=issue,groups=V2_GROUPS[issue])
            else:
                keys = columns.split()
                x = transform(a[keys].to_numpy(float),keys)
                risk = np.zeros(len(x))
                for i in range(4):
                    test = folds==i
                    model = fit_linear(x[~test],target[~test],keys,issue)
                    risk[test] = predict(x[test],model)
                model = fit_linear(x,target,keys,issue)
                model["cut"] = best_cut(target,risk)
                flag = risk>model["cut"]
            stats = binary(target,flag,risk)
            f_single = binary(target[~mixed],flag[~mixed],risk[~mixed])["f1"]
            f_mix = binary(target[mixed],flag[mixed],risk[mixed])["f1"] if issue=="blur" else None
            objective = (f_single+f_mix)/2 if issue=="blur" else stats["f1"]
            quality[key] = objective
            rows.append(dict(issue=issue,method=key,cut=model.get("cut"),single=f_single,
                             mixed=f_mix,objective=objective,**stats))
            models[issue][key] = model
        best = max(quality,key=quality.get)
        # Ở chế độ thích ứng, ưu tiên ít nhóm khi cách tối đa 0,01 F1.
        eligible = [k for k,s in quality.items() if s>=quality[best]-.01 and s>=quality["V2"]]
        cost = {"spatial":2,"band":1,"impulse":3,"scene":3,"edge":4,"gaussian":4,"field":6,"reference":6}
        cheap = min(eligible,key=lambda k:(sum(cost[g] for g in models[issue][k]["groups"]),-quality[k]))
        chosen[issue] = dict(research=best,adaptive=cheap)
    save("calibration_results.csv",pd.DataFrame(rows))
    cfg = dict(version="2.1",design=plan,models=models,chosen=chosen,previous=p,
               baseline_sha256=(v2.OUT/"parameters.sha256").read_text(),min_rms=1/255,
               uncertainty_margin=.2,regularization=1.,folds=4,
               fast=dict(blur="V2",impulse="C",noise="band"),
               gate=dict(dct_zero=.10,dct_noise=4.,impulse_joint=.0005),
               audited_masks=sorted(data.sources().query("mask_confidence!='provisional'").image_id))
    save("parameters.json",cfg)
    save("lock.json",dict(sha256=sha256((OUT/"parameters.json").read_bytes()).hexdigest()))
    print(chosen)


def read_locked(path: object = OUT) -> dict:
    """Từ chối thay đổi ngoài quy trình hiệu chuẩn."""
    from pathlib import Path
    folder = Path(path)
    buf = (folder/"parameters.json").read_bytes()
    if sha256(buf).hexdigest()!=data.prior.read(folder/"lock.json")["sha256"]:
        raise ValueError("Sai mã băm cấu hình")
    p = json.loads(buf)
    if p["version"]!="2.1":
        raise ValueError("Sai phiên bản")
    return p


def locked() -> dict:
    """Đọc cấu hình đã khóa, không cần truy cập ảnh nguồn."""
    return read_locked()


if __name__=="__main__":
    calibrate()
