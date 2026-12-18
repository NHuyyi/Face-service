# Model thử nghiệm ngày 18/12/2026

| Model | Đầu vào | Đầu ra được dùng | Giới hạn |
|---|---|---|---|
| SCRFD | Ảnh gốc | Bbox và 5 điểm mốc | Không đo được độ mở mí |
| MediaPipe Face Landmarker | Vùng mặt RGB | Blink, squint, jawOpen, mouthSmile, eyeLook | Hệ số biểu cảm không phải xác suất. Hướng nhìn chỉ là ước lượng |
| AIZOO | Vùng mặt đệm biên RGB 260×260 | Tin cậy có và không có khẩu trang | Lấy cực đại từng lớp trên vùng mặt đơn, điểm xung đột trả INCONCLUSIVE |
| anti-spoof-mn3 | Vùng mặt RGB 128×128 chuẩn hóa theo kênh | Xác suất lớp 1 | Chỉ phân loại nhị phân, không chỉ rõ vật liệu hoặc loại tấn công |

[Thông số, nguồn và cách tải](FACE_VALIDATION_MODEL_SETUP.md). [Đo hiệu năng](BENCHMARK_REPORT.md). Chưa có model FIQA hoặc phân vùng che khuất đã kiểm chứng.

---

## Ghi chú phiên bản trước

# So sánh mô hình cho Face-service

| Mô hình | Vai trò và đầu vào | Đầu ra | Dung lượng cục bộ | Đánh giá |
|---|---|---|---:|---|
| [SCRFD 10G](https://github.com/deepinsight/insightface/tree/master/detection/scrfd) | RGB 640 × 640, trừ 127,5 rồi chia 128 | Hộp, điểm và 5 mốc sau NMS | 16.923.827 byte | Đã đo P50 229,33 ms. Chưa có nhãn hộp để tính AP |
| [RetinaFace](https://github.com/NHuyyi/Face-service/releases/tag/models-v1.0) | BGR, trừ 104/117/123, theo kích thước model | Hộp, điểm, 5 mốc | 109.106.939 byte | Đã kiểm tra SHA-256. Chưa đo lại trong đợt này |
| [ArcFace R50](https://github.com/deepinsight/insightface/tree/master/python-package) | RGB 112 × 112, chuẩn hóa về khoảng ±1 | Vector 512D chuẩn L2 | 174.383.860 byte | P50 260,20 ms. Chi tiết tập cặp trong báo cáo hiệu năng |
| [BiSeNet](https://github.com/zllrunning/face-parsing.PyTorch) | Phân vùng mặt. Mã PyTorch MIT | Mặt nạ từng vùng | Chưa tải | Cần thêm tiêu chí hiển thị vùng. Phân vùng đơn thuần chưa kết luận hóa trang |
| [Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) | Ảnh hoặc chuỗi khung hình | Mốc mặt và hệ số biểu cảm | Chưa tải | Cần kiểm thử mắt, miệng và phương án thay thế |
| [MiniFASNet](https://github.com/minivision-ai/Silent-Face-Anti-Spoofing) | Bản 80 × 80, mã Apache 2.0 | Điểm phân loại giả mạo | Chưa tải | Cần bộ chuyển đổi crop và đầu ra riêng. Chưa tương thích trực tiếp với đầu vào 112 × 112 |
| Hóa trang và chỉnh sửa | Cần bộ phân loại đã hiệu chỉnh cho từng mục tiêu | Xác suất rủi ro | Chưa có | Chưa đo được độ chính xác, bộ nhớ hay tốc độ |

Tệp tải dự phòng cho SCRFD và R50 lấy từ [buffalo_l](https://huggingface.co/immich-app/buffalo_l/tree/main). Cả hai trùng SHA-256 trong scripts/download_models.py. Xem [điều kiện sử dụng InsightFace](https://github.com/deepinsight/insightface#license) trước khi triển khai. Cần xác minh riêng quyền sử dụng từng bộ trọng số và dữ liệu. Không áp dụng giấy phép mã nguồn cho trọng số một cách mặc định. Chưa có số đo công bố cùng giao thức và phần cứng để đối chiếu trực tiếp.

## Điều kiện để đánh giá hóa trang

Thu thập ảnh có quyền sử dụng theo từng cặp cùng người trước và sau hóa trang, gồm đầu lâu, vẽ mắt giả, Halloween, trang điểm nhẹ và ảnh tự nhiên. Tách người giữa tập huấn luyện, hiệu chỉnh và kiểm thử. Giữ bộ đối chứng có thay đổi ánh sáng, kính, sẹo và hình xăm. Gán nhãn theo mức che đặc trưng, kiểm tra chéo các nhãn bất đồng. Chọn hai ngưỡng theo tỷ lệ bỏ sót và từ chối nhầm được nghiệp vụ chấp thuận. Kiểm thử lại ONNX trên CPU so với model nguồn trước khi bật chính sách bắt buộc.
