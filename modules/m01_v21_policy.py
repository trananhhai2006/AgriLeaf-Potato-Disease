"""Điều phối có điều kiện. Không thay ảnh, gọi bộ lọc hoặc thay thứ tự đề cương."""
from __future__ import annotations
from .m01_quality_policy import RULES


def recommend(flags: dict, reasons: list[str]) -> dict:
    """Bảo vệ ca hỗn hợp, giữ cả cờ chưa đo dưới dạng None."""
    if set(flags)-RULES.keys() or any(v is not None and type(v)!=bool for v in flags.values()):
        raise ValueError("Sai kiểu cờ")
    if flags.get("dark") and flags.get("bright"):
        raise ValueError("Phơi sáng mâu thuẫn")
    noise = flags.get("impulse") or flags.get("noise")
    blur = flags.get("blur") or flags.get("severe_blur")
    issues = [k for k in RULES if flags.get(k) and k!="keep"]
    notes = list(reasons)
    steps = []

    def add(key: str, target: str, action: str, why: str, accept: str) -> None:
        steps.append(dict(order=len(steps)+1,issue=key,target=target,action=action,
                          reason=why,acceptance=accept,executed=False))

    if noise and blur:
        notes.append("Nhiễu có thể che mất nét. Không đề nghị làm nét trước khi kiểm tra lại.")
    if noise and flags.get("dark"):
        notes.append("Gamma có thể khuếch đại nhiễu. So sánh thứ tự xử lý trong thử nghiệm riêng.")
    if notes:
        add("uncertain","Review","Xem ảnh nguồn và kiểm tra thêm"," ".join(notes),
            "Chỉ thử hiệu chỉnh khi còn đủ chi tiết và không tăng nhiễu")
    for key in issues:
        if key=="blur" and (flags.get("severe_blur") or noise):
            continue
        if key=="mask":
            add(key,"M2","Rà lại mặt nạ","Vùng lá không đủ tin cậy",
                "Kiểm tra đường bao trước khi dùng chỉ số trong lá")
        elif key=="noise":
            add(key,"M4","Kiểm tra nhiễu Gaussian trên vùng phẳng",
                "Các dấu hiệu cao tần vượt mốc đã khóa","Giảm hạt mà vẫn giữ gân và đốm")
        elif key=="impulse":
            add(key,"M4","Thử lọc trung vị trên bản sao","Có các cực trị bất thường",
                "Giảm xung, kiểm tra từng đốm nhỏ")
        elif key=="blur":
            add(key,"M6","Thử làm nét có kiểm soát","Có bằng chứng thiếu nét",
                "Không tăng quầng sáng, nhiễu hoặc tạo gân giả")
        elif key in ("jpeg","uneven","color"):
            target,action,_,accept = RULES[key]
            add(key,target,action,"Điểm sàng lọc vượt ngưỡng hiệu chuẩn",accept)
        else:
            add(key,*RULES[key])
    if not steps:
        add("keep",*RULES["keep"])
    return dict(recommendations=steps,review_required=bool(flags.get("mask") or
                any(s["target"]=="Review" for s in steps)),
                uncertainty=dict(reasons=notes,unmeasured=[k for k,v in flags.items() if v is None],
                                 status="Uncertain" if notes or issues else "Screening only"),
                fallback="Giữ nguyên ảnh gốc khi chưa đạt điều kiện chấp nhận")
