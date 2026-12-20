"""Chốt một lần sau khi chọn trên hiệu chuẩn và kiểm tra trên xác thực."""
import json

from modules.m02_core.config import PATH, digest
from .design import OUT
from .lesion_study import PROTOCOL


def freeze() -> None:
    """Cấm thay đổi cấu hình đã lưu khi tái lập."""
    cfg = json.loads((OUT/"optical_choice.json").read_text())
    cfg.update(lesion=PROTOCOL, fallback=True)
    # Giới hạn an toàn bổ sung 0,5 điểm phần trăm số mẫu kênh bị cắt.
    cfg["max_change"]["clip_gain"] = min(.005, cfg["max_change"]["clip_gain"])
    result = dict(parameters=cfg, sha256=digest(cfg))
    if PATH.exists():
        if json.loads(PATH.read_text()) != result:
            raise RuntimeError("Khác cấu hình đã khóa")
    else:
        PATH.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    print(result["sha256"])


if __name__ == "__main__":
    freeze()
