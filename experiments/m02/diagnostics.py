"""Đặc trưng hậu kiểm của các cụm V1. Không sử dụng nhãn để đổi dự đoán."""
import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as m
from .design import FINAL, OLD, OUT


def skeleton(mask: np.ndarray) -> np.ndarray:
    """Hợp phần còn lại sau khi trừ phép mở tại từng mức co của cụm."""
    kernel = cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3))
    x = np.pad(mask.astype("uint8"),1)
    result = np.zeros_like(x)
    while x.any():
        small = cv2.erode(x,kernel)
        result |= x - cv2.dilate(small,kernel)
        x = small
    return result[1:-1,1:-1].astype(bool)


def describe() -> None:
    """Tính trên ảnh khỏe có ứng viên cũ, một hàng mỗi vùng liên thông."""
    cv2.setNumThreads(1)
    data = pd.read_csv(OUT/"paired.csv")
    rows = []
    for r in data[(data.old_pixels>0) & data.label.str.endswith("healthy")].itertuples():
        x = m.read_rgb(m.SOURCE/r.image)
        y = m.rgb_to_gray(x)
        old = m.load_mask(OLD/r.image/"02_disease_candidate_mask.png")
        path = FINAL/"processing"/r.label/r.image_id
        leaf = m.load_mask(path/"02_leaf_mask.png")
        fresh = m.load_mask(path/"02_disease_candidate_mask.png")
        d = cv2.distanceTransform(leaf.astype("uint8"),cv2.DIST_L2,5)
        h,s,v = cv2.split(cv2.cvtColor(x,cv2.COLOR_RGB2HSV))
        gx = cv2.Sobel(y,cv2.CV_32F,1,0)
        gy = cv2.Sobel(y,cv2.CV_32F,0,1)
        n, group = cv2.connectedComponents(old.astype("uint8"))
        for i in range(1,n):
            a = group==i
            ring = cv2.dilate(a.astype("uint8"),np.ones((9,9),np.uint8)).astype(bool) & leaf & ~old
            xx,yy = gx[a],gy[a]
            trace = float((xx**2+yy**2).sum())
            coherence = np.hypot((xx**2-yy**2).sum(),2*(xx*yy).sum())/trace if trace else None
            u = np.linalg.eigvalsh(np.cov(np.array(np.where(a)),bias=True)) if a.sum()>1 else [0,0]
            angle = None
            if ring.any():
                delta = abs(float(np.median(h[a]))-float(np.median(h[ring])))
                angle = 2*min(delta,180-delta)
            rows.append(dict(image_id=r.image_id,region=i,area=int(a.sum()),retained=int(fresh[a].sum()),
                outside=int((~leaf[a]).sum()),rim=int(((d[a]>0)&(d[a]<=3)).sum()),
                eccentricity=np.sqrt(max(0.,1-u[0]/u[1])) if u[1] else None,
                coherence=coherence, skeleton=int(skeleton(a).sum()),hue_gap=angle,
                value_gap=float(np.median(v[a])-float(np.median(v[ring]))) if ring.any() else None,
                saturated=int((v[a]==255).sum()),noise=r.before_flag_noise, jpeg=r.before_flag_jpeg,
                uneven=r.before_flag_uneven))
    a = pd.DataFrame(rows)
    assert a.image_id.nunique()==89 and a.area.sum()==7210
    a.to_csv(OUT/"healthy_regions.csv",index=False,na_rep="NA")
    print(len(a),a[["area","outside","rim","saturated","retained"]].sum())
    print(a[["eccentricity","coherence","skeleton","value_gap","hue_gap"]].median())
    print(a.drop_duplicates("image_id")[["noise","jpeg","uneven"]].sum())


if __name__=="__main__":
    describe()
