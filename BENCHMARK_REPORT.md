# Đo chất lượng ảnh trên CPU ngày 18/12/2026

Chạy `python -m scripts.benchmark_quality --models models/quality --output quality_benchmark.json` trên Windows. Đầu vào là 81 ảnh JPEG/PNG theo mẫu dataset/Person*/*. SCRFD nhận 80 ảnh có đúng một mặt và một ảnh nhiều mặt. Đo tuần tự sau khi tải model, không gồm thời gian mạng, đọc file hay tạo embedding. Dùng mọi LIMITS, vị trí, ánh sáng và 8 kiểm tra AI. [Số đo gốc](quality_benchmark.json).

| Bước | Lượt | TB ms | P50 | P95 | P99 |
|---|---:|---:|---:|---:|---:|
|SCRFD|81|212.3|203.1|298.5|343.8|
|Landmarker|80|16.7|16.5|25.7|30.7|
|AntiSpoof|80|7.5|4.6|22.3|27.7|
|Mask|80|32.0|29.9|51.5|67.0|
|overall|81|361.6|302.4|703.1|896.5|

Thời gian toàn lượt khoảng 30 giây. RSS cao nhất lấy mẫu giữa các ảnh là 630,8 MiB. Thời gian CPU cộng dồn chia thời gian thực tương đương 18,72 lõi. Không dùng con số này như tỷ lệ phần trăm của toàn máy.

6/81 ảnh đạt khi bật toàn bộ cấu hình thử. Có 39 cảnh báo FACE_SHADOW, 21 UNEVEN_LIGHTING và 2 SPOOF_DETECTED. Một ảnh có thể vi phạm nhiều điều kiện. Model khẩu trang trả 79 PASS và 1 INCONCLUSIVE. Không có căn cứ khẳng định hai ảnh là giả hoặc 79 ảnh không có khẩu trang.

Chưa có nhãn thật/giả, loại tấn công, ánh sáng và tình trạng che mặt độc lập. Accuracy, precision, recall, F1, ma trận nhầm lẫn, FAR, FRR, APCER và BPCER cho các kiểm tra mới đều NOT_EVALUATED. Chưa hiệu chỉnh ngưỡng theo tập này. Cần tách người theo tập hiệu chỉnh và kiểm thử trước khi ước lượng các chỉ số. Không dùng chung ảnh biến thể, người hoặc video gốc giữa hai tập.

---

## Tài liệu của lần chạy trước

# Kết quả đo ngày 17/12/2026

Windows, Python 3.13.7, SCRFD 10G và ArcFace R50, ONNX Runtime CPU. Chạy từ thư mục gốc bằng `python -m scripts.benchmark_validation`. Cần ảnh trong dataset/Person* và các model trong models. Tệp reports/validation_benchmark.json chứa kết quả từng ảnh và từng cặp. Giữ tệp cục bộ vì có đường dẫn mẫu và điểm tương đồng. Không lưu ảnh hay vector trong báo cáo.

## Chất lượng

| Chỉ số | Cơ bản | Bật thêm vị trí và ánh sáng |
|---|---:|---:|
| Đạt | 61 | 42 |
| Quay ngang | 15 | 15 |
| Cúi hoặc ngửa | 3 | 3 |
| Độ sáng trung bình | 1 | 1 |
| Nhiều mặt | 1 | 1 |
| Chênh sáng | 0 | 13 |
| Lệch tâm | 0 | 5 |
| Sát mép | 0 | 1 |

Bảng đếm lỗi đầu tiên trên 81 ảnh. 19 ảnh bị loại thêm cần đánh giá thủ công, đặc biệt 13 ảnh chênh sáng. Chưa đủ nhãn chất lượng để tính tỷ lệ từ chối nhầm. Hai nhánh dùng chung ảnh căn chỉnh, lần lượt chạy trong cùng một tiến trình. Đây là so sánh cấu hình trên cùng phiên bản.

## So khớp độc lập với cổng chất lượng

80 ảnh có một khuôn mặt thuộc 15 thư mục. Coi mỗi thư mục là một người, tạo tất cả 3.160 cặp không thứ tự. Ở ngưỡng cosine 0,40, TP = 184, TN = 2.976, FP = FN = 0. Precision, recall và F1 đều bằng 1 trên mẫu này. FAR = 0/2.976, FRR = 0/184. Các cặp dùng chung ảnh, chưa có tập giữ lại độc lập. Không suy rộng kết quả cho người dùng mới. Chưa ước lượng EER trên tập riêng, chưa có nhãn để đo APCER, BPCER, tỷ lệ lọt hóa trang hoặc từ chối trang điểm nhẹ.

## Thời gian tính bằng mili giây

| Công đoạn | N | P50 | P95 | P99 |
|---|---:|---:|---:|---:|
| Phát hiện | 81 | 229,33 | 314,83 | 381,13 |
| Kiểm tra cơ bản | 80 | 0,268 | 0,358 | 3,003 |
| Kiểm tra mở rộng | 80 | 0,240 | 0,365 | 0,456 |
| Trích vector | 80 | 260,20 | 377,74 | 419,59 |
| So khớp | 3.160 | 0,015 | 0,019 | 0,024 |
| Tổng ước tính mỗi ảnh có một mặt | 80 | 524,93 | 688,45 | 740,66 |

Tổng tính từ giải mã tới vector trừ thời gian kiểm tra cơ bản chạy lặp, không bao gồm mạng hay SQLite. Nhánh mở rộng chạy sau nên có thể hưởng lợi từ bộ nhớ đệm. Không kết luận tăng tốc từ chênh lệch nhỏ này. Toàn đợt mất 43,59 giây, khoảng 1,86 ảnh/giây kể cả đọc tệp và tạo cặp, dùng 829,88 giây CPU cộng các luồng. Chưa đo đỉnh RAM, tải đồng thời và độ trễ của các mô hình bổ sung.
