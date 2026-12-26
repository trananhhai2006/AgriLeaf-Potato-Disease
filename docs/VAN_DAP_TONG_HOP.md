# Vấn đáp CSE456 · 56 câu

Mỗi hàng đi từ câu trả lời ngắn đến lập luận và cách đối chiếu. Các tên hàm thuộc modules trừ khi ghi đường dẫn khác.

## M1 · Chất lượng

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 1. Vì sao dùng xám? | Giảm số kênh khi phân tích cường độ. | Ba byte màu thành một byte xám. Hai màu khác nhau có thể cùng Y nên cần RGB cho mặt nạ. | rgb_to_gray | Mất sắc nào? |
| 2. RGB và BGR khác gì? | Vị trí đỏ và lam đảo nhau. | Đỏ thuần cho 76, lam cho 29. Đảo kênh sai làm đổi cả histogram. | read_rgb | Đọc OpenCV thì sao? |
| 3. Mean khác variance? | Một đại lượng chỉ tâm, đại lượng kia chỉ độ phân tán. | µ = Σx/N, σ² = (Σx²)/N − µ². Ảnh hằng luôn có phương sai 0. | measure | Đổi thang 255 lần thì sao? |
| 4. Vì sao chia N? | Đang mô tả toàn bộ khung. | N−1 dùng trong ước lượng phương sai quần thể từ mẫu, khác mục tiêu đo các pixel hiện có. | measure | Khi nào cần N−1? |
| 5. Entropy cao luôn tốt? | Không, nhiễu cũng tạo nhiều mức. | E = −Σp log₂p. Histogram đều đạt 8 bit ở 256 mức nhưng không chứa vị trí không gian. | histogram, measure | Xáo trộn pixel có đổi E? |
| 6. G có ý nghĩa gì? | Đo cường độ biến thiên cục bộ. | Trung bình hypot của hai sai phân tiến trên Y/255. Hướng vượt mép cho 0. | gradients | Có bỏ cả hàng cuối? |
| 7. G tăng là tốt? | Cần phân biệt cạnh với nhiễu. | Thêm nhiễu vào nền phẳng tăng chênh lệch láng giềng dù không có cạnh cấu trúc. | measure | Dùng thêm chỉ số nào? |
| 8. Ngưỡng có phổ quát? | Chỉ là mốc điều phối. | Cờ µ thấp, phương sai thấp và G thấp có thể cùng bật. Đổi camera làm phân bố đổi. | diagnose | Có chỉnh ngưỡng bằng tập thử? |

## M2 · Biến đổi điểm

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 9. Âm bản để làm gì? | Đảo sáng tối. | 255−Y là ánh xạ đối hợp. Hai lần trả về đúng byte và giữ entropy. | negative | Có giữ G không? |
| 10. Gamma khác log? | Gamma có số mũ chỉnh được. | Log nén dải cao theo ln(1+Y). Gamma trên x chuẩn hóa bằng x^γ, γ=1 là đồng nhất. | logarithm, gamma_correct | Vì sao cộng 1? |
| 11. Giảm gamma vì sao sáng? | x^γ > x khi 0<x<1 và 0<γ<1. | Điểm 0 và 1 giữ nguyên. Làm tròn có thể gộp hai mức gần nhau. | gamma_correct | Gamma 0 được không? |
| 12. Lợi ích LUT? | Tính 256 lần rồi tra. | Chi phí phi tuyến nằm ở khởi tạo. Áp dụng O(HW) bằng chỉ số byte. | make_lut, apply_lut | Với 16 bit thì sao? |
| 13. Vì sao 2–98%? | Giảm chi phối của cực trị hiếm. | Nội suy phân vị rồi ánh xạ tuyến tính, chặn ngoài dải. Có thể mất điểm bệnh rất tối. | endpoints, stretch | Nếu hai đầu bằng nhau? |
| 14. Slicing có hai kiểu nào? | Trắng vùng chọn, xóa hoặc giữ nền. | Kiểu 1 cho mặt nạ nhị phân. Kiểu 2 giữ mức xám ngoài dải nên không đếm trực tiếp số điểm trắng. | slicing | Nếu nền đã trắng? |
| 15. Diện tích ROI là gì? | Tỷ lệ điểm trong khoảng. | 100 × số điểm đạt A ≤ Y ≤ B chia HW. Không chuẩn hóa theo diện tích lá. | main_pipeline.run | Thay A ảnh hưởng M3? |
| 16. ROI có phải bệnh? | Chưa. | Mặt nạ lá và nghi tổn thương tính riêng trên RGB. Bóng đổ cũng lọt vào dải xám. | process_image | Cần nhãn nào? |

