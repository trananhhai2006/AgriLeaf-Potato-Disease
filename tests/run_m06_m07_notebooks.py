"""Execute M6/M7 notebooks and fail on invalid or errored cells."""

import asyncio
import json
from pathlib import Path
import sys
from time import perf_counter

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"
OUTPUT = ROOT / "outputs/research/m06_m07"


async def main() -> None:
    paths = [NOTEBOOKS / "06_edges.ipynb", NOTEBOOKS / "07_compression.ipynb"]
    results = {}
    for path in paths:
        start = perf_counter()
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        for index, cell in enumerate(book.cells):
            assert not cell.get("attachments") and not cell.get("outputs")
            if cell.cell_type == "code":
                assert index > 0 and book.cells[index - 1].cell_type == "markdown"
        print(path.name, flush=True)
        client = NotebookClient(
            book,
            timeout=180,
            kernel_name="python3",
            allow_errors=False,
            resources={"metadata": {"path": str(NOTEBOOKS)}},
            raise_on_iopub_timeout=True,
        )
        client.on_cell_start = lambda cell, cell_index: print(
            cell_index, end=" ", flush=True
        )
        await client.async_execute()
        nbformat.validate(book)
        sequence = [
            cell.execution_count for cell in book.cells if cell.cell_type == "code"
        ]
        assert sequence == list(range(1, len(sequence) + 1))
        results[path.name] = {
            "code_cells": len(sequence),
            "seconds": round(perf_counter() - start, 3),
        }
        print(results[path.name], flush=True)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "notebook_checks.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
