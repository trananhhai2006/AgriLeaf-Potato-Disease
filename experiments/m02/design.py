"""Ghép nguồn, kiểm tra tham khảo và chia nhóm trước khi chọn phương pháp."""
from hashlib import sha256
from pathlib import Path
import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as m

ROOT = m.ROOT
OUT = ROOT / "outputs/research/m02"
OLD = OUT / "v1"
FINAL = ROOT / "outputs/m02"


def pair(name: str, y: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Tương quan trong lõi lá và lợi thế căn chỉnh so với dịch hai điểm."""
    p = Path(name)
    ref = m.rgb_to_gray(m.read_rgb(m.SOURCE.parent / "segmented" / p.parent /
                                  (p.stem + "_final_masked.jpg")))
    if ref.shape != y.shape:
        raise ValueError(name)
    mask = cv2.medianBlur(ref, 3) > 20
    core = cv2.erode(mask.astype("uint8"), np.ones((7, 7), np.uint8)).astype(bool)
    core[:2] = core[-2:] = core[:, :2] = core[:, -2:] = False
    if core.sum() < 2:
        return mask, 0., 0.
    def corr(image: np.ndarray) -> float:
        x, z = image[core].astype(float), ref[core].astype(float)
        x -= x.mean()
        z -= z.mean()
        norm = np.sqrt((x*x).sum() * (z*z).sum())
        return float((x*z).sum()/norm) if norm else 0.
    score = corr(y)
    gap = score - max(corr(np.roll(y, d, axis)) for d in (-2, 2) for axis in (0, 1)) if score >= .89 else 0.
    return mask, score, gap


def group_split(ids: list[str], hashes: list[int], held: list[bool]) -> tuple[list, list]:
    """Hợp nhất cả chuỗi ảnh gần trùng. Ưu tiên tập giữ riêng của M1."""
    parent = list(range(len(ids)))
    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edges = []
    for i, a in enumerate(hashes):
        for j in range(i):
            d = (a ^ hashes[j]).bit_count()
            if d <= 4:
                parent[find(i)] = find(j)
                edges.append((ids[i], ids[j], d))
    groups = {}
    for i in range(len(ids)):
        groups.setdefault(find(i), []).append(i)
    split = [None] * len(ids)
    for group in groups.values():
        key = min(ids[j] for j in group)
        val = int(sha256(("m02/" + key).encode()).hexdigest(), 16) % 5 == 0
        stage = "held" if any(held[j] for j in group) else ("validation" if val else "calibration")
        for j in group:
            split[j] = stage
    return split, edges


def audit() -> None:
    """Không xem điểm của bộ phân vùng trên phần giữ riêng."""
    cv2.setNumThreads(1)
    OUT.mkdir(exist_ok=True, parents=True)
    old = OLD if OLD.is_dir() else FINAL
    df = pd.read_csv(old / "roi_statistics.csv")
    assert df.image.is_unique and len(df) == 2152
    assert set(df.image) == {f.relative_to(m.SOURCE).as_posix() for f in m.image_paths()}
    df["image_id"] = df.image.map(m.image_id)
    assert df.image_id.is_unique
    hashes, digests, pairs = [], [], []
    for row in df.itertuples():
        path = m.SOURCE / row.image
        assert (m.SOURCE.parent / "grayscale" / row.image).is_file()
        rgb = m.read_rgb(path)
        y = m.rgb_to_gray(rgb)
        _, corr, gap = pair(row.image, y)
        pairs.append((corr, gap))
        dct = cv2.dct(cv2.resize(y, (32, 32), interpolation=cv2.INTER_AREA).astype("float32"))[:8, :8]
        hashes.append(int.from_bytes(np.packbits(dct > np.median(dct)).tobytes(), "big"))
        digests.append(sha256(rgb.tobytes()).hexdigest())
    df["corr"], df["alignment_gap"] = zip(*pairs)
    df["reference"] = df.ref_valid & (df["corr"] >= .90) & (df.alignment_gap > 0)
    df["rgb_sha256"] = digests
    df["split"], edges = group_split(df.image_id.tolist(), hashes, (~df.calibration).tolist())
    assert df.groupby("rgb_sha256").split.nunique().max() == 1
    df["handoff"] = df.image_id.isin(pd.read_csv(m.OUTPUT / "assessment/m02_handoff.csv").image_id)
    assert df.handoff.sum() == 116
    df.to_csv(OUT / "sources.csv", index=False, encoding="utf-8-sig", na_rep="NA")
    pd.DataFrame(edges, columns=["a", "b", "distance"]).to_csv(OUT / "near_duplicates.csv", index=False)
    print(df.groupby("split").agg({"image":"size","reference":"sum","ref_valid":"sum","handoff":"sum"}))
    print("exact", df.rgb_sha256.duplicated().sum(), "near", len(edges))


if __name__ == "__main__":
    audit()
