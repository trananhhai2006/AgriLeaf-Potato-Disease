"""Run one module's notebooks without overwriting the tracked sources."""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from time import perf_counter

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"
# Keep historical report paths, kernels and cell timeouts.
GROUPS = {
    "m01": (["01_image_quality"], "m01/assessment", 150),
    "m02": (["02_point_piecewise"], "research/m02", 150),
    "m03": (["03_histogram"], "research/m03/optimization", 150),
    "m04": (["04_spatial_filter"], "research/m04", 90),
    "m05": (["05_frequency"], "research/m05", 90),
    "m06_m07": (["06_edges", "07_compression"], "research/m06_m07", 180),
}


def check_outputs(value):
    """Widget outputs may contain errors nested inside metadata."""
    if isinstance(value, dict):
        assert value.get("output_type") != "error", value.get("ename")
        for item in value.values():
            check_outputs(item)
    elif isinstance(value, list):
        for item in value:
            check_outputs(item)


async def run(group):
    names, folder, timeout = GROUPS[group]
    paired = group == "m06_m07"
    out = ROOT / "outputs" / folder
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in names:
        start = perf_counter()
        path = NOTEBOOKS / (name + ".ipynb")
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        for i, cell in enumerate(book.cells):
            assert not cell.get("attachments") and not cell.get("outputs")
            if cell.cell_type == "code":
                assert i > 0 and book.cells[i - 1].cell_type == "markdown"
        print(path.name, flush=True)
        client = NotebookClient(
            book,
            timeout=timeout,
            kernel_name="python3" if paired else "agrileaf",
            allow_errors=False,
            resources={"metadata": {"path": str(NOTEBOOKS)}},
            raise_on_iopub_timeout=True,
        )
        client.on_cell_start = lambda cell, cell_index: print(cell_index, end=" ", flush=True)
        await client.async_execute()
        nbformat.validate(book)
        seq = [cell.execution_count for cell in book.cells if cell.cell_type == "code"]
        assert seq == list(range(1, len(seq) + 1))
        check_outputs(book)
        if not paired:
            nbformat.write(book, out / path.name)
        results[path.name] = {
            "code_cells" if paired else "cells": len(seq),
            "seconds": round(perf_counter() - start, 3),
        }
        print(results[path.name], flush=True)
    (out / "notebook_checks.json").write_text(json.dumps(results, indent=2) + "\n", "utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    args = parser.parse_args()
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run(args.group))
