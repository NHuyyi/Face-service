# Cập nhật xử lý biểu cảm và lỗi chụp

446 bài đạt, 2 bỏ qua do thiếu w600k_mbf.onnx. Đã kiểm tra lại trên cổng 8000. Ảnh WebP cười nhẹ trả 200 OK ở cả hai chế độ chi tiết. Ảnh hóa trang trả 422 FACE_COVER_OR_PAINT và ảnh phục dựng trả 422 PORTRAIT_REVIEW. Với một ảnh mẫu trong dataset, hai bản xoay 20° và 30° trả POSE_ROLL, ba bản làm mờ rõ trả BLURRY, bản làm mờ nhẹ nhất vẫn đạt. Các ca này dùng để kiểm tra hồi quy, chưa đủ để ước lượng độ chính xác thực tế.

# Cập nhật kiểm tra ảnh mô phỏng

Cổng 8000 đã bật portrait, nâng tổng số mục lên 62, trong đó 29 mục đang bật. 435 test đạt, 2 bỏ qua do thiếu w600k_mbf.onnx. Ảnh chân dung mẫu trên server đạt HTTP 200, ảnh tượng chính diện trả HTTP 422 với PORTRAIT_REVIEW.

Chạy thử RetinaFace với ba ảnh phục dựng công khai trong Docker. Cả ba có PORTRAIT_REVIEW trong reasons. Một ảnh có POSE_YAW là mã chính. Nâng giới hạn lên 16 MiB riêng cho container thử để nhận tệp lớn nhất. Server giữ nguyên giới hạn. 78/81 ảnh dự án có một mặt qua RetinaFace, cả 78 dưới ngưỡng xem lại của riêng portrait. Đã dùng các mẫu này để chọn ngưỡng, chưa đánh giá trên tập độc lập. Chưa có tệp gốc người dùng để đối chiếu.

