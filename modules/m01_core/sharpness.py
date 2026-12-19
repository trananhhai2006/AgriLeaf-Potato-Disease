"""Bằng chứng đa tỷ lệ, đối chiếu bộ dò mờ tham chiếu E."""
import cv2
import numpy as np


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


def reference_score(d: dict, p: dict) -> float:
    """Quy tắc E, dự phòng dùng tín hiệu thô khi phương sai gần 0."""
    keys = ("g_norm","lap_norm","ten_norm") if d["rms"]>=1/255 else ("sharpness","lap","ten")
    s = p["stats"]
    return float(np.median([(s[k]["median"]-d[k])*.67448975/s[k]["mad"] for k in keys]))


def detect_blur_reference(score: float, previous: dict) -> bool:
    """Quy tắc E dùng dấu lớn hơn nghiêm ngặt của bộ tham chiếu."""
    return bool(score > previous["cuts"]["E"])


def evaluate_blur_disagreement(primary: bool, reference: bool) -> str | None:
    """Bất đồng chỉ yêu cầu kiểm tra, không ghi đè quyết định chính."""
    if primary != reference:
        return "Hai phép đo mờ bất đồng, kiểm tra nhiễu và chi tiết gân"
    return None
