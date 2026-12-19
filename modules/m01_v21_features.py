"""Đặc trưng dùng chung cho phép đo trực tuyến và thí nghiệm, không nhận nhãn bệnh."""
from __future__ import annotations

from functools import cached_property

import cv2
import numpy as np

from . import m01_quality as v1
from . import m01_quality_metrics as q
from . import m01_quality_v2 as v2
from . import m01_v21_noise as noise
from . import m01_v21_illumination as light
from .m02_point_piecewise import Image, Mask, check_image

GROUPS = ("band","impulse","gaussian","edge","scene","field","reference","spatial")


def reblur(x: np.ndarray, energy: np.ndarray, lap: np.ndarray, sigma: float) -> dict:
    """Năng lượng sau làm trơn, hiệu chỉnh nhiễu trắng và bề rộng biên tương đương."""
    def power(a: np.ndarray) -> np.ndarray:
        u = cv2.Sobel(a,-1,1,0)
        v = cv2.Sobel(a,-1,0,1)
        return u*u+v*v
    smooth = cv2.GaussianBlur(x,(5,5),.9)
    e1 = power(smooth)
    e2 = power(cv2.GaussianBlur(x,(11,11),1.8))
    t,t1,t2 = (cv2.mean(a)[0] for a in (energy,e1,e2))
    corrected = max(0.,t-24*sigma**2)
    signal = max(float(x.var())-sigma**2,1/255**2)
    top = e1 >= np.quantile(e1[::3,::3],.90)
    width = cv2.dilate(smooth,np.ones((7,7),np.uint8))-cv2.erode(smooth,np.ones((7,7),np.uint8))
    strength = np.sqrt(e1[top])
    return dict(correct_t=corrected/signal, correct_l=max(0.,float(lap.var())-20*sigma**2)/signal,
                ratio1=t1/(t+.000001),ratio2=t2/(t1+.000001),smooth_t=t1/signal,
                denoise_t=float(power(cv2.medianBlur(x,3)).mean())/signal,
                edge_width=float(np.median(8*width[top]/(strength+.001))),
                edge_strength=float(strength.mean()),
                consistency=float(np.mean(e2[top]>.5*e1[top])),
                ringing=float(np.mean(abs(lap[top]))))


