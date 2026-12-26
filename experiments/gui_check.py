"""Exercise Tk callbacks without opening modal file pickers."""

import tkinter as tk
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import patch

import live_demo as ui


def check(folder):
    root = tk.Tk()
    root.withdraw()
    app = ui.Demo(root)

    def finish():
        start = monotonic()
        while app.busy:
            root.update()
            sleep(0.01)
            assert monotonic() - start < 120
        assert app.out and "3/3" in app.detail.get(), app.status.get()

    app.open_sample()
    finish()
    print(app.detail.get())
    p = app.path
    with patch.object(ui, "ROOT", folder):
        app.vars["low"].set(150)
        app.apply()
        assert not app.busy and "A < B" in app.status.get()
        app.reset()
        finish()
        for key in ui.VIEWS:
            app.view.set(key)
            assert app.result().is_file()
            app.render()
        with patch.object(
            ui.filedialog, "asksaveasfilename", return_value=str(folder / "saved.png")
        ):
            app.save()
        assert (folder / "saved.png").read_bytes() == app.result().read_bytes()
        app.seed.set("x")
        app.apply()
        assert not app.busy
        print(p.name, len(ui.VIEWS), "views, reset, save, invalid thresholds/seed PASS")
    root.destroy()


if __name__ == "__main__":
    base = ui.ROOT / "outputs/final_excellence/gui"
    base.mkdir(exist_ok=True)
    with patch.object(ui, "ROOT", base):
        import json
        import shutil

        row = json.loads(Path("outputs/final_excellence/stress/sample.json").read_bytes())[
            "images"
        ][0]
        (base / "data/raw").mkdir(exist_ok=True, parents=True)
        shutil.copyfile(Path("data/raw") / row["path"], base / "data/raw/Early.jpg")
        check(base)
