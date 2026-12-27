# Performance Benchmark Plan – Member 3

## 1. Mục tiêu/đầu ra
Chuẩn bị quy trình Performance & Resource Benchmark thống nhất, mẫu CSV/log, bảng tổng hợp metric và danh sách điều kiện môi trường cần cố định. Đo model loading, inference/embedding latency, throughput/RPS, P50/P95/P99, CPU/RAM, model size, pipeline/API latency và failure rate.

## 2. Phases
| Phase | Công việc | Đầu ra | Trạng thái |
|---|---|---|---|
| 1 | Environment/model metadata | Metadata snapshot, model hashes | Có nền tảng; cần chuẩn hóa log |
| 2 | Model loading | Loading CSV/summary | Đã chạy R50/MBF |
| 3 | Synthetic inference | Latency/resource CSV, JSON | Đã chạy; preliminary |
| 4 | Dataset/manifest readiness | Version, checksum, image/pair manifest | Chờ nhóm thống nhất |
| 5 | Real-image inference/embedding | Per-image latency/summary | Chưa thực hiện |
| 6 | Pipeline instrumentation | Stage latency và end-to-end | Chưa thực hiện |
| 7 | HTTP API sequential benchmark | Response latency, RPS, status/error log | Chưa thực hiện |
| 8 | Controlled concurrency/stress | Concurrency, latency, throughput, CPU/RAM, errors | Chưa thực hiện |
| 9 | Analysis/report | Summary, plots, conclusions, limitations | Đang hoàn thiện |

## 3. Dataset coordination
Accuracy và Performance dùng cùng CALFW, CPLFW, RFW, cùng phiên bản và manifest ảnh/cặp. Không tự ý đổi dataset/protocol hoặc rút gọn dữ liệu mà không ghi lại và báo nhóm. Performance dùng danh sách ảnh chung, tách inference-only khỏi detection/alignment/API, lưu source/version/checksum/count/protocol. Không commit ảnh gốc nếu license không cho phép.

## 4. Chuẩn hóa
Ghi hardware/OS, Python/ORT/NumPy, provider/options, model/hash/size, input/preprocessing/batch, warm-up/iterations/repetitions, sampling interval, API config và dataset/manifest/protocol. So sánh model phải giữ điều kiện giống nhau; sai khác phải ghi.

## 5. Phép đo
- **Loading:** đo khởi tạo ONNX session; ghi rõ có tính file I/O/provider init không.
- **Synthetic inference:** kiểm tra script/runtime; không gọi là dataset benchmark.
- **Real-image embedding:** cùng manifest; định nghĩa start/end timer; ghi latency và success/failure từng ảnh.
- **Pipeline:** đo từng stage và end-to-end, mô tả stage được tính.
- **API:** xác minh endpoint/payload từ source; đo latency/RPS/success/error; không stress service production/shared.
- **Resource:** process CPU/RSS và system CPU/RAM; ghi sampling interval.

## 6. Quy tắc run
Run ID/timestamp riêng, lưu raw data, warm-up, lặp lại và báo variability, đóng workload nền, không đổi system settings, dừng nếu service bất ổn, phân biệt kết quả paper với máy nhóm.

## 7. Tiêu chí hoàn thành
### Chuẩn bị hiện tại
- [x] Script synthetic/model loading đã chạy thử
- [x] Có CSV/JSON synthetic resource outputs
- [ ] Protocol/environment/plan thống nhất
- [ ] Report ghi preliminary và limitations
- [ ] Dataset/manifest source of truth thống nhất với nhóm
- [ ] CSV/log/summary template chuẩn hóa

### Benchmark chính thức giai đoạn sau
- [ ] CALFW/CPLFW/RFW version/checksum/manifest chốt
- [ ] Real-image embedding benchmark cùng manifest
- [ ] Pipeline/API benchmark theo phạm vi thống nhất
- [ ] Repeat runs, summary, plots và báo cáo