class Frame:
    """Bộ nhớ đệm chỉ tồn tại trong lần đánh giá một ảnh."""
    def __init__(self, rgb: Image, leaf: Mask | None = None, trusted: bool = True):
        check_image(rgb,rgb=True)
        if min(rgb.shape[:2])<8:
            raise ValueError("Ảnh cần ít nhất 8 × 8 cho phép đo khối")
        self.rgb = rgb
        self.y = v1.rgb_to_gray(rgb)
        self.x = self.y.astype(np.float32)/255
        if leaf is not None:
            q.validate_mask(leaf,self.y.shape)
        self.status = v2.leaf_status(leaf)
        if not trusted and leaf is not None:
            self.status = "uncertain"
        self.m = leaf if self.status=="provisional" else None
        self.valid = q.support(self.m) if self.m is not None else None
        self.done = set()
        self.hist = v1.histogram(self.y)
        self.d = self.core()

    @cached_property
    def parts(self) -> tuple:
        """Một lần tính toán đạo hàm dùng chung cho mọi nhánh."""
        return q.derivatives(self.y/255.)

    @cached_property
    def energy(self) -> np.ndarray:
        """Tổng bình phương hai đáp ứng Sobel."""
        _,u,v = self.parts
        return u*u+v*v

    @cached_property
    def colors(self) -> tuple:
        """Chỉ chuyển màu khi cần đo cảnh hoặc vùng."""
        return (cv2.cvtColor(self.rgb,cv2.COLOR_RGB2LAB),cv2.cvtColor(self.rgb,cv2.COLOR_RGB2HSV))

    def core(self) -> dict:
        """Giữ miền và thứ tự tính toán của M1 V1, dùng lại biểu đồ cho cực trị."""
        y = self.y
        hist = self.hist
        p = hist[hist>0]/y.size
        x = y/255.
        mu = float(x.sum()/x.size)
        var = max(0.,float((x*x).sum()/x.size-mu**2))
        u,v = v1.gradients(x)
        g = float(np.sqrt(u*u+v*v).mean())
        lap = float(self.parts[0].var())
        ten = float(self.energy.mean())
        sd = np.sqrt(var) if y.min()!=y.max() else 0.
        s = max(sd,1/255)
        return dict(mean=mu,variance=var,entropy=float(-(p*np.log2(p)).sum()),sharpness=g,
                    rms=float(sd),lap=lap,ten=ten,g_norm=g/s,lap_norm=lap/s**2,
                    ten_norm=ten/s**2,black=float(hist[0]/y.size), white=float(hist[255]/y.size),
                    shadow=float(hist[:6].sum()/y.size),highlight=float(hist[250:].sum()/y.size))

    def add(self, group: str) -> None:
        """Tính mỗi nhóm đúng một lần."""
        if group in self.done:
            return
        if group not in GROUPS:
            raise ValueError("Nhóm đặc trưng không hợp lệ")
        y,x,d = self.y,self.x,self.d
        if group=="band":
            d.update(noise.band(y))
        elif group=="impulse":
            d.update(noise.impulse(y,self.valid,full=getattr(self,"comparison",True)))
        elif group=="gaussian":
            d.update(noise.gaussian(y,self.parts[0],self.energy,self.valid))
        elif group=="edge":
            self.add("band")
            d.update(reblur(x,self.energy,self.parts[0],d["dct_noise"]/255))
        elif group in ("scene","field"):
            d.update(light.describe(x,self.rgb,self.m,*(self.colors if group=="field" else (None,None)),group=="field"))
            self.done.add("scene")
            boundary,interior = [],[]
            for a in (x,x.T):
                gradient = abs(np.diff(a,axis=1))
                line = np.arange(1,a.shape[1])%8==0
                if line.any():
                    boundary.append(gradient[:,line])
                    interior.append(gradient[:,~line])
            d["jpeg_grid"] = (float(np.concatenate([a.ravel() for a in boundary]).mean() -
                                    np.concatenate([a.ravel() for a in interior]).mean())
                              if boundary else None)
        elif group=="spatial":
            d.update(light.spatial(y,self.m))
        elif group=="reference":
            residual = self.parts[0]/np.sqrt(20)
            hh = q.haar_noise(y/255.,np.ones(y.shape,bool))
            med = cv2.medianBlur(y,3)
            d.update(noise_hp=float(residual.std()),noise_mad=q.mad(residual)/q.MAD_SCALE,
                     noise_flat=q.mad(residual[self.energy<=np.quantile(self.energy,.25)])/q.MAD_SCALE,
                     noise_haar=hh,impulse=float((((y==0)|(y==255))&(cv2.absdiff(y,med)>63)).mean()),
                     illumination=light.spread(cv2.blur(y/255.,(65,65))))
            b = noise.blocks(y,32)
            if len(b):
                if self.m is None:
                    means = b.mean(1)
                else:
                    mask = noise.blocks(self.m,32)
                    n = mask.sum(1)
                    means = (b*mask).sum(1)[n>=256]/n[n>=256]
                d["local_brightness_spread"] = float(np.ptp(np.percentile(means,[10,90]))/255) if len(means)>1 else None
            else:
                d["local_brightness_spread"] = None
        self.done.add(group)

    def study(self) -> dict:
        """Đo đủ ứng viên để hiệu chuẩn, chưa sinh ảnh hoặc lưu trữ."""
        for group in ("band","impulse","gaussian","edge","field","reference"):
            self.add(group)
        return self.d

    def maps(self) -> dict:
        """Bản đồ cục bộ, có thể dùng toàn khung khi thiếu mặt nạ."""
        return q.maps(self.y,self.m,min(32,*self.y.shape))
