"""API M1 V2.1. Dùng ảnh RGB 8 bit, mặt nạ logic tùy chọn, không đổi ảnh gốc."""
from __future__ import annotations

from functools import lru_cache
from time import perf_counter
from hashlib import sha256
import json
import numpy as np

from . import m01_v21_calibration as cal
from . import m01_quality as v1
from . import m01_quality_metrics as q
from .m01_v21_features import Frame
from .m01_v21_data import OUT
from .m01_v21_policy import recommend
from .m02_point_piecewise import Image, Mask

MODES = ("fast","adaptive","research")


@lru_cache(maxsize=1)
def _load(stamp: tuple) -> dict:
    """Đọc lại khi cấu hình hoặc tệp khóa thay đổi."""
    if stamp:
        return cal.locked()
    return portable()


def portable() -> dict:
    """Cấu hình tối thiểu cho ứng dụng và kiểm thử không có bộ dữ liệu."""
    path = v1.ROOT/"configs/m01_v21.json"
    obj = json.loads(path.read_text(encoding="utf8"))
    if sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest() != (
            "8d682307d2e491250fdb3bf49cb85cf57ac19fccd403f5a238f762596c12a9b0"):
        raise ValueError("Cấu hình đóng gói đã thay đổi")
    return obj


def _evidence(d: dict, p: dict) -> float:
    """Quy tắc E, dự phòng dùng tín hiệu thô khi phương sai gần 0."""
    keys = ("g_norm","lap_norm","ten_norm") if d["rms"]>=1/255 else ("sharpness","lap","ten")
    s = p["stats"]
    return float(np.median([(s[k]["median"]-d[k])*.67448975/s[k]["mad"] for k in keys]))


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
    """Trả báo cáo tuần tự hóa được. Mã ảnh chỉ để tra độ tin cậy mặt nạ M2 đã kiểm tra."""
    start = perf_counter()
    if mode not in MODES:
        raise ValueError("Chế độ không hợp lệ")
    if config is None:
        files = [OUT/"parameters.json",OUT/"lock.json"]
        config = _load(tuple(f.stat().st_mtime_ns for f in files) if any(f.exists() for f in files) else ())
    if not isinstance(config,dict) or config.get("version")!="2.1":
        raise ValueError("Sai phiên bản cấu hình")
    c = config
    p = c["previous"]
    trust = mask_trusted and image_id not in c["audited_masks"]
    f = Frame(image,leaf_mask,trust)
    f.comparison = mode=="research"
    d = f.d
    e = _evidence(d,p)
    flags = {k:bool(v) for k,v in v1.diagnose(d,p["v1"]).items()}
    flags.update(mask=bool(leaf_mask is not None and f.m is None),
                 clipping=bool(any(d[k]>p["stats"][k]["p99"] for k in ("black","white"))))
    scores = dict(blur_v2=e)
    reasons,methods,details = [],{},{}
    f.add("band")
    if d["black"]+d["white"]>0:
        if mode=="fast":
            from .m01_v21_noise import local_stats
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
    if flags["blur"] != (e>p["cuts"]["E"]):
        reasons.append("Hai phép đo mờ bất đồng, kiểm tra nhiễu và chi tiết gân")
    if mode=="research":
        grids = f.maps()
        d.update({"local_"+k:value for k,value in q.summarize(grids).items()})
        d["maps"] = {k:[[float(x) if np.isfinite(x) else None for x in row] for row in a]
                     for k,a in grids.items()}
        if f.m is not None:
            d["leaf"] = q.profile(f.y,image,f.m,f.parts)
        else:
            d["leaf"] = None
        d["global"] = {k:d[k] for k in (*v1.METRICS,"lap","ten","rms","black","white",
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
