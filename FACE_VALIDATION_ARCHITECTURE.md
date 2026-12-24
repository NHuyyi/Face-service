# Kiến trúc kiểm tra ảnh

1. FastAPI xác thực X-API-Key và đọc tối đa giới hạn cộng một byte từ UploadFile. Đặt thêm giới hạn request ở reverse proxy vì multipart có thể đã được ghi tạm trước route.
2. measurements.py dùng Pillow đọc định dạng, số điểm ảnh và số frame. OpenCV giải mã có xét EXIF. Khi bật opaque, bất kỳ điểm trong suốt nào cũng làm ảnh bị từ chối.
3. Detector hiện có đếm tất cả kết quả vượt ngưỡng. Độ tin cậy, bbox và năm điểm mốc được kiểm tra trước khi căn chỉnh. Không bảo đảm phát hiện mặt nhỏ hơn khả năng detector.
4. geometry.py ước lượng roll, yaw và pitch. Pitch là tỷ lệ. Không dùng như góc 3D. Đo Laplacian và độ sáng trên ảnh aligned 112×112. Các chỉ số bổ sung dùng bbox gốc, có thể lẫn nền.
5. policy.py và models.py tái sử dụng session. Một lần chạy Face Landmarker cấp dữ liệu cho sáu điều kiện. Mỗi request giữ cache riêng. Bốn tác vụ AI bổ sung đồng thời mỗi tiến trình. Khi hết chỗ hoặc quá QUALITY_TIMEOUT_MS, trả MODEL_ERROR. Tác vụ native đang chạy có thể tiếp tục đến khi hoàn tất. Detector chính không thuộc giới hạn này.
6. decision.py chọn mã ưu tiên và tạo kết quả chi tiết. registry.py và catalog.py cung cấp danh sách, mã, ngưỡng và hướng dẫn dùng chung. Không tạo vector, lưu ảnh hoặc ghi dữ liệu định danh trong validate.

## Phạm vi


Chỉ bật debug khi thử nghiệm có kiểm soát. Biến ALLOW_VALIDATION_DEBUG giữ mặc định cũ trong Python, Docker đặt bằng 0. Thời gian model và các bước chính có trong log DEBUG, không ghi ảnh hoặc embedding.
