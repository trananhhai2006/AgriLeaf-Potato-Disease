"""Module 1 – Image Quality Assessment (Đánh giá chất lượng ảnh), thuật toán 2.1."""
from __future__ import annotations

from time import perf_counter
import numpy as np

from ._image import Image, Mask
from .m01_core import advanced_metrics as q, config as cal, sharpness
from .m01_core.features import Frame
from .m01_core.mask_quality import image_id, load_mask
from .m01_core.noise import local_stats
from .m01_core.quality_policy import recommend
# Bộ chuyển tiếp giữ hợp đồng dữ liệu với M2 và bài thực hành CSE456.
from .m01_core.basic_metrics import (
    ROOT, SOURCE, OUTPUT, METRICS, FLAGS, image_paths, read_rgb, rgb_to_gray,
    histogram, gradients, measure, diagnose, split_calibration, thresholds,
)

__all__ = ["assess_quality"]
MODES = ("fast", "adaptive", "research")


def _risk(d: dict, model: dict) -> float:
    """Dùng cùng phép biến đổi và hệ số như đường chạy theo lô."""
    keys = model["keys"]
    a = np.array([[d.get(k) for k in keys]],dtype=float)
    return float(cal.predict(cal.transform(a,keys),model)[0])


def gate(d: dict, p: dict) -> bool:
    """Chỉ dùng nhánh dải tần nhanh khi nền cao tần rõ và ít xung."""
    g = p["gate"]
    return bool(d["dct_zero"]<g["dct_zero"] and d["dct_noise"]>g["dct_noise"]
                and d["impulse_joint"]<g["impulse_joint"])


