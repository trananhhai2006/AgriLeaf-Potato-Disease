"""Định danh, phép thử có đối chứng và lưu trữ tách khỏi ba phiên bản đã khóa."""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from . import m01_quality as v1
from . import m01_quality_v2 as v2
from . import m01_v2_experiment as prior
from .m02_point_piecewise import Image, check_image

OUT = v1.ROOT / "outputs/m01_v21"
SEED = 4562107
LEVELS = dict(gaussian_blur=[.72, 1.55, 2.35], motion=[5, 9, 15], defocus=[2, 4, 6],
              gaussian_noise=[5, 10, 21], salt_pepper=[.003, .016, .055],
              under=[.78, .54, .31], over=[1.21, 1.43, 1.87], contrast=[.74, .51, .26],
              uneven=[.30, .56, .79], jpeg=[68, 42, 17], cast=[.11, .23, .38])
SINGLE = dict(zip(LEVELS, ("blur","blur","blur","noise","impulse","dark","bright",
                           "low_contrast","uneven","jpeg","color")))
TYPES = tuple(dict.fromkeys(SINGLE.values()))
RECIPES = {k: [k] for k in LEVELS}
RECIPES.update(shadow=["uneven"], spot=["uneven"], multi=["uneven"],
               blur_noise=["gaussian_blur","gaussian_noise"],
               noise_blur=["gaussian_noise","gaussian_blur"],
               blur_dark=["motion","under"], noise_dark=["under","gaussian_noise"],
               mixed=["gaussian_blur","under","gaussian_noise"],
               blur_jpeg=["defocus","jpeg"], noise_jpeg=["gaussian_noise","jpeg"],
               light_blur=["uneven","motion"], impulse_blur=["gaussian_blur","salt_pepper"])
N = 48


def save(name: str, value: dict | pd.DataFrame) -> None:
    """Chỉ ghi tệp mới trong cây V2.1."""
    if Path(name).name != name or not name.endswith((".json", ".csv", ".sha256")):
        raise ValueError("Tên tệp không hợp lệ")
    OUT.mkdir(exist_ok=True)
    path = OUT/name
    if path.resolve().parent != OUT.resolve() or OUT.is_symlink():
        raise ValueError("Sai thư mục ghi")
    if isinstance(value, pd.DataFrame):
        value.to_csv(path,index=False,na_rep="NA",encoding="utf-8-sig")
    else:
        path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2),
                        encoding="utf8")


def sources() -> pd.DataFrame:
    """Kiểm tra khóa ghép và giữ dấu hiệu tin cậy từ lần đánh giá M2 trước."""
    a = prior.inputs()
    b = pd.read_csv(v2.OUT/"quality_metrics.csv")
    return a.merge(b[["image_id","image","calibration","mask_confidence","mask_delta",
                      "ref_error","leaf_area","candidate_area"]], how="left",
                   validate="one_to_one", on=["image_id","image","calibration"])


def design() -> dict:
    """Loại cả nguồn các cặp nghiên cứu phụ V2 trước khi xếp thứ tự băm."""
    from .m01_quality_calibration import locked
    p = locked()
    df = sources()
    used = set(p["fit_ids"] + p["hold_ids"]) | set(pd.read_csv(v2.OUT/"blur_matched.csv").image_id)
    def select(part: bool) -> list[str]:
        pool = df.loc[(df.calibration == part) & ~df.image_id.isin(used),"image_id"]
        return sorted(pool, key=lambda uid: sha256(f"{SEED}/{uid}".encode()).digest())[:N]
    return dict(seed=SEED, levels=LEVELS, recipes=RECIPES, fit=select(True), hold=select(False),
                previous_fit=p["fit_ids"], previous_hold=p["hold_ids"],
                allocation="M1 1721/431, nguồn giả lập mới từ cùng bộ ảnh")


def truth(kind: str) -> list[str]:
    """Chỉ gán nhãn phép can thiệp, kể cả khi thao tác sau che thao tác trước."""
    return [SINGLE[k] for k in RECIPES[kind]]


def variant(rgb: Image, uid: str, kind: str, level: int) -> Image:
    """Tái tạo theo mã ảnh. Cùng hiện thực nhiễu giữa ba mức và các cặp đối chứng."""
    check_image(rgb,rgb=True)
    if kind not in RECIPES or level not in (1,2,3):
        raise ValueError("Sai loại hoặc mức")
    out = rgb.copy()
    h,w = out.shape[:2]
    seed = int(sha256(f"{SEED}/{uid}".encode()).hexdigest()[:16],16)
    for op in RECIPES[kind]:
        a = LEVELS[op][level-1]
        rng = np.random.default_rng(seed)
        if op == "gaussian_blur":
            out = cv2.GaussianBlur(out,(0,0),a)
        elif op in ("motion","defocus"):
            if op == "motion":
                k = np.eye(a)
                if seed%3 == 1:
                    k = k[:,::-1]
                if seed%3 == 2:
                    k = np.ones((a,1))
            else:
                y,x = np.ogrid[-a:a+1,-a:a+1]
                k = (x*x+y*y<=a*a).astype(float)
            out = cv2.filter2D(out,-1,k/k.sum())
        elif op == "jpeg":
            ok,buf = cv2.imencode(".jpg",out[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,a])
            if not ok:
                raise OSError("Lỗi JPEG")
            out = cv2.imdecode(buf,cv2.IMREAD_COLOR)[:,:,::-1].copy()
        elif op == "salt_pepper":
            u = rng.random((h,w))
            out[u<a/2],out[u>1-a/2] = 0,255
        else:
            x = out.astype(np.float32)
            if op == "gaussian_noise":
                x += rng.normal(0,a,(h,w,1))
            elif op == "uneven":
                v,u = np.ogrid[-1:1:h*1j,-1:1:w*1j]
                if seed%2:
                    u,v = -u,-v
                if kind == "shadow":
                    field = -.5*(1+np.tanh(8*(u+.35*v)))
                elif kind == "spot":
                    field = np.exp(-((u-.2)**2+(v+.3)**2)/.22)
                elif kind == "multi":
                    field = np.sin(3*u)*np.cos(3*v)
                else:
                    field = (.65*u + .35*v)
                x *= (1+a*field)[:,:,None]
            elif op == "cast":
                x *= [1+a,1,1-a] if seed%2 else [1-a,1,1+a]
            elif op == "contrast":
                m = v1.rgb_to_gray(out).mean()
                x = m+a*(x-m)
            else:
                x *= a
            out = np.clip(x+.5,0,255).astype(np.uint8)
    return out
