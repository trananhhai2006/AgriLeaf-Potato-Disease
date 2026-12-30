# Thiết kế và kết quả thực nghiệm M2

## Các bước tái lập

API hoạt động trực tiếp từ mã nguồn và hai cấu hình, không cần có tập dữ liệu. Để tái lập các bảng nghiên cứu, dùng bản sao riêng của dự án cùng dữ liệu gốc, đầu ra M1, `outputs/research/m01/v2/parameters.json` và đối chứng `outputs/research/m02/v1`. Nguồn đối chứng nằm tại thẻ `m02-v1-before-upgrade`. Trong cây làm việc riêng ở thẻ đó, có thể tạo lại bằng lệnh trong biên bản M2 cũ, sau đó đặt cây kết quả V1 đúng vị trí trên. Mã và thẻ Git không chứa ảnh. Không trỏ lệnh chạy lô vào bản lưu duy nhất vì lệnh ghi lại kết quả M2.

```powershell
conda activate agrileaf
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
python -m experiments.m02.design
python -m experiments.m02.leaf_study
python -m experiments.m02.calibrate
python -m experiments.m02.fallback
python -m experiments.m02.lesion_study
python -m experiments.m02.freeze
python -m experiments.m02.run
python -m experiments.m02.analysis
python -m experiments.m02.review
python -m experiments.m02.diagnostics
python tests/verify_m02.py
python tests/run_notebooks.py m02
```

`freeze` từ chối thay đổi cấu hình đã khóa khác với kết quả tái tạo. Nếu chỉ cần chạy lô theo cấu hình đã phát hành, dùng `design` rồi `run`, bỏ các lệnh chọn phương pháp. `analysis` dùng thêm `lesion_trials.csv`. Kiểm tra bản kê cục bộ bằng `python -m experiments.m02.integrity <đường-dẫn-manifest.csv>` cùng tệp `verified.txt` đã lưu trước di chuyển.

## Chia nguồn và đối chứng

Mỗi nguồn giữ chung ảnh màu, xám và tách nền. Không có RGB giải mã trùng SHA-256. Ba cặp có khoảng cách Hamming ≤ 4 giữa các mã từ khối biến đổi cosin 8×8. Hợp thành nhóm bắc cầu, ưu tiên giữ riêng nếu nhóm chứa ảnh giữ riêng trước đây. Phân bổ phần còn lại bằng mã băm định danh. Không bảo đảm phát hiện mọi ảnh cùng chiếc lá. Các ảnh đã xuất hiện trong nghiên cứu trước.

Kiểm tra đường dẫn tương đối duy nhất và hậu tố `_final_masked.jpg`, kích thước, nền qua trung vị 3×3 và mức xám > 20. Cần đạt điều kiện V1, tương quan trong lõi co 7×7 ≥ 0,90 và cao hơn cả bốn dịch chuyển hai điểm. Chỉ dùng 248 cặp làm tham khảo lá.

| Tập | Nguồn | Cặp | IoU V1 → M2 | Dice V1 → M2 | F1 biên V1 → M2 |
|---|---:|---:|---:|---:|---:|
| Hiệu chuẩn | 1.373 | 159 | 0,9514 → 0,9567 | 0,9737 → 0,9775 | 0,8142 → 0,8334 |
| Xác thực | 347 | 42 | 0,9553 → 0,9625 | 0,9769 → 0,9807 | 0,8238 → 0,8475 |
| Giữ riêng | 432 | 47 | 0,9533 → 0,9480 | 0,9759 → 0,9729 | 0,8185 → 0,8065 |
| Tất cả | 2.152 | 248 | 0,9524 → 0,9560 | 0,9747 → 0,9772 | 0,8167 → 0,8307 |

Trên 248 cặp, diện tích nền lọt vào giảm từ 1,918% xuống 1,027% khung nhưng phần lá bị bỏ tăng từ 0,633% lên 1,148%. Có 78 cặp giảm IoU. Riêng 47 cặp giữ lại, phần bỏ sót tăng từ 0,632% lên 1,300%. Không chỉnh lại ngưỡng theo kết quả này.

## Chọn thuật toán

So G−R, G−B, xanh dư, đối dấu đỏ dư, xanh chuẩn hóa, HSV, Lab, khoảng cách sắc và phối hợp độ sáng. Thử ba mức nội suy 0,45, 0,7, 1,0. Xếp hạng theo IoU trung bình hiệu chuẩn, phá hòa theo F1 biên. So nhân vuông, chữ thập và elip 3, 5, 7 và tự chọn (ra 5 ở 256×256). Chọn khoảng cách sắc, 0,7 và chữ thập 3. Dự phòng giảm số bất ổn từ 120 xuống 68 ở hiệu chuẩn, 28 xuống 14 ở xác thực, nhưng IoU xác thực giảm từ 0,9640 xuống 0,9625 so với Lab đơn thuần. Dùng dự phòng ở 85/2.152 ảnh.

