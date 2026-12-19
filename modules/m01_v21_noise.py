"""Nhiễu xung và Gaussian. Các ước lượng biên độ dùng đơn vị mức xám 8 bit."""
from __future__ import annotations

from functools import lru_cache
import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .m01_quality_metrics import validate_mask, MAD_SCALE
from .m02_point_piecewise import Image, Mask, check_image


def local_stats(y: Image, size: int, select: Mask | None = None) -> tuple:
    """Trung vị và MAD chính xác, chỉ trích cửa sổ ứng viên khi có mặt nạ."""
    check_image(y)
    if size not in (3,5,7):
        raise ValueError("Cửa sổ phải là 3, 5 hoặc 7")
    win = sliding_window_view(np.pad(y,size//2,mode="edge"),(size,size))
    if select is not None:
        validate_mask(select,y.shape)
        win = win[select]
    med = np.median(win,axis=(-2,-1))
    return med,np.median(abs(win-med[...,None,None]),axis=(-2,-1))


def impulse(y: Image, valid: Mask | None, full: bool = True) -> dict:
    """Ứng viên cực trị, kiểm tra độ nổi cục bộ, mật độ và cụm liên thông."""
    ext = (y==0)|(y==255)
    out = {}
    if full:
        for s in (3,5,7):
            dist = cv2.absdiff(y,cv2.medianBlur(y,s))
            out[f"median{s}"] = float(((dist>50)&ext).mean())
    if not ext.any():
        return dict(out,adaptive_median=0.,local_mad=0.,isolated=0.,cluster=0.,
                    impulse_joint=0.,impulse_leaf=0. if valid is not None else None)
    center = y[ext].astype(float)
    med,mad = local_stats(y,3,ext)
    diff = abs(center-med)
    active = np.ones(len(center),bool)
    adaptive = np.zeros_like(active)
    for s in (3,5,7):
        if not active.any():
            break
        k = np.ones((s,s),np.uint8)
        lo,hi = cv2.erode(y,k)[ext],cv2.dilate(y,k)[ext]
        m = med if s==3 else cv2.medianBlur(y,s)[ext].astype(float)
        stable = (m>lo)&(m<hi)
        adaptive |= active & (stable | (s==7)) & (abs(center-m)>50)
        active &= ~stable
    robust = diff > np.maximum(32.,4*mad/MAD_SCALE)
    marked = np.zeros(y.shape,np.uint8)
    marked[ext] = robust
    n,labels,stats,_ = cv2.connectedComponentsWithStats(marked,connectivity=8)
    areas = stats[:,cv2.CC_STAT_AREA]
    sizes = areas[labels[ext]]
    density = cv2.boxFilter(ext.astype(np.float32),-1,(5,5))[ext]
    joint = robust & (density<.48) & ((sizes<=6)|adaptive)
    out.update(adaptive_median=float(adaptive.sum()/y.size), local_mad=float(robust.sum()/y.size),
               isolated=float((robust & (sizes==1)).sum()/y.size),
               cluster=float((robust & (sizes>1)).sum()/y.size),
               impulse_joint=float(joint.sum()/y.size),
               impulse_leaf=float(joint[valid[ext]].sum()/valid.sum())
               if valid is not None and valid.any() else None)
    return out


@lru_cache(maxsize=1)
def basis() -> np.ndarray:
    """Các hàng trực chuẩn của biến đổi cosin 8 × 8, bỏ thành phần một chiều."""
    i = np.arange(8)
    b = .5*np.cos(np.pi*(2*i+1)*i[:,None]/16)
    b[0] = 1/np.sqrt(8)
    return np.stack([np.outer(b[u],b[v]).ravel() for u in i for v in i
                     if u+v>=11]).astype(np.float32)


def blocks(a: np.ndarray, size: int) -> np.ndarray:
    """Dạng hàng khối, chỉ lấy ô đủ kích thước."""
    h,w = (n//size for n in a.shape)
    return a[:h*size,:w*size].reshape(h,size,w,size).transpose(0,2,1,3).reshape(-1,size*size)


def band(y: Image) -> dict:
    """Ước lượng nền cao tần bằng các hệ số cosin chéo gần góc Nyquist."""
    d = blocks(y,8).astype(np.float32) @ basis().T
    a = np.abs(d)
    return dict(dct_noise=float(np.median(a)/MAD_SCALE),
                dct_tail=float(np.mean(a>5)), dct_zero=float(np.mean(a<.65)),
                dct_spread=float(np.std(a.mean(1))))


def gaussian(y: Image, lap: np.ndarray, energy: np.ndarray, valid: Mask | None) -> dict:
    """So sánh thông cao, Haar, Laplacian, khối phẳng và đa tỷ lệ."""
    x = y.astype(np.float32)
    k = np.array([[1,-2,1],[-2,4,-2],[1,-2,1]],np.float32)
    residual = cv2.filter2D(x,-1,k)
    hh = cv2.filter2D(x,-1,np.array([[1,-1],[-1,1]],np.float32))[1::2,1::2]/2
    sub = cv2.pyrDown(x)
    fine = float(np.median(abs(hh))/MAD_SCALE)
    coarse = float(np.median(abs(cv2.filter2D(sub,-1,k)))/(6*MAD_SCALE))
    b = blocks(x,8)
    e = blocks(energy,8)
    candidates = np.ones(len(b),bool) if valid is None else blocks(valid,8).all(1)
    if candidates.any():
        low = (b.std(1)+np.sqrt(e.mean(1))*32+np.sqrt(e.max(1))*8)
        quiet = candidates & (low<=np.quantile(low[candidates],.25))
        flat = float(np.median(abs(blocks(residual,8)[quiet]))/(6*MAD_SCALE))
    else:
        flat = None
    return dict(hp=float(np.mean(abs(residual))*np.sqrt(np.pi/2)/6),haar=fine,
                patch=flat,noise_lap=float(np.median(abs(lap))*255/(np.sqrt(20)*MAD_SCALE)),
                coarse=coarse,multiscale=fine/(coarse+.5))
