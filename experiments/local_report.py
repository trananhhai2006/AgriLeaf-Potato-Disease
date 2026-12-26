"""Generate the Vietnamese draft with actual metrics and image panels."""

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from PIL import Image

INK = "#123937"
GREEN = "#09735e"
MUTED = "#476865"


def report(d, results):
    matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    pdf = PdfPages(
        d / "BaoCao_NhomXX.pdf", metadata={"Author": "AgriLeaf", "Title": "Xử lý ảnh lá khoai tây"}
    )
    first = results["Early"]
    base = d / "outputs/Early"

    def txt(y, s, x=0.07, size=10, color=INK, bold=False):
        fig.text(
            x,
            y,
            s,
            va="top",
            fontsize=size,
            color=color,
            weight="bold" if bold else "normal",
            linespacing=1.55,
        )

    def page(i, title):
        nonlocal fig
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="#fbfcf8")
        txt(
            0.951,
            "AGRILEAF     /     XỬ LÝ ẢNH                                      DRAFT     •     NHÓM [CHƯA ĐIỀN]",
            size=9,
            color=GREEN,
            bold=True,
        )
        txt(0.90, title, size=22, bold=True)
        txt(
            0.046,
            f"AgriLeaf    /    Python 3.11    •    Seed 607                                                  {i:02d}    /    05",
            size=9,
            color=MUTED,
        )

    def finish():
        fig.canvas.draw()
        for t in fig.texts:
            bb = t.get_window_extent().transformed(fig.transFigure.inverted())
            assert bb.x1 < 0.98 and bb.y0 > 0.012, (t.get_text(), bb.x1)
        pdf.savefig(fig)
        plt.close(fig)

    def panels(top, items):
        for j, (path, caption) in enumerate(items):
            x = 0.07 + j * 0.293
            ax = fig.add_axes([x, top - 0.184, 0.26, 0.184])
            ax.imshow(Image.open(path), cmap="gray", vmin=0, vmax=255)
            ax.set_axis_off()
            txt(top - 0.197, caption, x, 9, GREEN, True)

    def table(top, rows, xs):
        for i, row in enumerate(rows):
            y = top - 0.035 * i
            fig.add_artist(
                Rectangle(
                    (0.067, y - 0.029),
                    0.866,
                    0.035,
                    transform=fig.transFigure,
                    facecolor=GREEN if not i else ("#e5f0e9" if i % 2 else "#f0f5f0"),
                    zorder=0,
                )
            )
            for x, s in zip(xs, row, strict=True):
                txt(y - 0.003, str(s), x, 9, "white" if not i else INK, not i)

    fig = None
    page(1, "Từ ảnh lá khoai tây đến dữ liệu nén")
    txt(
        0.836,
        "Ba ảnh minh họa lấy từ tập đánh giá. Tên lớp dưới ảnh là nhãn của PlantVillage.\nMục tiêu là đo biến đổi cường độ, biên và dung lượng qua bảy bước xử lý.",
    )
    panels(
        0.764,
        [
            (d / "data/raw" / (k + ".jpg"), caption)
            for k, caption in zip(
                results, ["Early  /  Cháy sớm", "Healthy  /  Khỏe", "Late  /  Cháy muộn"]
            )
        ],
    )
    txt(0.514, "Dữ liệu và phạm vi", size=14, bold=True)
    txt(
        0.47,
        "4.522 tệp JPG cho 2.152 SHA-256 duy nhất. Tập hiệu chuẩn có 1.373 ảnh, tập đánh giá\ncó 779 ảnh. Ba cặp gần trùng theo DCT được giữ cùng tập. Không đủ mã cây hoặc lá\nđể xác nhận các lần chụp độc lập. Mỗi lớp lấy ảnh đầu tiên theo manifest đánh giá.\nMặt nạ ROI chỉ chọn mức sáng. Vùng nghi tổn thương cần người xem lại.",
    )
    txt(0.342, "Phân công theo README dự án", size=14, bold=True)
    table(
        0.288,
        [
            ["Vai trò", "Họ tên", "Phạm vi"],
            ["Thành viên 1", "[chờ xác nhận]", "M1–M3, dữ liệu và ảnh tham chiếu"],
            ["Thành viên 2", "[chờ xác nhận]", "M4–M5, khớp mẫu và so sánh lọc"],
            ["Thành viên 3", "[chờ xác nhận]", "M6–M7, biên và giải mã đối chiếu"],
        ],
        [0.08, 0.30, 0.54],
    )
    txt(
        0.115,
        "Bản dự thảo phục vụ đối chiếu kỹ thuật. Chưa xác nhận mã nhóm và người thực hiện.",
        size=9,
        color=MUTED,
    )
    finish()
    page(2, "Đo sáng và chuẩn hóa histogram")
    txt(
        0.834,
        "M1 dùng xám 8 bit. Trung bình, phương sai tổng thể và độ lớn sai phân tiến G tính\ntrên [0, 1]. Entropy E tính bằng bit. M2 dùng LUT x^γ và lấy ROI mức 33–78.",
    )
    table(
        0.747,
        [["Ảnh", "µ ban đầu", "σ²", "E", "G", "γ", "ROI (%)"]]
        + [
            [
                k,
                *[f"{r['stages'][0][q]:.4f}" for q in ["mean", "variance", "entropy", "sharpness"]],
                r["parameters"]["gamma"],
                f"{r['roi_pct']:.2f}",
            ]
            for k, r in results.items()
        ],
        [0.08, 0.212, 0.362, 0.49, 0.61, 0.735, 0.825],
    )
    panels(
        0.562,
        [
            (base / (k + ".png"), s)
            for k, s in [
                ("02_photo", "Hiệu chỉnh Gamma"),
                ("02_roi_mask", "Mặt nạ cường độ"),
                ("03_norm_local", "Sau CLAHE"),
            ]
        ],
    )
    txt(0.303, "Đối chiếu trên ảnh Early", size=14, bold=True)
    r = first["M3"]
    txt(
        0.254,
        f"Đối sánh CDF xám với golden_ref.png sau Gamma M2. API RGB nghiên cứu dùng\nngân hàng histogram riêng. Với cùng đầu vào sau matching, AHE có entropy\n{r['local']['entropy']:.3f} bit và G = {r['local']['sharpness']:.4f}. CLAHE có entropy {r['clahe']['entropy']:.3f} bit và G = {r['clahe']['sharpness']:.4f}.\nChọn CLAHE 8×8 với giới hạn 2 để hạn chế khuếch đại chi tiết cục bộ. G cao\ncũng có thể do nhiễu. Các biến thể âm bản, log và stretch chỉ dùng minh họa.",
    )
    finish()
    page(3, "Định vị và lọc không gian")
    txt(
        0.832,
        "Trên ảnh M3 hiệu chuẩn, tìm đúng mẫu 24×24 tại (150, 192) với Cosine và ZNCC\nđều gần 1. Đây là kiểm tra tọa độ trên nguồn đã biết, chưa đo khả năng khái quát.",
    )
    table(
        0.75,
        [["Ảnh", "Trạng thái", "Cosine đỉnh", "ZNCC đỉnh", "Tăng tốc đo"]]
        + [
            [
                k,
                r["location"]["status"],
                f"{r['location']['peak_cosine']:.3f}",
                f"{r['location']['peak_zncc']:.3f}",
                f"{r['M4']['timing']['gain']:.2f}×",
            ]
            for k, r in results.items()
        ],
        [0.08, 0.233, 0.422, 0.608, 0.772],
    )
    panels(
        0.565,
        [
            (base / (k + ".png"), s)
            for k, s in [
                ("04_noise_salt_pepper", "Muối tiêu 5%"),
                ("04_noise_gaussian", "Gaussian σ = 15"),
                ("04_spatial_clean", "Lọc nhánh chính"),
            ]
        ],
    )
    m = first["M4"]
    txt(0.313, "PSNR trên ảnh Early, đơn vị dB", size=13, bold=True)
    table(
        0.265,
        [["Nhiễu", "Trung bình", "Nhị thức", "Gaussian", "Trung vị"]]
        + [
            [label, *[f"{v:.2f}" for v in scores.values()]]
            for label, scores in zip(["Muối tiêu", "Gaussian"], m["psnr_db"].values())
        ],
        [0.08, 0.25, 0.43, 0.60, 0.78],
    )
    txt(
        0.133,
        "Mỗi hàng dùng một ảnh nhiễu chung, chuẩn là ảnh M3. Nhánh chính lọc Gaussian 5×5\ntrên M3 chưa thêm nhiễu. Tách hai lượt giảm phép nhân 25/10 = 2,5 lần. Thời gian\ntrung vị 7 lượt chịu ảnh hưởng của bộ nhớ và tối ưu thư viện.",
        size=9,
    )
    finish()
    page(4, "Miền tần số và biên")
    txt(
        0.834,
        "Đệm phản chiếu → FFT dịch tâm → tạo H → nhân phổ → FFT ngược → cắt.\nThử sáu bộ lọc ở D0 = 0,18 chu kỳ/pixel. Chuyển ảnh thấp Gaussian sang M6.",
    )
    panels(
        0.755,
        [
            (base / (k + ".png"), s)
            for k, s in [
                ("spectrum", "Phổ log"),
                ("05_ringing", "Sai lệch bước ×3 + 128"),
                ("06_edges", "Canny 50/150"),
            ]
        ],
    )
    txt(0.507, "Ringing trên bước 0–255, từ trên xuống theo bảng. RMS đo trên ảnh Early.", size=10)
    table(
        0.46,
        [["Họ lọc", "Min bước", "Max bước", "RMS thấp", "RMS cao"]]
        + [
            [
                k,
                *[
                    f"{v:.2f}"
                    for v in (a["min_step"], a["max_step"], a["low"]["rms"], a["high"]["rms"])
                ],
            ]
            for k, a in first["M5"].items()
        ],
        [0.08, 0.273, 0.434, 0.611, 0.783],
    )
    txt(0.27, "Số pixel biên trên cùng ảnh Early", size=13, bold=True)
    e = first["M6"]["edge_pixels"]
    table(0.22, [list(e), list(e.values())], [0.08, 0.22, 0.36, 0.50, 0.65, 0.8])
    txt(
        0.125,
        "Canny dùng liên kết ngưỡng kép để giữ nét mảnh. Năm phương pháp còn lại áp ngưỡng\nphân vị 75, sàn 1. Số điểm biên không đo độ chính xác khi thiếu nhãn biên độc lập.",
        size=9,
    )
    finish()
    page(5, "Bảo vệ vùng lá và kiểm tra giải mã")
    txt(
        0.83,
        "Thử Laplace trên lá, giữ nguyên vùng nghi tổn thương và ngoài lá. Nếu M2 yêu cầu\nxem lại hoặc bước thử không an toàn, M6 giữ ảnh M5. Đo G cùng công thức M1.",
    )
    table(
        0.745,
        [["Ảnh", "G trước", "G thử", "G đầu ra", "Áp dụng"]]
        + [
            [
                k,
                *[f"{g:.5f}" for g in r["M6"]["G"].values()],
                "Có" if r["M6"]["laplacian_applied"] else "Không",
            ]
            for k, r in results.items()
        ],
        [0.08, 0.237, 0.412, 0.592, 0.783],
    )
    txt(0.56, "Dung lượng sau mã hóa, đơn vị byte", size=14, bold=True)
    txt(
        0.51,
        "ALF1 lưu xám bằng codec nhỏ hơn và hai mặt nạ bằng RLE. Cả hai cột thử gồm\nheader, thông tin giải mã và mặt nạ. Cột PNG cộng ba ảnh xám hoặc nhị phân.",
    )
    table(
        0.43,
        [["Ảnh", "Gốc", "Huffman", "LZW", "PNG", "Cr", "Dr"]]
        + [
            [
                k,
                a["raw_bytes"],
                *a["archive_bytes"].values(),
                a["png_bytes"],
                f"{a['Cr']:.3f}",
                f"{a['Dr']:.3f}",
            ]
            for k, r in results.items()
            for a in [r["M7"]]
        ],
        [0.08, 0.20, 0.335, 0.48, 0.61, 0.735, 0.832],
    )
    txt(
        0.242,
        "Cr = số byte gốc chia cho toàn bộ byte archive. Dr = 1 − 1/Cr. Giá trị âm biểu thị\ntăng dung lượng. Tiến trình mới đọc từng archive độc lập. Cả chín mảng khớp kích\nthước, kiểu uint8 và từng pixel với xám M6, ROI và biên. Điều này chỉ xác nhận\nkhôi phục dữ liệu đã xử lý. Các phép lọc trước đó vẫn có thể làm mất chi tiết.",
    )
    txt(
        0.105,
        "Nguồn số liệu trong outputs từng ảnh, đối chiếu ID bằng sources.json. Xem README để chạy lại.",
        size=9,
        color=MUTED,
    )
    finish()
    pdf.close()