Ảnh đối chứng trên Wikimedia Commons gồm [Wellcome M0008961](https://commons.wikimedia.org/wiki/File:Front_view%3B_likely_Neanderthal_bust._Wellcome_M0008961.jpg), [Natural History Museum London](https://commons.wikimedia.org/wiki/File:Neanderthal_man_reconstruction,_Natural_History_Museum,_London.jpg) và [Museo Arqueológico de Asturias](https://commons.wikimedia.org/wiki/File:Museo_arqueologico_Asturias_Neandertal_01.JPG).

Các số liệu bên dưới thuộc phiên bản trước khi thêm portrait.

# Kết quả ngày 18/12/2026

- Pytest trên Windows đạt 424, bỏ qua 2 kiểm tra MobileFaceNet 512D vì thiếu w600k_mbf.onnx. Một cảnh báo FastAPI TestClient về httpx.
- Docker Linux với OpenCV 4 và MediaPipe đã tải 8 phép kiểm tra từ 3 model bổ sung. GET trả ready=true. POST trên một ảnh tại cấu hình thử nhận 200 OK, 20 mục đạt với QUALITY_ONLY và 28 với STRICT. Xem scripts/smoke_quality.py để tái tạo cấu hình.
- Lượt khởi động FaceEngine đầy đủ trong container cô lập với quality-demo.env cũng trả 200 trên cùng một ảnh. QUALITY_ONLY đạt 20 mục, ENROLLMENT đạt 22, VERIFICATION đạt 21 và STRICT đạt 28.
- Excel giữ 5 trang lịch sử. Ba trang cuối chứa 84 kịch bản, hiệu năng và thống kê ảnh thật mới. 39 ca đạt với đầu vào tạo trong bộ nhớ, 8 ca cần ảnh dương tính có nhãn và 37 ca bị chặn do thiếu trọng số hoặc chưa hỗ trợ.
- [Đối chiếu từng điều kiện](FACE_VALIDATION_GAP_ANALYSIS.md), [bảng mã và ngưỡng](FACE_VALIDATION_ERROR_CODES.md), [benchmark](BENCHMARK_REPORT.md).

Giữ nguyên 8 ngưỡng cơ bản, vị trí và ánh sáng cũ. Các ngưỡng bổ sung chưa có ở bản trước và chỉ là giá trị thử. Chưa có điểm tổng hợp đáng tin cậy nên quality_score là null. Chưa kiểm chứng độ chính xác chống giả mạo. Đã triển khai trên localhost:8000 qua Docker Compose. GET với STRICT và POST trên ảnh mẫu đều trả HTTP 200, đạt 28 mục.

---

## Tài liệu của lần chạy trước

# Báo cáo nâng cấp Face-service ngày 17/12/2026

**Chưa đủ điều kiện nghiệm thu nhận diện hóa trang.** Ca FV-09-01 cần mô hình nhận diện hóa trang và ảnh đối chứng. Khi chưa bật chính sách, ảnh đầu lâu vẫn có thể đạt kiểm tra chất lượng. Khi yêu cầu makeup mà chưa có mô hình, dịch vụ chặn xử lý và trả MODEL_UNAVAILABLE nếu các bước trước đều đạt.

## Phạm vi

Trước đây API validate kiểm tra hình học, độ nét và độ sáng riêng. Các API tạo vector không dùng chung tám tiêu chí này. Bản mới gọi kiểm tra trên ảnh đã căn chỉnh trước khi tạo vector nếu máy chủ bật chính sách. Cấu hình mặc định giữ các bước bổ sung ở trạng thái tắt. Khi bật kiểm tra bắt buộc, phát hiện mặt phụ nhỏ cũng chặn xử lý.

| Trạng thái | Chức năng | Bằng chứng và giới hạn |
|---|---|---|
| COMPLETED | Giới hạn số pixel, vị trí, so sánh ánh sáng hai vùng, chặn trước vector, xử lý trùng, khoảng cách Top 1 và 2 | tests/test_policy.py và báo cáo Excel. Biên vị trí và ánh sáng cần hiệu chỉnh thực địa |
| COMPLETED | V2 trả hành động và trạng thái, cấu hình theo API, kiểm soát debug | Đã chạy với ảnh cục bộ và đầu vào tổng hợp |
| IMPLEMENTED_UNVERIFIED | Bộ nạp ONNX một đầu ra, xác minh SHA-256, vùng điểm cần xem xét | Đã kiểm thử logic điểm. Chưa có bộ phân loại thật đúng hợp đồng để kiểm thử đầu cuối |
| PARTIAL | Phiên một lần và so khớp giữa ba ảnh | Đã kiểm tra hết hạn, dùng lại, sai hướng và đổi vector. Chưa thử camera hoặc xác minh nguồn khung hình |
| BLOCKED | Nhận diện hóa trang, vật thể, che khuất, biểu cảm, giả mạo, Deepfake và liveness | Thiếu trọng số tương ứng, ngưỡng đã hiệu chỉnh và bộ nhãn |
| NOT_IMPLEMENTED | Phân vùng giải phẫu, phân biệt nhiễu với rung, đo chói cục bộ, liên kết phiên với tài khoản | Chưa có kết quả cho các trường hợp này |

## Kiểm thử

Lần đầu chạy được pytest có 157 ca đạt, một lỗi môi trường LiteRT và hai ca bỏ qua. Sau khi bổ sung LiteRT và các kiểm thử mới, 299 ca đạt, 2 ca bỏ qua vì thiếu w600k_mbf.onnx. Có cảnh báo tương thích TestClient với httpx. Các ca rủi ro dùng điểm giả lập để kiểm tra quyết định. Không dùng chúng để báo cáo độ chính xác mô hình.

Trong 135 kịch bản nghiệp vụ có 22 ca chạy qua API TestClient cục bộ đạt, 83 ca bị chặn, 30 ca chưa chạy. Một số mẫu hồi quy được chọn theo lỗi từng quan sát, đã ghi trong cột bằng chứng. Không cộng các con số này vào pytest. Xem FACE_VALIDATION_TEST_CASES.xlsx, [báo cáo hiệu năng](BENCHMARK_REPORT.md), [đánh giá mô hình](MODEL_COMPARISON.md) và [tài liệu API](FACE_VALIDATION_API.md).

## Luồng chung

```mermaid
flowchart TD
 A[Kiểm tra byte và pixel] --> B[Giải mã và phát hiện]
 B --> C{Đúng một mặt?}
 C -->|Không| R[Trả lỗi]
 C -->|Có| D[Căn chỉnh]
 D --> E[Đánh giá theo chính sách]
 E -->|Thiếu model bắt buộc| U[Chặn xử lý]
 E -->|Không đạt| R
 E -->|Đạt| F{Mục đích}
 F -->|Chất lượng| Q[Trả kết quả ảnh]
 F -->|Nghiệp vụ| G[Trích vector và xử lý]
```

### Đăng ký

```mermaid
sequenceDiagram
 Client->>API: POST /v1/faces
 API->>Engine: Kiểm tra ENROLLMENT và tạo vector
 Engine-->>API: Vector nếu đạt
 API->>SQLite: Kiểm tra trùng khi bật và ghi trong giao dịch
 SQLite-->>API: ID hoặc trùng
 API-->>Client: 200 hoặc 409
```

### Đối chiếu một người

```mermaid
sequenceDiagram
 Client->>API: POST /v1/faces/{id}/match
 API->>SQLite: Tìm bản ghi còn hạn và kiểm tra model
 API->>Engine: Kiểm tra VERIFICATION và tạo vector
 Engine-->>API: Vector nếu đạt
 API->>API: So cosine với ngưỡng
 API-->>Client: match, similarity, threshold
```

### Tìm trong danh sách

```mermaid
sequenceDiagram
 Client->>API: POST /v1/identify
 API->>Engine: Kiểm tra IDENTIFICATION và tạo vector
 API->>SQLite: Lấy các vector cùng model còn hạn
 API->>API: Xếp hạng và xét chênh lệch trước top_k
 API-->>Client: Danh sách hoặc 409 nếu mơ hồ
```

## Quyết định triển khai

Giữ các kiểm tra mở rộng ở môi trường thử nghiệm cho đến khi đánh giá thủ công 19 ảnh bị loại thêm. Cấu hình mẫu dùng giới hạn diện tích 3% đến 85%, cách mép 1%, độ lệch tâm tối đa 25% theo từng chiều và chênh trung bình hai vùng tối đa 50 mức xám. Các giá trị này nhằm thử nghiệm độ nhạy của khung hình và ánh sáng, chưa phải chuẩn nghiệm thu. Mức 25 triệu pixel bao phủ ảnh 6.000 × 4.000 hiện có. Cần đặt giới hạn tải lên ở reverse proxy vì multipart có thể được ghi tạm trước khi vào hàm xử lý.

Các thay đổi tập trung tại app/config.py, app/main.py, app/db.py, app/engine/image.py, app/engine/engine.py, app/validation/{geometry,quality,policy,session}.py, tests/test_policy.py và scripts/benchmark_validation.py. Đọc phần hướng dẫn trong README để chạy lại. Chưa xác minh bản Docker do Docker Desktop không có engine đang chạy.
