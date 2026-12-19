"""Chạy lại bốn sổ cục bộ, không xuất ảnh vào tệp được theo dõi."""
import asyncio
import json
from pathlib import Path
import sys
from time import perf_counter

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"outputs/m01_v21"


async def main() -> None:
    """Kiểm tra cả lỗi bên trong điều khiển tương tác."""
    results = {}
    paths = sorted((ROOT/"notebooks").glob("01_v21_*.ipynb"))
    assert len(paths)==4
    for path in paths:
        start = perf_counter()
        book = nbformat.read(path,as_version=4)
        nbformat.validate(book)
        for i,c in enumerate(book.cells):
            assert not c.get("attachments") and not c.get("outputs")
            if c.cell_type=="code":
                assert book.cells[i-1].cell_type=="markdown"
        print(path.name,flush=True)
        client = NotebookClient(book,timeout=150,kernel_name="agrileaf",allow_errors=False,
            resources={"metadata":{"path":str(path.parent)}},raise_on_iopub_timeout=True)
        await client.async_execute()
        nbformat.validate(book)
        seq = [c.execution_count for c in book.cells if c.cell_type=="code"]
        assert seq==list(range(1,len(seq)+1))
        def scan(x: object) -> None:
            if isinstance(x,dict):
                assert x.get("output_type")!="error",x.get("ename")
                for value in x.values():
                    scan(value)
            if isinstance(x,list):
                for value in x:
                    scan(value)
        scan(book)
        nbformat.write(book,OUT/path.name)
        results[path.name] = dict(cells=len(seq),seconds=round(perf_counter()-start,3))
        print(results[path.name],flush=True)
    (OUT/"notebook_checks.json").write_text(json.dumps(results,indent=2),encoding="utf8")


if __name__=="__main__":
    if sys.platform=="win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
