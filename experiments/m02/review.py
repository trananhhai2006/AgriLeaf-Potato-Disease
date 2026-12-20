"""Chọn mẫu có chủ đích, xuất mã ẩn và bảng so sánh riêng cho kỹ sư."""
from hashlib import sha256

import pandas as pd
from PIL import Image, ImageDraw

from modules import m01_quality as m
from modules.m02_core.config import settings
from .design import OUT, OLD, FINAL


def review() -> None:
    """Phần gán nhãn chỉ có ảnh nguồn. Không chép kết quả vào trường người đánh giá."""
    masks = pd.read_csv(FINAL/"leaf_mask_evaluation.csv")
    q = pd.read_csv(FINAL/"quality_comparison.csv")
    stats = pd.read_csv(FINAL/"lesion_candidate_statistics.csv")
    keys = ["image_id","label","image","split"]
    data = masks.merge(q, on=keys, suffixes=("","_gamma"), validate="1:1")
    data = data.merge(stats, on=keys, validate="1:1").copy()
    cfg = settings()
    data["extreme"] = (data.area < .1) | (data.area == 1)
    data["sensitive"] = (data.delta>cfg["delta_limit"]) | data.delta.isna()
    data["dispute"] = data.new_difference > cfg["ref_limit"]
    data["comparable"] = data.extreme | data.sensitive | data.dispute
    data["review_with_reference"] = data.review | data.dispute
    data.to_csv(OUT/"paired.csv",index=False,na_rep="NA")
    # Rà soát độc lập sau tính toán, không dùng lớp để điều khiển.
    data["lost_all"] = (data.old_pixels > 0) & (data.lesion_pixels == 0)
    cols = ["image_id","image","review","dispute","lost_all","old_pixels",
            "lesion_pixels","lost","added","handoff","sensitive"]
    data.loc[data.review_with_reference | data.lost_all, cols].to_csv(
        FINAL/"m03_audit.csv",index=False)
    strata = [data.uncertain, data.handoff, data.before_flag_dark,data.before_flag_bright,
              data.before_flag_uneven, data.lesion_pixels.between(1,80),data.lesion_pixels>6000,
              data.dispute, (data.old_area<.1)|(data.old_area==1)]
    samples = [data[g].sample(n=min(g.sum(),10),random_state=45602) for g in strata]
    samples += [g.sample(n=20,random_state=45602) for _,g in data.groupby("label")]
    cases = pd.concat(samples).drop_duplicates("image_id")
    rest = data[~data.image_id.isin(cases.image_id)].sample(n=150-len(cases),random_state=45602)
    cases = pd.concat([cases,rest]).sample(frac=1,random_state=45602)
    cases = cases[["image_id","image","label","split"]].copy()
    cases["code"] = cases.image_id.map(lambda uid:sha256(("blind-m2/"+uid).encode()).hexdigest()[:12])
    assert cases.code.nunique()==150
    cases.to_csv(OUT/"annotation_manifest.csv",index=False)
    form = OUT/"annotation_status.csv"
    if not form.exists():
        cases[["code"]].assign(reviewer="",mask="",confidence="",notes="").to_csv(form,index=False)
    assert set(pd.read_csv(form).code)==set(cases.code)
    blind = OUT/"blind"
    blind.mkdir(exist_ok=True)
    for row in cases.itertuples():
        path = blind/(row.code+".png")
        if not path.exists():
            Image.fromarray(m.read_rgb(m.SOURCE/row.image)).save(path)
    show = data[data.handoff | data.unreliable | data.dispute].copy()
    show["rank"] = ((show.old_area<.1)|(show.old_area==1)).astype(int)
    show = show.sort_values(["rank","change"],ascending=False)
    # Các bảng ảnh dành riêng cho kỹ sư, không đưa cho người gán nhãn.
    for i in range(0,len(show),8):
        page = Image.new("RGB",(900,8*172),"#ffffff")
        draw = ImageDraw.Draw(page)
        for j,r in enumerate(show.iloc[i:i+8].itertuples()):
            path = FINAL/"processing"/r.label/r.image_id
            old = OLD/r.image
            images = [m.SOURCE/r.image,old/"02_leaf_mask.png",path/"02_leaf_mask.png",
                      old/"02_overlay.png",path/"02_overlay.png"]
            for k,p in enumerate(images):
                with Image.open(p) as im:
                    page.paste(im.convert("RGB").resize((152,152)),(k*154,j*172))
            draw.text((0,j*172+153),f"{r.image_id}    original / V1 / V2 / overlay V1 / overlay V2",fill="black")
            draw.text((775,j*172+60),f"{r.old_area:.3f} -> {r.area:.3f}\ncheck={r.unreliable}",fill="black")
        page.save(OUT/f"review_{i//8:02d}.jpg",quality=92)
    print(data.groupby("handoff")[["extreme","sensitive","dispute","comparable","unreliable"]].sum())
    print(cases.label.value_counts())


if __name__=="__main__":
    review()
