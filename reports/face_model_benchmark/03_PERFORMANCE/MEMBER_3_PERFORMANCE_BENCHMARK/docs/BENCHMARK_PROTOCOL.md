# Performance & Resource Benchmark Protocol – Member 3

## 1. Mục tiêu
Chuẩn bị quy trình đo hiệu năng/tài nguyên có thể tái lập cho R50, MBF và EdgeFace-XS khi model được xác minh. Metric: model loading, inference latency, embedding extraction latency, Mean/Median/Min/Max/StdDev/P50/P90/P95/P99, inference throughput, API latency/RPS/failure rate, CPU/RAM và model size.

## 2. Phạm vi và trạng thái
| Phase | Phạm vi | Trạng thái |
|---|---|---|
| Environment/model metadata | Hardware, runtime, provider, model | Có thông tin nền; cần log đầy đủ mỗi run |
| Model loading | Khởi tạo ONNX session | Đã benchmark R50/MBF |
| Synthetic inference | Tensor `[1,3,112,112]`, float32 | Đã benchmark sơ bộ |
| Real-image inference/embedding | Ảnh và manifest thống nhất | Chưa thực hiện |
| Pipeline | Detection → alignment/preprocess → embedding | Chưa thực hiện |
| HTTP API | Latency, RPS, lỗi | Chưa thực hiện |
| Controlled concurrency/stress | Concurrency có kiểm soát | Chưa thực hiện |
| Analysis/report | CSV/JSON, bảng, biểu đồ | Đang hoàn thiện |

Synthetic benchmark chỉ kiểm tra công cụ/runtime sơ bộ, không phải benchmark CALFW/CPLFW/RFW.

## 3. Quy trình
1. Ghi run ID, ngày giờ, Git branch/commit, model filename, SHA-256 và size.
2. Ghi OS, CPU, logical cores, RAM, Python, NumPy, ONNX Runtime, provider và workload nền.
3. Xác minh model input/output contract, preprocessing và provider.
4. Khởi tạo model; ghi riêng loading time.
5. Chạy warm-up trước khi đo.
6. Ghi latency từng inference/ảnh/request.
7. Sampling CPU/RSS trong lúc đo; ghi interval và phương pháp.
8. Xuất raw CSV, resource CSV, summary JSON và cấu hình run.
9. Lặp lại và phân tích độ dao động; không overwrite run cũ.
10. Ghi rõ phạm vi: synthetic, inference-only, embedding, pipeline hay API.

## 4. So sánh công bằng
- Cùng máy, runtime/provider, batch size, input contract, preprocessing và warm-up/iterations.
- Đóng workload tải cao không liên quan; không đổi system settings giữa các model.
- Benchmark ảnh thật phải dùng cùng manifest, dataset version và preprocessing/alignment đã thống nhất.
- CALFW, CPLFW, RFW là dataset được phân công; không tự ý đổi dataset/protocol hoặc lấy subset làm kết quả chính thức.
- Subset debug phải ghi rõ số lượng, lý do và thông báo nhóm.
- Không coi số liệu paper và số liệu máy nhóm là cùng điều kiện.

## 5. Dataset/manifest
Manifest lưu dataset name/source/download date/version/archive/checksum, image IDs/paths, pair list/protocol/folds/labels, số ảnh/cặp, preprocessing/alignment và license notes. Không commit ảnh gốc nếu license không cho phép; repo lưu scripts/config/README/manifest/kết quả tổng hợp.

## 6. Metric
- Latency: thời gian cho một inference/ảnh/request theo phạm vi đã xác định.
- Mean: tổng latency chia số mẫu.
- P50/P90/P95/P99: percentile trên latency từng mẫu; ghi phương pháp percentile để tái lập.
- Inference throughput: số inference/ảnh hoàn thành chia tổng thời gian đo.
- API RPS: request hoàn thành chia thời gian benchmark; báo cáo success/error riêng.
- CPU: process và system utilization, ghi sampling interval. Process CPU có thể vượt 100% khi dùng nhiều logical cores.
- RAM: process RSS mean/peak và system RAM nếu có; sampled peak có thể bỏ sót spike ngắn.
- Model size: file size trên disk; thống nhất MB hay MiB.

## 7. Log
Mỗi run lưu `latency.csv`, `resource_samples.csv`, `summary.json`, `run_config.json`/metadata và plots. Dùng timestamp/run ID duy nhất; không overwrite.

## 8. Giới hạn
Synthetic không phản ánh đọc ảnh, detection, alignment, preprocessing hay API. Inference-only không phải end-to-end embedding. API RPS phụ thuộc server, serialization, transport, worker/thread và concurrency. Một run không đủ kết luận ổn định.
