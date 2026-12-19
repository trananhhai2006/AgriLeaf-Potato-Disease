"""Đối chứng chiếu sáng bổ sung trên cùng mã và trường ngẫu nhiên."""
import sys
import cv2
import pandas as pd

from . import m01_v21_data as data
from .m01_v21_data import v1,v2,prior,save
from .m01_v21_illumination import spatial


def enrich(stage: str) -> None:
    """Bổ sung độ dốc trong các vùng thuần nhất, không sửa bảng gốc."""
    plan = data.design()
    if stage=="hold":
        from .m01_v21_calibration import locked
        if plan!=locked()["design"]:
            raise ValueError("Sai thiết kế")
    elif stage!="fit":
        raise ValueError("Sai tập")
    cv2.setNumThreads(1)
    base = data.sources().set_index("image_id")
    rows = []
    for mode in ("","previous_"):
        for uid in plan[mode+stage]:
            row = base.loc[uid]
            rgb = v1.read_rgb(v1.SOURCE/row.image)
            m = v2.load_mask(v2.SECOND/row.image/"02_leaf_mask.png") if row.mask_confidence=="provisional" else None
            for kind in (prior.LEVELS if mode else data.RECIPES):
                for level in (1,2,3):
                    z = prior.degrade(rgb,kind,level,uid) if mode else data.variant(rgb,uid,kind,level)
                    rows.append(dict(image_id=uid,kind=kind,level=level,**spatial(v1.rgb_to_gray(z),m)))
    save(f"spatial_{stage}.csv",pd.DataFrame(rows))


if __name__=="__main__":
    enrich(sys.argv[1])
