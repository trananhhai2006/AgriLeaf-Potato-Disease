# Hiệu năng và sai số

Máy đo dùng CPU Intel Core i3-10100F, RAM khả dụng cho hệ thống khoảng 7,87 GiB, môi trường agrileaf Python 3.11.18. M5 dùng CPU, hai tác vụ chạy lô, mỗi lời gọi FFT và OpenCV một luồng. GPU không tham gia. Có tác vụ đọc đĩa khác đồng thời. Vì vậy không so trực tiếp với thời gian M4.

## Biến đổi thuận

Trung vị mili giây của ba lần sau khởi động, số thực 64 bit, cùng ma trận ngẫu nhiên, không tính đệm hay ghi.

| Cỡ | DFT trực tiếp | DFT tách | NumPy | SciPy | OpenCV |
|---|---:|---:|---:|---:|---:|
| 8² | 0,524 | 0,069 | 0,077 | 0,074 | 0,029 |
| 32² | 23,781 | 0,219 | 0,071 | 0,044 | 0,030 |
| 256² | — | — | 6,813 | 5,361 | 1,852 |
| 512² | — | — | 28,180 | 11,009 | 8,996 |
| 1024² | — | — | 138,541 | 31,209 | 34,068 |

Xem thêm 16² và 64² trong `fft_benchmark.csv`. Giới hạn DFT trực tiếp ở 32², tách ở 64². Trên các cỡ được đo, sai số cực đại so với NumPy là 2,31×10⁻¹⁰ với tổng trực tiếp và 1,38×10⁻⁹ khi tách. Sai số tương đối cực đại tương ứng 1,77×10⁻¹⁵ và 2,61×10⁻¹⁵. SciPy lệch tối đa 1,44×10⁻¹⁰ và tái tạo lệch tối đa 2,56×10⁻¹³ qua phép ngược NumPy. SciPy hỗ trợ số phức trực tiếp, tránh ghép tách hai kênh và cho phép giới hạn luồng.

## 2.152 ảnh thật

| Đo trên từng ảnh, ms | Trung vị | P95 | P99 |
|---|---:|---:|---:|
| Đọc | 157,48 | 437,35 | 655,08 |
| FFT | 3,92 | 8,85 | 13,35 |
| Mô tả phổ | 10,06 | 20,36 | 29,32 |
| Tìm đỉnh, gồm FFT cửa sổ | 15,18 | 37,78 | 54,36 |
| Kiểm tra chất lượng | 41,77 | 84,17 | 114,17 |
| API | 84,52 | 159,88 | 230,68 |
| Ghi | 53,31 | 221,64 | 614,05 |
| Toàn ảnh | 314,54 | 653,92 | 1.205,14 |

Tổng theo đồng hồ 392,003 giây, 5,49 ảnh/giây, đỉnh bộ nhớ tiến trình 127,93 MiB. Các phân vị không cộng trực tiếp vì hai tác vụ xen kẽ. Tái sử dụng lưới, mặt nạ, cửa sổ và phổ đầu vào. Chỉ giữ bảng tổng hợp sau từng ảnh.

Không có ảnh thật đi vào nhánh tạo mặt nạ lọc. Đo bổ sung trên 30 biến thể của 10 nguồn hiệu chuẩn với một tác vụ, cả 30 được chấp nhận. Trung vị tạo mặt nạ 3,47 ms, nhân phổ 0,45 ms, biến đổi ngược 2,19 ms, đánh giá chất lượng và ứng viên 172,09 ms, API 203,83 ms. Đây là phép đo riêng trong `candidate_timings.csv`.
