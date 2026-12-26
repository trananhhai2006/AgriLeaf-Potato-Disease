# Kiểm thử từng điều khiển

Early, mỗi lần trở về gốc, chỉ đổi một biến. Gốc có G cuối 0,03253, 9.138 điểm Canny, ROI 11,01%. experiments/tune_check.py trong kho phát triển kiểm tra SHA-256 từng PNG thay đổi. CLI và GUI dùng cùng hàm run. Kết quả dưới đây của CLI.

| Biến | Gốc → thử | Dự đoán | Quan sát | PNG | Kết quả |
|---|---|---|---|---|---|
|gamma|1 → 0,65|sáng hơn|µ 0,4995 → 0,6192|02_photo|PASS|
|low|33 → 5|mở rộng|19,84%|02_roi_mask|PASS|
|high|78 → 130|mở rộng|35,79%|02_roi_mask|PASS|
|kernel|5 → 3|ít mờ|G 0,03749|04_spatial_clean|PASS|
|sigma|1 → 1,8|mượt hơn|G 0,02614|04_spatial_clean|PASS|
|D0|0,18 → 0,09|giảm biên|3.197|05_freq_clean|PASS|
|order|2 → 8|đổi nhánh phụ|PNG đổi, G giữ|05_butterworth_low|PASS|
|family|gaussian → butterworth|đổi phổ|G 0,03156|05_freq_clean|PASS|
|amount|0,5 → 0|tắt nét|G 0,02815|06_sharpened|PASS|
|canny-low|50 → 10|thêm liên kết|11.290|06_edges|PASS|
|canny-high|150 → 70|thêm hạt|12.969|06_edges|PASS|
|seed|607 → 42|thay nhiễu|PNG đổi, G giữ|04_noise_gaussian|PASS|
