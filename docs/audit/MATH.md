# Đối chiếu NumPy

Nguồn là các test trong tests/. Chưa có bản giáo trình để xác minh trang và ví dụ. Giá trị kỳ vọng tính tay hoặc từ đồng nhất thức độc lập.

|Bài và dòng|Đầu vào|Kỳ vọng|Thực đo|Sai số tuyệt đối lớn nhất|
|---|---|---|---|---|
|test_m01_quality_metrics.py:34|0…8 hàng 3×3, Laplace và Sobel tâm|[8, 6, 4, 2, 0, -2, -4, -6, -8, 8, 24]|[8.0, 6.0, 4.0, 2.0, 0.0, -2.0, -4.0, -6.0, -8.0, 8.0, 24.0]|0|
|test_m02_point_piecewise.py:20|[[0, 51], [102, 255]] âm|[255, 204, 153, 0]|[255, 204, 153, 0]|0|
|test_m02_point_piecewise.py:20|[[0, 51], [102, 255]] log|[0, 182, 213, 255]|[0, 182, 213, 255]|0|
|test_m02_point_piecewise.py:20|[[0, 51], [102, 255]] gamma 2|[0, 10, 41, 255]|[0, 10, 41, 255]|0|
|test_m02_point_piecewise.py:20|[[0, 51], [102, 255]] stretch 51–153|[0, 0, 128, 255]|[0, 0, 128, 255]|0|
|test_m02_point_piecewise.py:20|[[0, 51], [102, 255]] slicing 1|[0, 255, 255, 0]|[0, 255, 255, 0]|0|
|test_m02_point_piecewise.py:20|[[0, 51], [102, 255]] slicing 2|[0, 255, 255, 255]|[0, 255, 255, 255]|0|
|test_m03_histogram.py:43|[[255, 102, 51, 0], [51, 153, 204, 153], [153, 0, 153, 255], [102, 51, 0, 102]]|[0, 1, 1, 2, 3, 3]|[0, 1, 1, 2, 3, 3]|0|
|test_m04_spatial.py:28|1…9 với 0…8, tâm 3×3|[240, 120]|[240.0, 120.0]|0|
|test_m04_spatial.py:53|0…8, nhị thức tâm|[4, 4]|[4.0, 4.0]|0|
|test_m05_frequency.py:39|DFT [[1,2],[3,4]]|[[10, -2], [-4, 0]]|[[(10+0j), (-2-0j)], [(-4-0j), 0j]]|8.57e-16|
|test_m05_frequency.py:85|Butterworth 2×2, D0=0.5|[[0.2, 0.5], [0.5, 1]]|[[0.2, 0.5], [0.5, 1.0]]|5.55e-17|
|test_m05_frequency.py:114|bước 2×8, lý tưởng D0=0.2, x=4|191.25|191.25|0|
