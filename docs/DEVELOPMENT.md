# Chạy và kiểm tra AgriLeaf

[Trang chính](../README.md) · [Hugging Face Spaces](#hugging-face-spaces) · [Kiểm thử](#kiểm-thử) · [CLI và GUI](#cli-và-gui) · [Tài nguyên riêng](#khôi-phục-tài-nguyên-riêng)

## Demo web

Từ thư mục gốc của repo, tạo môi trường với Python 3.11 bằng `python -m venv .venv`. Kích hoạt bằng `.\.venv\Scripts\Activate.ps1` trong PowerShell hoặc `source .venv/bin/activate` trên Linux và macOS.

```bash
python -m pip install -r requirements/web.txt
python web_demo.py
```

Mở [AgriLeaf trên máy của bạn](http://127.0.0.1:8501/). Giao diện Flask gọi trực tiếp [main_pipeline.py](../main_pipeline.py). Bạn có thể thử ngay với ảnh riêng mà không cần tải bộ dữ liệu.

1. **Chọn ảnh.** Kéo thả một JPG hoặc PNG tĩnh, tối thiểu 8 × 8 px, tối đa 8 MB và 24 megapixel. Nếu cạnh dài vượt 1.024 px, web thu nhỏ theo tỷ lệ trước khi xử lý.
2. **So sánh.** Chọn M1–M7 rồi dùng **Song song** hoặc **Kéo trượt**. Ở M2, thử tăng ngưỡng trên của ROI từ 78 lên 130 và chọn **Áp dụng tham số** để quan sát vùng màu cam. Vùng này có thể bao gồm cả nền.
3. **Xem số liệu.** M3 hiển thị histogram và CDF. M4 so sánh PSNR trên nhiễu mô phỏng. M5 cho xem phổ tần số. M6 hiển thị sáu bản đồ biên. M7 kiểm chứng từng pixel của ảnh xám đã xử lý, mặt nạ ROI và biên Canny.
4. **Xuất kết quả.** Tải ảnh PNG đang xem, `metrics.json`, `metrics.csv`, `03_cdf.csv` hoặc `07_archive.bin` (ALF2). Máy chủ xóa thư mục tạm sau mỗi lượt xử lý.

**Ảnh mẫu tùy chọn.** Đặt các tệp `healthy.jpg`, `early.jpg` và `late.jpg` trong `data/web_samples/`. Nếu thiếu một mẫu, bản cục bộ tìm JPG trong thư mục lớp tương ứng ở `data/raw/color/`. Chỉ dùng ảnh bạn được phép chia sẻ. Bản clone công khai không kèm ảnh, dữ liệu riêng hay tài nguyên tham chiếu M3 và M4. Xem [cách khôi phục](#khôi-phục-tài-nguyên-riêng).

## Nhận diện AI

- Mở [tab AI](http://127.0.0.1:8501/#ai) hoặc chọn **Nhận diện AI** cạnh M7. Việc chọn ảnh, đổi tab và chạy M1–M7 không gọi dịch vụ nhận diện.
- **Phân tích AI** gọi `POST /api/predict` trên Flask. Máy chủ kiểm tra ảnh và mã hóa lại thành PNG RGB tối đa 1.024 px mỗi chiều, bỏ siêu dữ liệu và thay tên tệp bằng `leaf.png`. Ảnh này chưa qua bộ lọc M1–M7. Dịch vụ nhận diện nhận ảnh và có thể gửi tiếp sang Gemini. Việc xóa tệp tạm trên AgriLeaf không kiểm soát lưu trữ bên thứ ba.
- Điểm softmax chỉ so sánh ba nhãn có sẵn. Ảnh ngoài phạm vi vẫn có thể được gán nhãn. Khi thấy **Cần kiểm tra lại**, hãy thử ảnh rõ nét của một lá khoai tây. Khi Gemini không khả dụng, web giữ điểm EfficientNet và thông báo thiếu nhận xét.
- Có thể quay về M1–M7 khi đang đợi. Chọn ảnh khác sẽ bỏ kết quả cũ trong trình duyệt. Máy chủ có thể vẫn đang hoàn tất yêu cầu trước. Nếu bận, hãy thử lại sau.
- [Mã gọi API](../web/prediction.py) dùng HTTPX với [giao thức Gradio của Space](https://hai31-agrileaf-potato-disease.hf.space/gradio_api/openapi.json), không cần khóa Gemini trên máy người dùng.

## Hugging Face Spaces

[Mở AgriLeaf](https://n128as-agrileaf.hf.space/) hoặc xem [tệp và trạng thái của Space](https://huggingface.co/spaces/n128as/AgriLeaf). Space chạy độc lập với máy cá nhân. Cấu hình hiện tại cho phép tự ngủ sau 48 giờ không hoạt động. Lượt truy cập tiếp theo sẽ khởi động lại ứng dụng. Để dừng thủ công, chủ Space vào [Settings](https://huggingface.co/spaces/n128as/AgriLeaf/settings) và chọn **Pause Space**. Sau khi tạm dừng, người có quyền ghi phải chọn **Restart Space** để bật lại. Xem [cách tạm dừng Space](https://huggingface.co/docs/hub/spaces-gpus#pausing-a-space).

[Gradio Server](https://www.gradio.app/docs/gradio/server) chuyển các yêu cầu của giao diện và API đến Flask qua [app.py](../space/app.py). M1–M7 trong giao diện chạy trên CPU. API Gradio `/m5_sweep` dùng GPU để so sánh 3 bộ lọc với 4 tần số cắt trên một ảnh mẫu công khai (`healthy`, `early` hoặc `late`). Chỉ thao tác **Phân tích AI** mới gọi dịch vụ nhận diện riêng. Khi chạy trên Space, trình duyệt gửi ảnh đến máy chủ ngay cả khi chỉ dùng M1–M7.

### Cập nhật bản trực tuyến

1. Tại thư mục gốc của bản clone Git, chạy `python space/build.py`. Nếu muốn kèm ba ảnh đã được phép công khai trong `data/web_samples/`, dùng `python space/build.py --samples`.
2. Trên Space của bạn, chọn **Files → Contribute → Upload files**. Tải đúng bốn tệp từ `outputs/space/` gồm `app.py`, `agrileaf.zip`, `requirements.txt` và `README.md`. Chọn **Commit changes to main**. GitHub và Space là hai kho riêng, cần cập nhật Space sau khi đổi mã.
3. Khi Space báo **Running**, mở trang web, thử một ảnh rồi kiểm tra M7 báo **Giải nén khớp 3/3 mảng**. Nếu có lỗi, mở **Logs** để xem bước cài thư viện và khởi động.

Khi chỉ sửa giao diện hoặc các mô-đun xử lý ảnh, đóng gói lại với cùng tùy chọn ảnh mẫu rồi chỉ tải `agrileaf.zip`. Nếu đã đăng nhập bằng `hf auth login` và có quyền ghi vào Space, bạn có thể thay bước 2 bằng lệnh sau.

```bash
hf upload n128as/AgriLeaf outputs/space/agrileaf.zip agrileaf.zip --repo-type space
```

[Công cụ đóng gói](../space/build.py) lấy mã nguồn và cấu hình từ các tệp Git theo dõi trong thư mục làm việc. Gói mặc định không chứa ảnh, dữ liệu nghiên cứu hoặc kết quả cũ. Thiếu `golden_ref.png` và `template.png`, M3 bỏ khớp CDF và M4 bỏ định vị theo mẫu.

## Kiểm thử

Cài môi trường đầy đủ để chạy các notebook và kiểm thử. Dùng Python thường để giữ các phép assert.

```bash
python -m pip install -r requirements.txt -r requirements/web.txt
python -m pip check
python main_pipeline.py --help
python -m pytest -q -ra tests/test_web_demo.py
python -m pytest -q -ra tests/test_overnight.py tests/test_local_delivery.py tests/test_m06_m07.py tests/test_m06_m07_reference.py tests/test_excellence.py tests/test_submission_metadata.py
python -m validation.verify_whitebox
python -m validation.verify_compression
```

[Kiểm thử web](../tests/test_web_demo.py) đối chiếu ảnh, số liệu, CSV và tệp nén với CLI trên cùng đầu vào và tham số, bỏ qua thời gian thực thi. CI kiểm tra pipeline, giao diện web và bản đóng gói cho Space. [White-box](WHITEBOX_VALIDATION.md) đối chiếu 96 phép kiểm. Trên clone sạch, bộ nén sinh năm ca, thử Huffman và LZW rồi dùng [bộ đọc độc lập](../validation/reader.py) để đối chiếu 30 mảng và kiểm 12 đầu vào không hợp lệ. Nếu có `outputs/*/07_archive.bin`, chương trình còn đọc các mặt phẳng PNG tương ứng. Xem `outputs/whitebox/results.csv` và `outputs/compression/benchmark.json`. Chọn thư mục mới bằng `--out` để giữ kết quả cũ.

Dùng `python -m pytest -q -ra` để chạy toàn bộ. Sáu ca lịch sử trong ba tệp M4 và M5 cần hồ sơ đúng phiên bản. Xem lý do skip trước khi so sánh với kết quả trên máy có dữ liệu.

## CLI và GUI

Thay `leaf.jpg` bằng ảnh của bạn (JPG hoặc PNG, tối thiểu 8×8). Mỗi lượt cần một thư mục đầu ra mới. Hai lệnh dùng cùng Gamma và seed để so sánh E mặc định với F đối chứng.

```bash
python main_pipeline.py --input leaf.jpg --output outputs/demo_E --gamma 1 --seed 607
python main_pipeline.py --input leaf.jpg --output outputs/demo_F --gamma 1 --seed 607 --kernel 3 --sigma 0.7 --family gaussian --d0 0.28 --amount 0.25
python live_demo.py
```

GUI cần Tcl/Tk và màn hình. Trên Windows có thể chạy `Demo.bat`. Bấm **Chọn ảnh**, chọn bước xem, chỉnh thanh trượt rồi bấm **Áp dụng**. GUI bắt đầu ở Gamma 1. CLI tự chọn Gamma theo M1 khi bỏ cờ. Xem `metrics.json`, `06_sharpened.npy` và `07_archive.bin` trong thư mục kết quả. GUI ghi từng lượt vào `outputs/live/`. Nút mở mẫu cần các JPG riêng.

## Đường xử lý xám M1–M7

[main_pipeline.py](../main_pipeline.py) điều phối [phép lọc](../modules/demo.py), [bảo vệ vùng lá](../modules/m06_edge_sharpen.py) và [archive](../modules/archive.py).

| Bước | Phương pháp và dữ liệu chuyển tiếp |
|---|---|
| M1 | Đổi RGB sang Y, lấy x = Y/255. Đo trung bình, phương sai, entropy −Σ p log₂ p và G trung bình của √(Δx² + Δy²) với sai phân tiến. |
| M2 | Ánh xạ LUT x^γ. Tách ROI theo khoảng [A,B] và ước lượng mặt nạ từ RGB. |
| M3 | Khớp CDF với tham chiếu rồi chuẩn hóa cục bộ CLAHE. |
| M4 | Ghép cosine và ZNCC đa tỷ lệ. Phân biệt candidate với matches vượt ngưỡng. Chuyển ảnh lọc Gaussian sang M5. |
| M5 | Đệm, FFT, nhân đáp ứng, biến đổi ngược và cắt. Gaussian thông thấp H(D) = exp(−D²/(2D₀²)). |
| M6 | So sáu bộ dò biên. Chỉ áp dụng làm nét Laplace khi qua kiểm tra bảo vệ. |
| M7 | Chọn luồng xám Huffman hoặc LZW, dùng RLE cho ROI và biên, kiểm CRC32 và giải mã ALF2. Cr = byte thô / byte archive. |

E dùng kernel 5, σ 1, D₀ 0,18 và lượng nét 0,5. Trên [30 ảnh giữ riêng](GROUP01_RESULTS.md), F giữ 53,97% biên so với 26,09% của E nhưng vẫn kém M3 trực tiếp về PSNR và SSIM khi thêm nhiễu. Chưa có cơ sở đổi mặc định. Đảm bảo không mất mát chỉ áp dụng cho ba mảng đầu vào M7.

## Khôi phục tài nguyên riêng

Thiếu `data/golden_ref.png` thì M3 ghi `missing_identity` và bỏ khớp CDF. Thiếu `data/template.png` thì M4 báo `missing_template`. Kết quả có thể khác gói giao bài. Từ bản giao được phép sử dụng, kiểm [bảng SHA-256](GROUP01_RESULTS.md) rồi sao chép các tệp còn thiếu vào cùng đường dẫn tương đối. Dừng nếu hash khác. Sau khi có mẫu và `validation/historical.npy`, chạy `python -m validation.template_demo`. Đối chiếu LZW Early cần bộ đầu ra Early trong gói.

Lệnh `python -m experiments.build_submission` còn cần môi trường [báo cáo](../requirements/report.txt), metadata riêng, dữ liệu gốc và hồ sơ đo tại máy dựng. [Hướng dẫn demo](DEMO_GUIDE.md) giả định đã giải nén gói riêng. Thư mục `docs/audit/` chứa cả nguồn báo cáo và tài liệu ALF1 lịch sử.