Trên mẫu phụ 34 cặp hiệu chuẩn, K-means với RGB, HSV, Lab và Lab kèm vị trí, K từ 2 đến 5, tốt nhất là HSV bốn cụm với IoU 0,8928. [GrabCut (cắt đồ thị)](https://www.cs.washington.edu/education/courses/455/09wi/readings/p309-rother.pdf) khởi tạo từ lõi và ngoài biên chắc chắn, chạy hai lượt. IoU giảm từ 0,9569 xuống 0,9411 so với đúng mặt nạ khởi tạo, thời gian trung vị 111,34 ms. Không dùng hai nhánh này trong API. Sai khác mặt nạ do lấy mẫu so với tìm tâm trên mọi điểm, trung bình trên các phép thử có đối chiếu, là 2,23% khung cho lá và 0,077% diện tích lá cho ứng viên. Đây là sai khác hai cách tính.

Trên 125 nguồn hiệu chuẩn có đề xuất Gamma, so RGB, Y của YCrCb, L của Lab và V của HSV trên cùng lá. Xếp hạng trung vị sai sắc, dịch góc, sai lệch sáng, tăng bão hòa kênh và thay đổi mặt nạ. Y có hạng trung bình tốt nhất 1,5. L tốt hơn riêng về Δab (0,610 so với 1,177 của Y). Lưu toàn bộ thử nghiệm ở `color_trials.csv`. Trên cả tập có 21.520 dòng sàng lọc, gồm cả Gamma 1. Đây là các dự báo qua bảng tra, chỉ ứng viên đầu đủ điều kiện được chuyển màu và đánh giá đầy đủ.

## Loại bỏ thành phần và độ nhạy

Chọn mỗi ảnh thứ 12 theo mã ngoài tập giữ riêng để 144 nguồn có đủ nhánh. Dùng tỷ lệ thô để đo độ nhạy kể cả trường hợp API từ chối công bố, giữ mặt nạ Lab trước dự phòng trừ hai hàng đầu và cuối có chỉ định tương ứng. Các hàng thay thế từng phần, không phải mọi hàng đều cộng dồn.

| Nhánh | Tỷ lệ trung bình (%) | Ảnh có ứng viên |
|---|---:|---:|
| V1 nguyên bản | 10,749 | 137 |
| Mặt nạ mới, giữ bộ dò cũ | 10,406 | 136 |
| Như trên, thử Gamma đề xuất trên Y | 10,358 | 136 |
| HSV thích ứng | 8,405 | 135 |
| Lab | 8,984 | 134 |
| Ba cụm, toàn bộ đặc trưng | 1,789 | 9 |
| Kết hợp màu và kết cấu | 9,445 | 144 |
| Xét hình dạng, bỏ mở và đóng | 8,987 | 133 |
| Mở và đóng, chưa xét hình dạng | 8,559 | 134 |
| Kết hợp có phục hồi lõi mạnh | 8,382 | 132 |
| Đường phân thủy | 3,606 | 132 |
| Chính thức với dự phòng, tỷ lệ thô | 8,417 | 132 |

K từ 2 đến 6, đặc trưng kết hợp chỉ cho vùng ở 5–17 ảnh. Cụm gộp mô khác màu làm điều kiện biểu quyết sắc ấm quá chặt. Đường phân thủy lấy hạt theo khoảng cách đến nền trên 40% cực đại, cho lan theo chênh màu đến khi gặp ranh lưu vực. Điểm không có hạt và đường biên bị mất nhiều. Không chọn vì chưa chứng minh được lợi ích tách vết.

So với nhánh kết hợp 8,382%, thay H từ 25 sang 23 hoặc 27 làm thay đổi tuyệt đối trung bình 0,740 hoặc 0,949 điểm phần trăm. Thay a xuống 125 hoặc lên 129 cho 0,248 hoặc 0,331 điểm. Co và giãn làm lệch 0,417 và 0,561 điểm. Nhân 1 và 5 cho 0,614 và 1,485 điểm. Phân vùng thử sau Gamma 0,9 và 1,2 cho 0,126 và 0,222 điểm. Vì vậy giữ màu gốc cho quyết định. Đổi số cụm từ 2 tới 6 cho tỷ lệ trung bình lần lượt 1,610 / 1,789 / 1,759 / 2,203 / 2,194%. Chi tiết ở `ablation_results.csv` và `outputs/research/m02/sensitivity.csv`. Không diễn giải tỷ lệ giảm thành độ chính xác.

## Rà soát 89 lá khỏe có ứng viên V1

Có 304 thành phần, 7.210 điểm. So với mặt nạ lá mới, 3.581 điểm nằm ngoài và 2.903 điểm còn ở dải sâu tối đa 3 điểm phía trong. Hai tập rời nhau, chiếm tổng cộng 89,93% số điểm cũ. Có 407 điểm còn nằm trong ứng viên mới. Không có điểm cũ đạt V=255, không có ảnh trong nhóm với cờ điều phối M1 về nhiễu Gaussian, nén JPEG hoặc sáng không đều. Cờ âm không loại trừ các hiện tượng này.

Trong `healthy_regions.csv`, độ lệch tâm trung vị 0,766 từ tỷ số trị riêng tọa độ. Độ nhất quán hướng theo trị riêng của ma trận tích độ dốc là 0,727. Khung xương từ các phần dư của mở hình thái qua từng mức co có trung vị 3,5 điểm. So với vành lá lân cận không thuộc ứng viên cũ, chênh trung vị V là +15,25 và khoảng cách góc tính từ trung vị H là 38°. Đó là chỉ báo mô tả, có thể sai gần mốc vòng sắc. Không đủ bằng chứng để gán nguyên nhân cho từng vùng hoặc thêm ngưỡng loại mới.