def assess_quality(image: Image, leaf_mask: Mask | None = None, mode: str = "adaptive",
                   config: dict | None = None, *, image_id: str | None = None,
                   mask_trusted: bool = True) -> dict:
    """Đánh giá RGB uint8 H×W×3 (H, W ≥ 8), không sửa ảnh hoặc chạy bộ lọc.

    Mặt nạ tùy chọn có kiểu bool H×W. Mã ảnh chỉ dùng để đối chiếu
    danh sách mặt nạ đã rà soát. fast đo nhanh, adaptive chọn nhánh,
    research trả thêm bản đồ và chỉ số trong lá. None là chưa đo.
    Cấu hình tùy chọn phải có cùng cấu trúc với bộ tham số đã khóa.
    """
    start = perf_counter()
    if mode not in MODES:
        raise ValueError("Chế độ không hợp lệ")
    if config is None:
        config = cal.default_config()
    if not isinstance(config,dict) or config.get("version")!="2.1":
        raise ValueError("Sai phiên bản cấu hình")
    if image_id is not None and not isinstance(image_id, str):
        raise TypeError("Mã ảnh phải là chuỗi")
    if not isinstance(mask_trusted, bool):
        raise TypeError("Cần giá trị logic cho độ tin cậy mặt nạ")
    if not (cal.default_config().keys() - {"study_lock"}) <= config.keys():
        raise ValueError("Cấu hình thiếu trường bắt buộc")
    c = config
    p = c["previous"]
    trust = mask_trusted and image_id not in c["audited_masks"]
    f = Frame(image,leaf_mask,trust)
    f.comparison = mode=="research"
    d = f.d
    e = sharpness.reference_score(d,p)
    flags = {k:bool(v) for k,v in diagnose(d,p["v1"]).items()}
    flags.update(mask=bool(leaf_mask is not None and f.m is None),
                 clipping=bool(any(d[k]>p["stats"][k]["p99"] for k in ("black","white"))))
    scores = dict(blur_v2=e)
    reasons,methods,details = [],{},{}
    f.add("band")
    if d["black"]+d["white"]>0:
        if mode=="fast":
            ext = (f.y==0)|(f.y==255)
            med,mad = local_stats(f.y,3,ext)
            d["local_mad"] = float((abs(f.y[ext]-med)>np.maximum(32.,4*mad/q.MAD_SCALE)).sum()/f.y.size)
        else:
            f.add("impulse")
    else:
        d.update(local_mad=0.,impulse_joint=0.,isolated=0.,cluster=0.)
    if mode=="research":
        f.study()
        f.add("spatial")
    if mode=="adaptive":
        f.add("scene")
    for issue in cal.ISSUES:
        chosen = c["fast"].get(issue) if mode=="fast" else c["chosen"][issue][mode]
        if issue=="noise" and mode=="adaptive" and gate(d,c):
            chosen = "band"
        methods[issue] = chosen
        if chosen is None:
            flags[issue] = scores[issue] = None
            continue
        if chosen=="V2":
            if issue!="blur":
                raise ValueError("Cấu hình này chỉ hỗ trợ quy tắc E kế thừa cho mờ")
            risk,cut = e,p["cuts"]["E"]
        else:
            model = c["models"][issue][chosen]
            for group in model["groups"]:
                if group=="impulse" and all(k in d for k in model["keys"] if cal.LOOKUP.get(k)=="impulse"):
                    continue
                f.add(group)
            risk,cut = _risk(d,model),model["cut"]
        scores[issue] = risk
        flags[issue] = bool(risk>cut)
        details[issue] = dict(method=chosen,risk=risk,threshold=cut,
                              reason="Vượt ngưỡng" if risk>cut else "Chưa vượt ngưỡng")
        if issue!="jpeg" and abs(risk-cut)<c["uncertainty_margin"]:
            reasons.append(f"{issue} gần ngưỡng sàng lọc")
    flags["severe_blur"] = bool(flags["blur"] and e>p["severe"])
    if d["rms"]<c["min_rms"]:
        reasons.append("Tương phản gần 0, không thể xác nhận độ nét")
    if flags["mask"]:
        reasons.append("Mặt nạ chưa đáng tin, giữ đánh giá toàn khung")
    disagreement = sharpness.evaluate_blur_disagreement(
        flags["blur"], sharpness.detect_blur_reference(e, p))
    if disagreement:
        reasons.append(disagreement)
    if mode=="research":
        grids = f.maps()
        d.update({"local_"+k:value for k,value in q.summarize(grids).items()})
        d["maps"] = {k:[[float(x) if np.isfinite(x) else None for x in row] for row in a]
                     for k,a in grids.items()}
        if f.m is not None:
            d["leaf"] = q.profile(f.y,image,f.m,f.parts)
        else:
            d["leaf"] = None
        d["global"] = {k:d[k] for k in (*METRICS,"lap","ten","rms","black","white",
                        "highlight","shadow","noise_hp","noise_mad","noise_flat","noise_haar",
                        "impulse","illumination","jpeg_grid","g_norm","lap_norm","ten_norm")}
        d["global"].update(q.color(image,np.ones(f.y.shape,bool)))
    for key in ("noise_flat","impulse_joint","patch","correct_t","edge_width","field20",
                "local_entropy","leaf","maps","cast_center","jpeg_grid"):
        d.setdefault(key,None)
    # Ảnh có dấu nén JPEG chưa đủ để yêu cầu chụp lại.
    # Giữ điểm gốc, dùng quy tắc khối V2 cho điều phối.
    operational = flags.copy()
    if mode!="fast":
        block = d["jpeg_grid"]
        operational["jpeg"] = None if block is None else bool(block>p["stats"]["jpeg_grid"]["p99"])
        details["jpeg"]["review_basis"] = "Chỉ rà soát nén khi mức nhảy khối vượt P99 V2"
        details["jpeg"]["block_limit"] = p["stats"]["jpeg_grid"]["p99"]
    action = recommend(operational,reasons)
    if flags.get("jpeg") and not operational.get("jpeg"):
        action["uncertainty"]["jpeg"] = "Dấu nén không chứng minh mất chi tiết"
        if action["recommendations"][0]["target"]=="Keep":
            action["recommendations"][0]["reason"] = "Chỉ có dấu nén, mức nhảy khối chưa vượt P99 V2"
    triggers = {"band":"Kiểm tra năng lượng cao tần dù độ sáng bình thường",
                "impulse":"Có cực trị hoặc đối chiếu nghiên cứu",
                "gaussian":"Dải tần riêng lẻ chưa đủ, kiểm tra kết cấu",
                "scene":"Đánh giá chênh sáng, khối nén và màu",
                "field":"Đối chiếu trường sáng đa tỷ lệ",
                "spatial":"Kiểm tra độ dốc riêng trong lá và ngoại vi",
                "edge":"Kiểm tra mờ có thể bị nhiễu che khuất",
                "reference":"Đối chiếu nghiên cứu V2"}
    return dict(module="M1",version="2.1",mode=mode,config_version=c["version"],image_id=image_id,
                mask_status=f.status,quality_metrics=d,quality_flags=flags,policy_flags=operational,degradation_scores=scores,
                quality_score=None,methods=methods,evidence=details,
                activated={k:triggers[k] for k in sorted(f.done)},
                processing_time_ms=(perf_counter()-start)*1000,**action)
