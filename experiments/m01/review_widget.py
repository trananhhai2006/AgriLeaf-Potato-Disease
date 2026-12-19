"""Công cụ chấm mù trong một nhân Jupyter riêng."""
def show() -> None:
    """Hiển thị ảnh và nhãn đã nhập, không tải dự đoán hoặc hiện tên lớp."""
    from pathlib import Path
    import csv, io
    from PIL import Image
    import ipywidgets as w
    from IPython.display import display
    goc=next(d for d in [Path.cwd(),*Path.cwd().parents] if (d/"modules/m01_quality.py").exists())
    from experiments.m01 import review as phieu
    thu_muc=goc/"outputs/research/m01/v2"
    tep=goc/"outputs/m01/assessment/manual_quality_labels.csv"
    tep.parent.mkdir(parents=True, exist_ok=True)
    if not tep.exists():
        with tep.open("xb") as dest:
            dest.write((thu_muc/tep.name).read_bytes())
    with (thu_muc/"manual_review_manifest.csv").open(encoding="utf-8-sig") as f:
        lien_ket={r["image_id"]:r["image"] for r in csv.DictReader(f)}
    ds,phien=phieu.load(tep)
    assert len(ds)==len(lien_ket)==260 and set(lien_ket)=={r["image_id"] for r in ds}
    print("Số ảnh trong phiếu",len(ds))
    chon=w.BoundedIntText(min=1,max=len(ds),value=1,description="Số thứ tự")
    ten=w.HTML()
    anh=w.Image(format="png")
    phong=w.Image(format="png")
    nguoi=w.Text(description="Mã chấm")
    tin=w.Dropdown(options=["","Thấp","Vừa","Cao"],description="Tin cậy")
    ghi=w.Textarea(description="Ghi chú",layout=w.Layout(width="650px"))
    nut={k:w.Dropdown(options=["",*phieu.LABELS],description=t,style={"description_width":"145px"},
                       layout=w.Layout(width="390px")) for k,t in zip(phieu.FIELDS,
               ["Mờ","Nhiễu","Phơi sáng","Tương phản","Độ đều ánh sáng","Bão hòa mất chi tiết","Chất lượng chung"])}
    luu=w.Button(description="Lưu phiếu này",button_style="success")
    truoc=w.Button(description="Ảnh trước")
    sau=w.Button(description="Ảnh sau")
    bao=w.HTML()
    def png(im):
        buf=io.BytesIO()
        im.save(buf,format="PNG")
        return buf.getvalue()
    def doc_sang(change=None):
        r=ds[chon.value-1]
        ma=r["image_id"]
        ten.value="Mã ảnh "+ma
        try:
            with Image.open(goc/"data/raw/color"/lien_ket[ma]) as im:
                x=im.convert("RGB")
                x.info.clear()
                anh.value=png(x)
                phong.value=png(x.resize((512,512),Image.Resampling.NEAREST))
        except OSError:
            anh.value=phong.value=b""
            bao.value="Không mở được ảnh. Dừng chấm mã này."
            luu.disabled=True
            return
        luu.disabled=False
        for k,b in nut.items():
            b.value=r[k]
        tin.value=r["confidence"]
        nguoi.value=r["reviewer"] or nguoi.value
        ghi.value=r["notes"]
        bao.value="Phiếu đã lưu" if r["overall_quality"] else "Chưa chấm"
    def ghi_lai(b):
        nonlocal phien
        r=dict(image_id=ds[chon.value-1]["image_id"],reviewer=nguoi.value.strip(),
               confidence=tin.value,notes=ghi.value,**{k:n.value for k,n in nut.items()})
        try:
            phien=phieu.save(tep,phien,r)
        except ValueError as e:
            bao.value=str(e)
            return
        ds[chon.value-1]=r
        bao.value="Đã lưu "+r["image_id"]
    chon.observe(doc_sang,names="value")
    truoc.on_click(lambda b:setattr(chon,"value",max(1,chon.value-1)))
    sau.on_click(lambda b:setattr(chon,"value",min(len(ds),chon.value+1)))
    luu.on_click(ghi_lai)
    doc_sang()
    display(w.VBox([w.HBox([truoc,chon,sau]),ten,w.HBox([anh,phong]),*nut.values(),w.HBox([nguoi,tin]),ghi,luu,bao]))
    chon.value=2
    assert len(anh.value)>0 and len(phong.value)>0 and ds[1]["image_id"] in ten.value
    chon.value=1
    assert ds[0]["image_id"] in ten.value and phieu.load(tep)[1]==phien
    print("Đã kiểm tra điều hướng. Không ghi nhãn.")
