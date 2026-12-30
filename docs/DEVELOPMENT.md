# Chạy và kiểm tra AgriLeaf

[Trang chính](../README.md) · [Cloudflare](#cloudflare) · [Kiểm thử](#kiểm-thử) · [CLI và GUI](#cli-và-gui) · [Tài nguyên riêng](#khôi-phục-tài-nguyên-riêng)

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

- Mở [tab AI](http://127.0.0.1:8501/#ai) hoặc chọn **Nhận diện AI** cạnh M7. Việc chọn ảnh, đổi tab và chạy M1–M7 không gọi Space.
- **Phân tích AI** gọi `POST /api/predict` trên Flask. Máy chủ kiểm tra ảnh và mã hóa lại thành PNG RGB tối đa 1.024 px mỗi chiều, bỏ siêu dữ liệu và thay tên tệp bằng `leaf.png`. Ảnh này chưa qua bộ lọc M1–M7. [Space](https://huggingface.co/spaces/hai31/AgriLeaf-Potato-Disease) nhận ảnh và có thể gửi tiếp sang Gemini. Việc xóa tệp tạm trên AgriLeaf không kiểm soát lưu trữ bên thứ ba.
- Điểm softmax chỉ so sánh ba nhãn có sẵn. Ảnh ngoài phạm vi vẫn có thể được gán nhãn. Khi thấy **Cần kiểm tra lại**, hãy thử ảnh rõ nét của một lá khoai tây. Khi Gemini không khả dụng, web giữ điểm EfficientNet và thông báo thiếu nhận xét.
- Có thể quay về M1–M7 khi đang đợi. Chọn ảnh khác sẽ bỏ kết quả cũ trong trình duyệt. Máy chủ có thể vẫn đang hoàn tất yêu cầu trước. Nếu bận, hãy thử lại sau.
- [Mã gọi API](../web/prediction.py) dùng HTTPX với [giao thức Gradio của Space](https://hai31-agrileaf-potato-disease.hf.space/gradio_api/openapi.json), không cần khóa Gemini trên máy người dùng. Khi chạy bằng Cloudflare Containers, [Worker](../cloudflare/worker.mjs) chỉ [cho phép kết nối HTTPS](https://developers.cloudflare.com/containers/configuration/outbound-traffic/) đến các đường dẫn tải ảnh, yêu cầu phân loại và đọc kết quả của Space.

## Cloudflare

| Nhu cầu | Cách chạy | Khi tắt máy |
|---|---|---|
| Chia sẻ demo trong buổi học | [Quick Tunnel](#quick-tunnel) · miễn phí, không cần tài khoản | Link ngừng hoạt động |
| Duy trì web với URL ổn định | [Cloudflare Containers](#cloudflare-containers) · cần Workers Paid | Web vẫn phục vụ qua `workers.dev` |

### Quick Tunnel

[Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) tạo một URL công khai tạm thời trỏ về AgriLeaf trên máy bạn. Phiên này không gắn với tài khoản và không xuất hiện trong **Workers & Pages**. Bất kỳ ai có link đều có thể xem ảnh mẫu và gửi ảnh đến máy bạn để xử lý.

1. Cài [cloudflared](https://developers.cloudflare.com/tunnel/downloads/) và bảo đảm lệnh `cloudflared --version` chạy được trong terminal.
2. Kích hoạt môi trường Python như ở mục [Demo web](#demo-web). Từ thư mục gốc, chạy hai lệnh dưới đây. Trình khởi chạy tự mở máy chủ Waitress trên `127.0.0.1:8502`.

   ```bash
   python -m pip install -r requirements/tunnel.txt
   python -m web.quick_tunnel
   ```

3. Giữ máy thức và có mạng. Chờ thông báo **AgriLeaf đã sẵn sàng** rồi sao chép URL từ terminal hoặc `outputs/quick_tunnel/Link.txt`. Lần đầu DNS có thể mất vài phút. Trình khởi chạy tự thử lại HTTPS mỗi 15 giây. Nếu không nhận được URL, xem `outputs/quick_tunnel/cloudflared.log`.
4. Dừng bằng **Ctrl+C** hoặc chạy `python -m web.quick_tunnel --stop` từ terminal khác trong cùng repo. Mỗi lần bật lại sẽ có [địa chỉ mới](https://developers.cloudflare.com/tunnel/concepts/).

Trên Windows, sau khi cài đặt có thể dùng [Bat-demo.cmd](../cloudflare/Bat-demo.cmd) và [Tat-demo.cmd](../cloudflare/Tat-demo.cmd) trong thư mục `cloudflare/`. Bản chia sẻ chỉ lấy ảnh mẫu từ `data/web_samples/` theo ba tên tệp ở trên. Các ảnh trong `data/raw/` chỉ được tìm tự động khi chạy demo cục bộ.

### Cloudflare Containers

Ứng dụng dùng [Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/) để triển khai [Cloudflare Containers](https://developers.cloudflare.com/containers/guides/deploy/) từ GitHub. Flask và OpenCV chạy trong container Linux. Đưa riêng thư mục `web/` lên Pages sẽ thiếu máy chủ xử lý ảnh.

**Cần gói Workers Paid.** Kiểm tra [giá và hạn mức Containers](https://developers.cloudflare.com/containers/platform/pricing/) trước khi triển khai. Người truy cập có thể gửi ảnh đến máy chủ và phát sinh chi phí sử dụng.

Trong **Workers & Pages → Create application → GitHub**, chọn `trananhhai2006/AgriLeaf-Potato-Disease` rồi nhập các giá trị sau.

| Cài đặt | Giá trị |
|---|---|
| Worker name | `agrileaf-potato-disease` |
| Production branch | `main` |
| Root directory | Thư mục gốc của repo (`/`) |
| Build command | Để trống |
| Build variables and secrets | `SKIP_DEPENDENCY_INSTALL` = `1` |
| Deploy command | `npx --yes wrangler@4.177.0 deploy` |

Đặt [biến build](https://developers.cloudflare.com/workers/ci-cd/builds/build-image/) ở **Settings → Build → Build variables and secrets** để Workers Builds bỏ qua bước tự cài `requirements.txt`. Bước tự cài có thể lỗi khi biên dịch SciPy. Dockerfile đã cài riêng các thư viện cần cho web. Nếu lần build đầu thất bại, lưu biến rồi tạo bản build mới từ nhánh `main` của repo đã kết nối.

Chọn **Save and Deploy**. Lần đầu có thể mất vài phút để Cloudflare chuẩn bị container. Mở URL `workers.dev`, chọn ảnh trên máy và kiểm tra M7 báo **Giải nén khớp 3/3 mảng**. Các lần push tiếp theo lên nhánh sản xuất sẽ kích hoạt triển khai mới khi tích hợp Git đang bật.

[Worker](../cloudflare/worker.mjs) chuyển yêu cầu tới một phiên AgriLeaf dùng chung, đặt thời gian nghỉ sau 2 phút không hoạt động. [Dockerfile](../Dockerfile) chạy Gunicorn trên cổng 8080. [Cấu hình đóng gói](../.dockerignore) loại bỏ `data/`, `outputs/` và tài liệu riêng. Bản container nhận ảnh người dùng tải lên, bỏ qua khớp CDF khi thiếu tham chiếu và báo thiếu mẫu định vị ở M4. Nếu máy chủ đang bận, chờ lượt xử lý hiện tại kết thúc rồi thử lại.

## Kiểm thử

Cài môi trường đầy đủ để chạy các notebook và kiểm thử. Dùng Python thường để giữ các phép assert.

```bash
python -m pip install -r requirements.txt -r requirements/tunnel.txt
python -m pip check
python main_pipeline.py --help
python -m pytest -q -ra tests/test_web_demo.py tests/test_quick_tunnel.py
python -m pytest -q -ra tests/test_overnight.py tests/test_local_delivery.py tests/test_m06_m07.py tests/test_m06_m07_reference.py tests/test_excellence.py tests/test_submission_metadata.py
python -m validation.verify_whitebox
python -m validation.verify_compression
```

[Kiểm thử web](../tests/test_web_demo.py) đối chiếu ảnh, số liệu, CSV và tệp nén với CLI trên cùng đầu vào và tham số, bỏ qua thời gian thực thi. CI chạy 71 ca pipeline cùng các kiểm thử web và Quick Tunnel. [White-box](WHITEBOX_VALIDATION.md) đối chiếu 96 phép kiểm. Trên clone sạch, bộ nén sinh năm ca, thử Huffman và LZW rồi dùng [bộ đọc độc lập](../validation/reader.py) để đối chiếu 30 mảng và kiểm 12 đầu vào không hợp lệ. Nếu có `outputs/*/07_archive.bin`, chương trình còn đọc các mặt phẳng PNG tương ứng. Xem `outputs/whitebox/results.csv` và `outputs/compression/benchmark.json`. Chọn thư mục mới bằng `--out` để giữ kết quả cũ.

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
