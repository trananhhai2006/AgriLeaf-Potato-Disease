"""Điều phối có điều kiện. Không thay ảnh, gọi bộ lọc hoặc thay thứ tự đề cương."""
from __future__ import annotations

# Thứ tự bảo vệ dữ liệu trước khi đề xuất tăng cường.
RULES = {
    "mask": ("Review", "Kiểm tra đường bao", "Mặt nạ thiếu, cực đoan hoặc nhạy với dịch biên",
             "Xác nhận vùng lá trước khi diễn giải chỉ số trong lá"),
    "severe_blur": ("Review", "Xem ảnh gốc, cân nhắc chụp lại", "Đuôi thiếu nét nghiêm trọng",
                    "Người đánh giá xác nhận còn đủ chi tiết"),
    "clipping": ("Review", "Kiểm tra mất chi tiết", "Tỷ lệ mức cực trị vượt mốc hiệu chuẩn",
                 "Phân biệt nền, bóng, điểm phản sáng và vùng mất chi tiết"),
    "color": ("Review", "Đối chiếu vật chuẩn nếu có", "Sắc độ Lab hoặc độ bão hòa ngoại lệ",
              "Không tự cân bằng trắng khi thiếu vật chuẩn"),
    "jpeg": ("Review", "Kiểm tra bản ít nén", "Bước nhảy biên khối 8 × 8 cao",
             "So sánh với ảnh trước nén nếu có"),
    "low_entropy": ("Review", "Kiểm tra phân bố mức", "Lượng thông tin thấp theo M1",
                    "Kiểm tra chi tiết thật trên phiến lá"),
    "dark": ("M2", "Thử Gamma < 1", "Độ sáng dưới ngưỡng M1",
             "Gần đích hơn, không sinh cờ mới hoặc tăng mất chi tiết sáng"),
    "bright": ("M2", "Thử Gamma > 1", "Độ sáng trên ngưỡng M1",
               "Gần đích hơn, không làm bệt vùng tối"),
    "low_contrast": ("M2/M3", "Thử kéo giãn hoặc cân bằng cục bộ có giới hạn",
                     "Phương sai thấp theo M1", "Tăng tương phản trong lá, kiểm tra hai đuôi"),
    "uneven": ("M3", "So sánh xử lý histogram cục bộ", "Chênh lệch sáng tần số thấp cao",
               "Giảm chênh sáng mà không xóa màu đốm"),
    "impulse": ("M4", "Thử lọc trung vị", "Điểm cực trị lệch lớn so với trung vị lân cận",
                "Giảm xung mà vẫn giữ đốm nhỏ"),
    "noise": ("M4", "Kiểm tra nhiễu Gaussian trước khi thử lọc Gaussian",
              "Phần dư vùng ít biến thiên và Haar cùng cao",
              "Giảm phần dư mà không mất gân và chi tiết bệnh"),
    "periodic": ("M5", "Phân tích miền tần số", "Có bằng chứng tuần hoàn bổ sung từ người dùng",
                 "Tìm đỉnh đối xứng, tránh triệt kết cấu tự nhiên"),
    "blur": ("M6", "Thử làm nét có kiểm soát", "Chỉ số thiếu nét vượt ngưỡng",
             "Gân rõ hơn, không tạo viền giả hoặc khuếch đại nhiễu"),
    "keep": ("Keep", "Giữ nguyên", "Không có chỉ báo vượt ngưỡng đã áp dụng",
             "Giữ ảnh nguồn và theo dõi nếu điều kiện chụp thay đổi"),
}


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
