"""Phân cụm, cắt đồ thị và đường phân thủy để đối chứng, không cho nhãn bệnh vào thuật toán."""
import cv2
import numpy as np

from modules._image import Image, Mask, check_image
from modules.m02_core.leaf import border
from modules.m02_core.point_operations import clean, _check_mask


def cluster(data: np.ndarray, k: int, sample: int = 2048, seed: int = 45602) -> tuple:
    """Lloyd với tâm đầu ngẫu nhiên và các tâm tiếp theo xa nhất, trả cả tâm và nhãn."""
    if (not isinstance(data, np.ndarray) or data.ndim != 2 or not data.shape[1]
            or not np.isfinite(data).all() or type(k) is not int or type(sample) is not int
            or not 2 <= k <= min(len(data), sample)):
        raise ValueError("Cần ma trận hữu hạn và số cụm hợp lệ")
    x = np.ascontiguousarray(data, dtype=np.float32)
    rng = np.random.default_rng(seed)
    a = x[rng.choice(len(x), sample, replace=False)] if len(x) > sample else x
    centers = [a[rng.integers(len(a))]]
    dist = np.full(len(a), np.inf)
    for _ in range(k-1):
        dist = np.minimum(dist, ((a-centers[-1])**2).sum(axis=1))
        centers.append(a[dist.argmax()])
    centers = np.array(centers)
    for _ in range(20):
        group = ((a[:, None]-centers)**2).sum(axis=2).argmin(axis=1)
        new = np.array([a[group == i].mean(0) if (group == i).any() else centers[i] for i in range(k)])
        change = np.max(np.abs(new-centers))
        centers = new
        if change < 1e-4:
            break
    # Chỉ số của tâm gần nhất trên toàn bộ điểm, giới hạn mảng tạm.
    _, labels = cv2.batchDistance(x, centers, cv2.CV_32F, normType=cv2.NORM_L2SQR, K=1)
    return labels.ravel(), centers


def grouped_leaf(rgb: Image, space: str, k: int, sample: int = 2048) -> Mask:
    """Chọn cụm có mật độ trong khung cao hơn trên vành ngoài."""
    check_image(rgb, rgb=True)
    h, w = rgb.shape[:2]
    if space == "rgb":
        x = rgb.astype("float32")
    elif space == "hsv":
        hue, sat, val = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype("float32"))
        x = np.dstack([sat*np.cos(hue*np.pi/90), sat*np.sin(hue*np.pi/90), val*.45])
    elif space in ("lab", "xy"):
        x = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype("float32")
        x[:, :, 0] *= .25
        if space == "xy":
            i, j = np.indices((h, w))
            x = np.dstack([x, 20*i/h, 20*j/w])
    else:
        raise ValueError(space)
    g, _ = cluster(x.reshape(h*w, -1), k, sample)
    labels = g.reshape(h, w)
    b = labels[border((h, w))]
    inside = np.bincount(g, minlength=k)/g.size > np.bincount(b, minlength=k)/b.size
    return clean(inside[labels], 5, largest=True)


def grab(rgb: Image, seed: Mask) -> Mask:
    """Vùng chắc chắn ở xa đường bao, dải quanh biên cho phép đổi lớp."""
    check_image(rgb, rgb=True)
    _check_mask(seed)
    if seed.shape != rgb.shape[:2]:
        raise ValueError("Sai hình học")
    k = np.ones((13, 13), np.uint8)
    sure = cv2.erode(seed.astype("uint8"), k).astype(bool)
    out = ~cv2.dilate(seed.astype("uint8"), k).astype(bool)
    if not (sure.any() and out.any()):
        return seed.copy()
    labels = np.where(seed, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype("uint8")
    labels[sure], labels[out] = cv2.GC_FGD, cv2.GC_BGD
    cv2.setRNGSeed(45602)
    cv2.grabCut(rgb, labels, None, None, None, 2, cv2.GC_INIT_WITH_MASK)
    return clean((labels % 2) == 1, 3, largest=True)


def watershed(rgb: Image, candidate: Mask) -> np.ndarray:
    """Tách các lõi bằng khoảng cách tới nền, chỉ giữ nhãn trong ứng viên."""
    check_image(rgb, rgb=True)
    _check_mask(candidate)
    if candidate.shape != rgb.shape[:2]:
        raise ValueError("Kích thước không khớp")
    d = cv2.distanceTransform(candidate.astype("uint8"), cv2.DIST_L2, 5)
    _, markers = cv2.connectedComponents((d > .4*d.max()).astype("uint8"))
    markers += 1
    markers[candidate & (markers == 1)] = 0
    cv2.watershed(rgb, markers)
    return np.where(candidate & (markers > 1), markers-1, 0)
