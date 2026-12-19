"""Chạy từng sổ bằng nhân mới, chỉ lưu bản có ảnh và trạng thái tương tác ở máy cục bộ."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys
import time

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/m01_v2"


async def run(path: Path) -> tuple[int, float]:
    """Xác minh sổ dùng để phân phối, thực thi độc lập và kiểm tra thứ tự."""
    raw = path.read_text(encoding="utf8")
    if any(token in raw for token in ("image/png", "image/jpeg", "base64,", "<img",
                                      "application/vnd.jupyter", '"attachments":')):
        raise ValueError(f"Sổ chứa dữ liệu nhúng cần loại bỏ trước khi chia sẻ {path}")
    book = nbformat.reads(raw, as_version=4)
    nbformat.validate(book)
    for i, cell in enumerate(book.cells):
        if cell.cell_type == "code":
            if not i or book.cells[i-1].cell_type != "markdown":
                raise ValueError(f"Thiếu giải thích trước ô {i}")
            cell.outputs = []
            cell.execution_count = None
    start = time.perf_counter()
    client = NotebookClient(book, timeout=120, kernel_name="agrileaf", allow_errors=False,
                            resources={"metadata": {"path": str(path.parent)}})
    await client.async_execute()
    elapsed = time.perf_counter() - start
    cells = [cell for cell in book.cells if cell.cell_type == "code"]
    if not cells or [cell.execution_count for cell in cells] != list(range(1, len(cells)+1)):
        raise RuntimeError(f"Sổ chưa chạy đủ {path}")
    if any(out.output_type == "error" for cell in cells for out in cell.outputs):
        raise RuntimeError(f"Có lỗi ở đầu ra {path}")
    nbformat.validate(book)
    nbformat.write(book, OUT / path.name)
    return len(cells), round(elapsed, 3)


async def main() -> None:
    """Mỗi sổ chạy từ nhân riêng, chỉ công bố thời gian khi cả ba thành công."""
    log = {}
    for topic in ("advanced_quality", "manual_review", "quality_evaluation"):
        path = ROOT / "notebooks" / f"01_v2_{topic}.ipynb"
        print(f"Đang chạy {path.name}", flush=True)
        log[path.name] = await run(path)
        print(path.name, log[path.name], flush=True)
    (OUT / "notebook_checks.json").write_text(json.dumps(log, indent=2), encoding="utf8")


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
