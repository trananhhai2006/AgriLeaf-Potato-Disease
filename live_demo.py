"""Vietnamese desktop controls using the exact CLI pipeline."""

import subprocess
import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

import cv2
from PIL import Image, ImageTk

from main_pipeline import parse, run

ROOT = Path(__file__).resolve().parent
SLIDERS = {
    "gamma": ("Gamma", 0.2, 2.5, 0.05, 1.0),
    "low": ("A · ROI", 0, 254, 1, 33),
    "high": ("B · ROI", 1, 255, 1, 78),
    "kernel": ("Cạnh lọc", 3, 15, 2, 5),
    "sigma": ("Sigma · px", 0.2, 4, 0.1, 1),
    "d0": ("D0 · chu kỳ/px", 0.01, 0.50, 0.01, 0.18),
    "order": ("Bậc Butterworth", 1, 12, 1, 2),
    "amount": ("Làm nét", 0, 1, 0.05, 0.5),
    "canny-low": ("Canny thấp", 0, 500, 1, 50),
    "canny-high": ("Canny cao", 1, 800, 1, 150),
}
VIEWS = {
    "M1 · Xám": "01_gray",
    "M3 · AHE": "03_local",
    "M3 · Khớp": "03_matched",
    "M4 · Muối tiêu": "04_noise_salt_pepper",
    "M4 · Trung vị": "04_salt_pepper_median",
    "M5 · Gợn": "05_ringing",
    **{
        "M6 · " + k.title(): "06_edge_" + k
        for k in ("sobel", "prewitt", "roberts", "kirsch", "laplacian")
    },
    "M6 · Kết quả": "06_sharpened",
    "M6 · Canny": "06_edges",
    "M6 · Thử Laplace": "06_laplacian_trial",
    "M2 · Gamma": "02_photo",
    "M2 · ROI": "02_overlay",
    "M3 · CLAHE": "03_norm_local",
    "M4 · Không gian": "04_spatial_clean",
    "M4 · Vị trí": "04_location",
    "M5 · Thông thấp": "05_freq_clean",
    "M5 · Butterworth": "05_butterworth_low",
    "M5 · Phổ": "spectrum",
}