## M3 · Histogram

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 17. PDF và CDF? | Tần suất và tổng tích lũy. | PDF h/N, CDF không giảm và kết thúc tại 1 nếu có điểm. | distribution | Nếu mặt nạ rỗng? |
| 18. Equalization khác matching? | Một cách dàn mức, một cách nhắm phân bố đích. | Equalization co giãn CDF, matching tra nghịch đảo CDF tham chiếu. | equal_lut, match_lut | Đích đều có tương đương? |
| 19. Vì sao không khớp tuyệt đối? | Có các khối xác suất rời rạc. | Một mức đầu vào chỉ ánh xạ đến một mức đích qua LUT, không tách được khối lớn. | match_lut | Nội suy có giải quyết hết? |
| 20. Golden tham gia ở đâu? | CLI đọc PNG và lập histogram xám. | Đối chiếu SHA V1 rồi ghi 03_cdf.csv. Ngân hàng API là cơ chế khác. | main_pipeline.run | Thiếu PNG thì sao? |
| 21. Vì sao cân bằng cục bộ? | Vùng tối và sáng cần ánh xạ khác nhau. | Dựng LUT mỗi ô rồi nội suy để giảm đường nối. | tiled | Lưới quá nhỏ thì sao? |
| 22. CLAHE khác AHE? | Hạn chế tần suất đỉnh. | Phân phối lại phần vượt ngưỡng trước tích lũy để hạn chế tăng độ dốc. | redistribute, tiled | Clip cao có tác dụng gì? |
| 23. Đánh giá bóng thế nào? | Giảm sáng một nửa vùng trái và thử nhiễu. | So MAE hai đầu ra khi có và không có nhiễu trên cùng vùng. AHE nhạy hơn ở ví dụ này. | experiments.report_data.prepare | Có đại diện ngoài trời? |
| 24. Vì sao bỏ qua ảnh hằng? | Không có chi tiết để phục hồi. | CDF chỉ nhảy một lần. Chuẩn hóa có thể gây dịch sáng vô nghĩa. | main_pipeline.run | Mức đầu ra phải là gì? |

## M4 · Lọc không gian

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 25. Cosine khác ZNCC? | ZNCC trừ trung bình trước. | Cosine bất biến khi nhân hệ số dương. ZNCC còn loại dịch sáng cộng khi không cắt mức. | similarity | Nếu mẫu hằng? |
| 26. Tọa độ hộp đọc sao? | x là cột, y là hàng. | Lấy y:y+h và x:x+w, mép cuối loại trừ. Nguồn chuẩn cho x=150, y=192. | match | Đổi tỷ lệ có đổi w? |
| 27. Không khớp nói gì? | Chưa đạt điều kiện tại các tỷ lệ thử. | Thiếu mẫu khác không có ứng viên. Ảnh nhỏ có thể không chứa cửa sổ hợp lệ. | demo.locate | Có kết luận lá khỏe? |
| 28. Median chống xung vì sao? | Xếp hạng ít nhạy với điểm cực đoan. | Khi phần lớn cửa sổ vẫn sạch, trung vị ít đổi. Đường mảnh có thể bị xóa nếu chiếm thiểu số. | demo.spatial | Luôn thắng PSNR? |
| 29. Trung bình và nhị thức? | Một lọc đều, một ưu tiên tâm. | Nhị thức 1–2–1 chia 4 mỗi chiều. Tổng trọng số 1 bảo toàn ảnh hằng. | kernel | Giống Gaussian nào? |
| 30. Lọc tách nhanh hơn bao nhiêu? | Lý thuyết mn/(m+n). | Hạng một cho phép hai lượt một chiều. Chi phí bộ nhớ có thể lấn át lợi ích số học. | separable | Vì sao không tách median? |
| 31. PSNR cao là tốt? | Chỉ tốt theo sai số bình phương với chuẩn. | 10 log₁₀(255²/MSE) ít phản ánh chi tiết nhỏ khi nền lớn. | demo.spatial | Khi MSE bằng 0? |
| 32. So lọc công bằng thế nào? | Cùng ảnh gốc, cùng nhiễu. | Sinh mỗi nhiễu một lần, đưa chung cho bốn bộ lọc. Nếu đổi seed giữa lọc thì khó quy nguyên nhân. | demo.spatial | Biên của median xử lý sao? |

