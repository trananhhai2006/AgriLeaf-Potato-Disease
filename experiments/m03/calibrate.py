"""Xếp hạng ảnh tham chiếu, giữ quy ước định danh của ngân hàng gốc."""

import pandas as pd


def rank(table: pd.DataFrame) -> pd.DataFrame:
    """Xếp hạng không đọc lớp, loại cả hậu kiểm và nguồn ngoài hiệu chuẩn."""
    a = table[
        (table.split == "calibration")
        & (table.clear == True)
        & ~table.audit
        & (table["mask"] == "provisional")
    ].copy()
    if a.empty:
        raise ValueError("Không có ảnh đủ điều kiện")
    # Đồng trọng số theo thứ hạng, không để đơn vị đo quyết định thứ tự.
    central = ["mean", "std", "saturation"]
    score = (a[central] - a[central].median()).abs().rank(pct=True)
    a["rank_score"] = (
        score.sum(axis=1) + a[["stable", "clip", "noise"]].rank(pct=True).sum(axis=1)
    ) / 6
    return a.sort_values(["rank_score", "image_id"])