class Demo:
    def __init__(self, root):
        self.root = root
        root.title("AgriLeaf   |   Phòng thực hành CSE456")
        self.path = None
        self.out = None
        self.vars = {}
        self.status = tk.StringVar(
            value="Chọn ảnh rồi bấm Áp dụng. Mỗi lượt được lưu riêng trong outputs/live."
        )
        group = ttk.Frame(root, padding=12)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.seed = tk.StringVar()
        root.geometry("1040x650")
        group.pack(fill="both", expand=True)
        head = ttk.Frame(group)
        head.pack(fill="x", pady=(0, 5))
        ttk.Label(
            head,
            text="AGRILEAF   /   Thực hành xử lý ảnh",
            foreground="#086554",
            font=("Segoe UI", 13, "bold"),
        ).pack(side="left")
        self.sample = ttk.Combobox(
            head, width=17, state="readonly", values=["Early", "Late", "Healthy", "Calibration"]
        )
        self.sample.current(0)
        self.sample.pack(side="left", padx=10)
        ttk.Button(head, text="Mở mẫu", command=self.open_sample).pack(side="left")
        ttk.Label(head, text="Seed nhiễu").pack(side="left", padx=8)
        ttk.Entry(head, width=10, textvariable=self.seed).pack(side="left")
        bar = ttk.Frame(group)
        bar.pack(fill="x")
        for text, action in [
            ("Chọn ảnh", self.choose),
            ("Áp dụng", self.apply),
            ("Đặt lại", self.reset),
            ("Lưu ảnh đang xem", self.save),
        ]:
            ttk.Button(bar, text=text, command=action).pack(side="left", padx=3)
        self.family = ttk.Combobox(
            bar, width=13, values=["gaussian", "butterworth", "ideal"], state="readonly"
        )
        self.family.pack(side="left", padx=4)
        self.view = ttk.Combobox(bar, width=20, values=list(VIEWS), state="readonly")
        self.view.pack(side="left")
        self.view.set("M6 · Kết quả")
        self.view.bind("<<ComboboxSelected>>", self.render)
        self.canvas = tk.Canvas(group, width=880, height=286, bg="#113e36", highlightthickness=0)
        self.canvas.pack(pady=5, fill="both", expand=True)
        self.canvas.bind("<Configure>", self.render)
        self.detail = tk.StringVar()
        ttk.Label(group, textvariable=self.detail, foreground="#086554", wraplength=980).pack()
        self.metrics = tk.StringVar(
            value="Ảnh gốc bên trái   |   Kết quả của lượt đã áp dụng bên phải"
        )
        ttk.Label(group, textvariable=self.metrics).pack()
        control = ttk.Frame(group)
        control.pack()
        for i, (key, (label, a, b, step, default)) in enumerate(SLIDERS.items()):
            row, col = i % 5, 2 * (i // 5)
            ttk.Label(control, text=label, width=17).grid(row=row, column=col)
            var = tk.IntVar() if isinstance(step, int) else tk.DoubleVar()
            self.vars[key] = var
            tk.Scale(
                control,
                variable=var,
                from_=a,
                to=b,
                resolution=step,
                orient="horizontal",
                length=300,
            ).grid(row=row, column=col + 1)
        self.reset()
        ttk.Label(group, textvariable=self.status, wraplength=850).pack(pady=5)
        root.bind("<Return>", lambda e: self.apply())

    def open_sample(self):
        if self.busy:
            return
        key = self.sample.get()
        p = ROOT / "data/raw" / (key + ".jpg")
        if not p.exists():
            import json

            st = ROOT / "outputs/final_excellence/stress/sample.json"
            if st.exists() and key != "Calibration":
                rows = json.loads(st.read_bytes())["images"]
                p = ROOT / "data/raw" / rows[{"Early": 0, "Late": 10, "Healthy": 20}[key]]["path"]
            elif key == "Calibration":
                p = next(
                    (ROOT / "data/raw/PlantVillageDataset/PlantVillage/Potato___Early_blight").glob(
                        "2c48971d-*.JPG"
                    ),
                    p,
                )
        if not p.exists():
            self.status.set("Thiếu mẫu. Chọn ảnh từ máy.")
            return
        self.load(p)

    def load(self, p):
        self.path = Path(p)
        self.out = None
        self.canvas.delete("all")
        self.detail.set("")
        self.metrics.set("")
        self.apply()

    def choose(self):
        if self.busy:
            return
        p = filedialog.askopenfilename(filetypes=[("Ảnh", "*.jpg *.jpeg *.png *.bmp *.tif *.webp")])
        if p:
            self.load(p)

    def reset(self):
        if self.busy:
            return
        self.seed.set("607")
        self.family.current(0)
        for k, var in self.vars.items():
            var.set(SLIDERS[k][-1])
        if self.path:
            self.apply()

    def apply(self):
        if self.busy:
            self.status.set("Đang xử lý lượt trước. Vui lòng đợi rồi áp dụng lại.")
            return
        if (
            not self.seed.get().isascii()
            or not self.seed.get().isdigit()
            or len(self.seed.get()) > 9
        ):
            self.status.set("Seed cần từ 1 đến 9 chữ số.")
            return
        if not self.path:
            self.status.set("Hãy chọn một ảnh.")
            return
        if (
            self.vars["low"].get() >= self.vars["high"].get()
            or self.vars["canny-low"].get() >= self.vars["canny-high"].get()
        ):
            self.status.set("Cần A < B và Canny thấp < cao. Tham số mới chưa được áp dụng.")
            return
        out = ROOT / "outputs/live" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        argv = ["--input", str(self.path), "--output", str(out), "--family", self.family.get()]
        for k, v in self.vars.items():
            argv.extend(["--" + k, str(v.get())])
        argv.extend(["--seed", self.seed.get()])
        self.status.set("Đang xử lý…")
        self.busy = True
        job = self.pool.submit(lambda: run(parse(argv)))
        self.root.after(60, self.finish, job, out)

    def finish(self, job, out):
        if not job.done():
            self.root.after(60, self.finish, job, out)
            return
        self.busy = False
        try:
            r = job.result()
            self.out = out
            self.render()
        except (
            ValueError,
            RuntimeError,
            OSError,
            cv2.error,
            subprocess.SubprocessError,
            SystemExit,
            tk.TclError,
        ) as exc:
            self.status.set(f"Không thể xử lý ảnh. Kiểm tra tệp và tham số. {exc}")
            return
        loc = r["location"]
        b = loc.get("candidate")
        reason = {
            "below_zncc": "ZNCC thấp",
            "below_cosine": "cosine thấp",
            "accepted": "đủ ngưỡng",
            "template_too_large": "mẫu quá lớn",
        }.get(loc.get("reason"), loc["status"])
        detail = reason
        if b:
            t = loc["thresholds"]
            detail = f"Ứng viên ({b['x']}, {b['y']}) ×{b['scale']}   cos {b['cosine']:.3f}/{t['cosine']:.2f}   ZNCC {b['zncc']:.4f}/{t['zncc']:.4f}   •   {reason}"
        self.detail.set(
            f"{detail}    |    Hộp xanh xác nhận {len(loc['matches'])}    |    Dr {r['M7']['Dr']:.3f}    •    Giải mã đúng {r['M7']['verified_planes']}/3"
        )
        x, z = r["stages"][0], r["stages"][-1]
        self.metrics.set(
            f"M1 → M6     µ {x['mean']:.3f} → {z['mean']:.3f}     G {x['sharpness']:.4f} → {z['sharpness']:.4f}     ROI {r['roi_pct']:.1f}%     Cr {r['M7']['Cr']:.2f}     {r['location']['status']}     {r['M6']['decision']}"
        )
        self.status.set(
            f"{self.path.name}   •   {out.relative_to(ROOT)}   •   Bấm Enter sau khi chỉnh. Bậc tác động lên nhánh Butterworth."
        )

    def result(self):
        return self.out / (VIEWS[self.view.get()] + ".png")

    def render(self, event=None):
        if not self.out:
            return
        self.canvas.delete("all")
        self.images = []
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if min(w, h) < 60:
            return
        for x, f, title in [
            (w // 4, self.path, "GỐC"),
            (3 * w // 4, self.result(), self.view.get()),
        ]:
            with Image.open(f) as im:
                rgb = im.convert("RGB")
                scale = min((w // 2 - 20) / rgb.width, (h - 36) / rgb.height)
                rgb = rgb.resize((max(1, int(scale * rgb.width)), max(1, int(scale * rgb.height))))
                self.images.append(ImageTk.PhotoImage(rgb))
            self.canvas.create_image(x, (h - 28) // 2, image=self.images[-1])
            self.canvas.create_text(x, h - 14, text=title, fill="white")

    def save(self):
        if self.out:
            path = filedialog.asksaveasfilename(
                defaultextension=".png", filetypes=[("PNG", "*.png")]
            )
            if path:
                try:
                    with Path(path).open("xb") as stream:
                        stream.write(self.result().read_bytes())
                except OSError as e:
                    self.status.set(f"Hãy chọn tên tệp mới. {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = Demo(root)
    if "--smoke" in sys.argv:
        root.withdraw()
        root.update_idletasks()
        assert len(app.vars) == 10
        root.destroy()
        sys.exit(0)
    root.mainloop()