## M5 · Tần số

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 33. FFT khác DFT? | FFT tính DFT hiệu quả hơn. | Tách phép tổng thành các bài toán nhỏ, giảm chi phí so với tính trực tiếp từng tần số. | dft2, radix2 | Kích thước lẻ dùng gì? |
| 34. FFTSHIFT để làm gì? | Dời DC vào giữa. | Đổi vị trí chỉ số để khớp mặt nạ tâm, không làm tăng năng lượng. | shift | Vì sao phải ifftshift? |
| 35. Phổ log để làm gì? | Hiển thị dải động rộng. | log(1+biên độ) làm lộ thành phần nhỏ. Nhân lọc phải dùng phổ phức có pha. | demo.frequency | Mất pha thì sao? |
| 36. Vì sao đệm? | Giảm nối vòng ở mép. | FFT xem ảnh như chu kỳ. Phản chiếu giảm bước nhảy khi lặp và phải cắt đúng vùng. | pad | Có xóa hết gợn? |
| 37. D0 tăng ảnh hưởng gì? | Thông thấp giữ nhiều chi tiết hơn. | Với D cố định, D/D0 giảm, H thấp tăng hoặc giữ nguyên. | low | Đơn vị D0? |
| 38. Ringing từ đâu? | Chuyển tiếp phổ quá gắt. | Đáp ứng không gian dao động quanh bước sáng. Cắt byte che phần vượt 255. | six_steps | Đo trước hay sau clip? |
| 39. Bậc Butterworth làm gì? | Điều khiển độ dốc. | Tại D=D0 luôn bằng 1/2. Xa ngưỡng, số mũ 2n tăng làm phân tách rõ. | transfer | Vì sao nhánh Gaussian không đổi? |
| 40. Kiểm FFT thế nào? | Đặt H=1, so với ảnh gốc. | IFFT cần chuẩn hóa đúng và đảo dịch tâm. Sai số nhỏ do số thực. | forward, invert | Có thử kích thước lẻ? |

