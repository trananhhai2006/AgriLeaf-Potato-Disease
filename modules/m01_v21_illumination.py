"""Trường sáng chuẩn hóa theo trọng số, xu thế giữa các ô và dấu hiệu màu."""
from __future__ import annotations

import cv2
import numpy as np

from .m01_quality_metrics import validate_mask
from .m02_point_piecewise import Image, Mask


def field(x: np.ndarray, m: Mask | None, sigma: float) -> np.ndarray:
    """Ước lượng trên lưới thu nhỏ bốn lần, giữ cả tử số và trọng số tới cuối."""
    if not np.isfinite(sigma) or sigma<=0:
        raise ValueError("Sigma phải dương")
    if m is not None:
        validate_mask(m,x.shape)
    size = tuple(max(1,d//4) for d in x.shape[::-1])
    def smooth(a: np.ndarray) -> np.ndarray:
        small = cv2.resize(a,size,interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(small,(0,0),sigma/4)
    if m is None:
        return smooth(x)
    w = smooth(m.astype(np.float32))
    return np.divide(smooth(x*m),w,out=np.full_like(w,np.nan),where=w>1e-6)


def spread(a: np.ndarray) -> float:
    """Khoảng giữa phân vị 5 và 95."""
    return float(np.ptp(np.percentile(a,[5,95])))


def tiles(x: np.ndarray, m: Mask | None = None) -> tuple[np.ndarray,np.ndarray]:
    """Lưới trung bình và tỷ lệ phủ bằng trung bình diện tích."""
    avg = lambda a: cv2.resize(a,(8,8),interpolation=cv2.INTER_AREA)
    if m is None:
        return avg(x),np.ones((8,8),bool)
    w = avg(m.astype(np.float32))
    return avg(x*m)/np.maximum(w,1e-6),w>=.25


def trends(x: np.ndarray, m: Mask | None, prefix: str) -> dict:
    """Biên độ xu hướng bậc một và phần dư của lưới ô."""
    a,ok = tiles(x,m)
    keys = [prefix+s for s in ("span","slope","residual","median")]
    if ok.sum()<4:
        return dict.fromkeys(keys)
    v,u = np.indices(a.shape)/3.5-1
    mat = np.stack([np.ones_like(u),u,v],-1)[ok]
    b = a[ok]
    coeff = np.linalg.lstsq(mat,b,rcond=None)[0]
    return dict(zip(keys,[spread(b),float(np.linalg.norm(coeff[1:])),
                          float((b-mat@coeff).std()),float(np.median(b))]))


def describe(x: np.ndarray, rgb: Image, m: Mask | None, lab: np.ndarray | None,
             hsv: np.ndarray | None, full: bool) -> dict:
    """So sánh độ sáng, phản xạ gần đúng và tỷ số kênh trong các vùng."""
    d = trends(x,None,"frame_")
    d.update(trends(x,m,"roi_") if m is not None else dict.fromkeys(
        ("roi_span","roi_slope","roi_residual","roi_median")))
    r,g,b = cv2.mean(rgb)[:3]
    d.update(ratio_rb=float(np.log((r+1)/(b+1))), ratio_g=float(g/(r+b+1)))
    if lab is not None and hsv is not None:
        d.update(saturation=cv2.mean(hsv)[1]/255,lab_a=cv2.mean(lab)[1]-128,
                 lab_b=cv2.mean(lab)[2]-128)
    small = cv2.resize(rgb.astype(np.float32),(8,8),interpolation=cv2.INTER_AREA)
    z = np.log((1+small[:,:,0])/(1+small[:,:,2]))
    d["cast_spread"] = spread(z)
    d["cast_center"] = float(np.median(z))
    # Không coi nền là lá. Xu hướng riêng trên nền có thể giúp phân biệt bóng và sắc tố.
    d.update(trends(x,~m,"bg_") if m is not None else dict.fromkeys(
        ("bg_span","bg_slope","bg_residual","bg_median")))
    if not full:
        return d
    ok = cv2.resize(m.astype(np.float32),(x.shape[1]//4,x.shape[0]//4),
                    interpolation=cv2.INTER_AREA)>=.5 if m is not None else None
    for sigma in (8,20,36):
        d[f"field{sigma}"] = spread(field(x,None,sigma))
        if ok is not None and ok.any():
            d[f"leaf_field{sigma}"] = spread(field(x,m,sigma)[ok])
        else:
            d[f"leaf_field{sigma}"] = None
    d["scale_gap"] = d["field8"]-d["field36"]
    d["log_light"] = spread(field(np.log(x+.01),None,20))
    small = cv2.resize(x,(64,64),interpolation=cv2.INTER_AREA)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))
    d["morph"] = spread(cv2.morphologyEx(cv2.morphologyEx(small,cv2.MORPH_CLOSE,k),cv2.MORPH_OPEN,k))
    for key,a in (("value",hsv[:,:,2]),("lstar",lab[:,:,0])):
        d[key+"_field"] = spread(field(a.astype(np.float32)/255,None,20))
    return d

def spatial(y: Image, m: Mask | None) -> dict:
    """Độ trải logarit và độ nhất quán xu thế trên lá, nền, vùng ngoại vi."""
    from .m01_v21_noise import blocks
    n = max(2,min(y.shape)//12)
    grid = blocks(y,n)
    valid = blocks(m,n) if m is not None else None
    h,w = (d//n for d in y.shape)
    v,u = np.indices((h,w)).reshape(2,-1)
    v,u = 2*v/(h-1)-1,2*u/(w-1)-1
    ring = np.maximum(abs(u),abs(v))>.72
    # Trung vị chỉ trên ô nằm trọn trong vùng, không thay điểm ngoài lá bằng 0.
    b = np.log(np.median(grid,axis=1)+2)
    d = {}
    slopes = []
    for key,ok in (("outer",ring),("inside",valid.all(1) if valid is not None else None),
                   ("outside",~valid.any(1) if valid is not None else None)):
        keys = [key+s for s in ("_log","_trend","_scatter","_fit")]
        if ok is None or ok.sum()<8:
            d.update(dict.fromkeys(keys))
            slopes.append(None)
            continue
        z = b[ok]
        a = np.stack([np.ones_like(u),u,v],axis=1)[ok]
        p = np.linalg.lstsq(a,z,rcond=None)[0]
        residual = z-a@p
        slopes.append(p[1:])
        d.update(dict(zip(keys,[light_range(z),float(np.linalg.norm(p[1:])),
                                light_range(residual),float(1-residual.var()/(z.var()+1e-6))])))
    d["alignment"] = float(slopes[1]@slopes[2]) if all(s is not None for s in slopes[1:]) else None
    return d


def light_range(a: np.ndarray) -> float:
    """Khoảng chứa 80% giá trị ở giữa phân bố."""
    return float(np.ptp(np.percentile(a,[10,90])))