## M6 · Đường biên

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 41. Vì sao lọc trước dò biên? | Đạo hàm nhạy với nhiễu cao tần. | Chênh lệch hai điểm có thể lớn dù xu hướng phẳng. Lọc quá mạnh lại mất gân. | demo.frequency | D0 nào tốt nhất? |
| 42. Roberts khác Sobel? | Roberts chéo 2×2, Sobel 3×3. | Roberts định vị cục bộ nhưng ít làm trơn. Neo trên trái gây lệch nửa pixel. | _edges | Ở mép dưới thì sao? |
| 43. Prewitt khác Sobel? | Hệ số theo trục làm mượt khác nhau. | Prewitt dùng 1–1–1, Sobel dùng 1–2–1. Không nên so cùng ngưỡng tuyệt đối khi biên độ khác. | _edges | Chuẩn hóa ra sao? |
| 44. Kirsch khác Sobel? | Lấy cực đại tám hướng. | Xoay ba hệ số +5 trên vành tám điểm, năm hệ số còn lại −3. Tổng bằng 0. | _edges | Chứng minh đủ tám hướng? |
| 45. Canny gồm gì? | Làm trơn, gradient, triệt không cực đại, ngưỡng kép và nối. | Trong CLI làm trơn ở M4–M5. Điểm yếu cần liên thông với điểm mạnh. | cv2.Canny trong _edges | Hạ ngưỡng thấp gây gì? |
| 46. Laplace làm nét thế nào? | Trừ một phần đạo hàm bậc hai. | Y − aΔY/4 với kernel hiện tại. Tính trên float rồi chặn để tránh cuộn byte. | _sharpen | Vì sao có chia 4? |
| 47. Vì sao không áp dụng nét? | Có cờ xem lại hoặc vượt rào an toàn. | Vùng ngoài lá và nghi tổn thương phải được giữ. Ảnh thử chỉ là đối chứng. | m06_edge_sharpen.compare | Xem lý do ở đâu? |
| 48. Chọn Canny dựa vào gì? | Ưu tiên nét mảnh và cụm dài. | Khoảng 94,8% điểm thuộc cụm ≥20 pixel. Prewitt có IoU nhiễu cao hơn, không có nhãn cạnh chuẩn. | experiments.overnight.edges | Có thể thiên vị biên dày? |

## M7 · Nén và giới hạn

| Câu hỏi | Nói ngắn | Giải thích sâu | Đối chiếu | Hỏi tiếp |
|---|---|---|---|---|
| 49. RLE hợp mask vì sao? | Nhiều chuỗi nền lặp dài. | Cặp đếm và giá trị mất hai byte. Run 256 phải tách 255 và 1. | rle_encode | Nếu xen kẽ trắng đen? |
| 50. Huffman khác LZW? | Một mã hóa ký hiệu theo tần số, một học chuỗi. | Huffman lưu bảng tần suất, LZW dựng từ điển lại từ mã 16 bit. | huffman_encode, lzw_encode | Ảnh hằng chọn gì? |
| 51. Giải mã bit đệm ra sao? | Dừng khi đạt đúng số điểm. | So tần số, yêu cầu bit thừa bằng 0 và không có byte dư. | huffman_decode | Nếu chỉ có một ký hiệu? |
| 52. LZW có mã chưa gặp? | Có thể gặp đúng chỉ số kế tiếp. | Khi đó từ giải được là từ trước nối byte đầu của nó. Mã nhảy xa hơn là sai. | lzw_decode | Khi từ điển đầy? |
| 53. Vì sao nén tăng dung lượng? | Phí header hoặc biểu diễn tốn hơn đầu vào. | Cr = 3HW/byte toàn archive. Nếu Cr<1 thì Dr=1−1/Cr âm. | archive.encode | Có bỏ ca âm không? |
| 54. Chứng minh lossless? | Đọc tệp bằng tiến trình mới và so từng mảng. | Phải trùng shape, dtype và np.array_equal. CRC không thay phép so này. | main_pipeline.verify | JPEG được khôi phục không? |
| 55. PlantVillage có hạn chế gì? | Ảnh lá đơn khó phản ánh ngoài đồng. | Khác nền, thiết bị, ánh sáng và lá chồng. SHA chỉ loại trùng byte, không xác định cá thể. | experiments.local_inventory.inventory | Cần chia tập theo gì? |
| 56. Hệ thống chẩn đoán bệnh không? | Không. | Đầu ra gồm mức sáng, biên và dữ liệu nén. Không có bộ phân loại hay thẩm định độc lập vùng bệnh. | main_pipeline.run | Cần gì trước khi đưa ra kết luận? |

## Thực hành thêm

Xem CAU_HOI_PHAN_BIEN.md. Đường dẫn experiments và tests chỉ có ở kho phát triển. Với câu 48, đối chiếu cả số cụm và IoU. Với câu 54, chạy python verify_compression.py rồi xem bản LZW độc lập.
