# BÁO CÁO TỔNG HỢP CUỐI CÙNG: KIỂM THỬ HIỆU NĂNG, STRESS TEST & RELIABILITY (R50 VS MBF)

**Dự án:** Face-service (`F:\Project_HKDN\Project_HKDN\Face-service`)  
**Phạm vi:** So sánh hai model nhận diện khuôn mặt 512D — **R50** (`w600k_r50.onnx`) và **MBF** (`w600k_mbf.onnx`) — qua endpoint `POST /v1/embeddings`  
**Thư mục báo cáo:** `reports/face_model_benchmark/04_STRESS_RELIABILITY/FINAL_COMPARISON_REPORT/`

---

## 1. Tổng Quan

Báo cáo này tổng hợp toàn bộ kết quả kiểm thử tải và độ ổn định của `Face-service` qua hai giai đoạn:
- **Phase 2 – Locust Pilot (tham chiếu lịch sử):** Kiểm thử thăm dò `2` virtual users trong `180s` với thời gian nghỉ `1.0–2.0s` giữa các request.
- **Phase 3 – Official Stress Test (Asyncio):** Kiểm thử tải liên tục (closed-loop workers, không có think time) ở các mức `1`, `2`, `5` concurrent users cho cả **R50** và **MBF** (và mức `8` users ở R50 bị gián đoạn bởi safety stop).

**Tóm tắt kết quả chính:**
- Ở các mức tải hoàn thành (`1`, `2`, `5` concurrent users), cả **R50** và **MBF** đều đạt **100% thành công (`0.0%` lỗi)** với `GET /health` HTTP `200` trước và sau mỗi lượt chạy.
- Throughput trên cấu hình `1 worker` CPU đạt trần quanh **`2.07–2.60 RPS`** cho cả hai model ngay từ mức `1–2` users; khi tăng lên `5` users, latency P50 tăng lên `2,273.89 ms` (R50) và `1,849.90 ms` (MBF).
- Ở `r50 c=8`, service gặp chuỗi lỗi kết nối liên tiếp sau `160.39s` (`360` thành công / `15` lỗi `connection_error`), kích hoạt safety stop (`safety_stop_consecutive_connection_errors (5)`) và `GET /health` sau lượt chạy thất bại (`status=0`), nên `r50 c=10` bị `SKIPPED` và MBF chỉ thực hiện đến `c=5` (`c=8, 10` không chạy).

---

## 2. Mục Tiêu Và Phạm Vi

- **Mục tiêu:** Đánh giá khả năng xử lý đồng thời, độ trễ (Avg, P50, P95, P99), throughput (RPS), mức tiêu thụ CPU/RAM và độ tin cậy của `Face-service` khi chạy `r50` và `mbf`.
- **Phạm vi cố định:**
  - API: `POST /v1/embeddings?model={r50|mbf}&detector=retinaface&include_192=false`.
  - Dataset: `24` ảnh `verified_single_face` trong `benchmark/dataset_manifest.csv`.
  - Giữ nguyên threshold `0.40`, không thay đổi source code `app/`, model ONNX hay cấu hình Face-service.
  - Không bao gồm benchmark độ chính xác (Accuracy), MobileFaceNet-192 hay RetinaFace vs SCRFD.

---

## 3. Môi Trường Phần Cứng / Phần Mềm

- **Hệ điều hành:** `Windows-11-10.0.26300-SP0`
- **CPU:** `6` physical cores / `12` logical cores
- **RAM vật lý khả dụng cho OS:** `7.19 GB` (~8 GB RAM danh định); trong suốt quá trình chạy có các tiến trình nền của người dùng (Chrome, Antigravity IDE), khiến RAM nền ban đầu đạt `85.1%–85.9%`.
- **Runtime Face-service:** Python `3.12`, FastAPI + Uvicorn local (`127.0.0.1:8000`, `--workers 1`, không `--reload`), ONNX Runtime `CPUExecutionProvider`.
- **Môi trường benchmark độc lập:** `.venv-benchmark` (`Python 3.12.0`, `Locust 2.48.0`, `aiohttp 3.14.5`, `psutil 7.2.2`).

---

## 4. Phương Pháp Kiểm Thử

- **Smoke validation:** Xác minh PID Uvicorn thật, `/health` HTTP `200`, và cả `r50` / `mbf` trả JSON hợp lệ (`dim=512`, không trả `embedding_192`).
- **Official Stress Test (Asyncio):**
  - Chạy tuần tự từng model (`R50` trước, `MBF` sau), mỗi mức concurrency chạy một lượt độc lập với `spawn_rate=1` worker/s, `timeout=30s`.
  - Thời lượng: `180s` (`c=1`), `300s` (`c=2`, `c=5`, `c=8`).
  - Giám sát tài nguyên mỗi `2.0s` trên PID Uvicorn đơn lẻ và toàn máy.
  - Ngưỡng safety stop: `Host RAM >= 95.0%`, `RAM khả dụng < 350 MB`, mất tiến trình Uvicorn, lỗi resource monitor, hoặc lỗi kết nối/thất bại liên tiếp.

---

## 5. Công Cụ Locust Và Asyncio

| Khía cạnh | Locust Pilot (Phase 2) | Asyncio Stress Tool (Phase 3) |
|---|---|---|
| Công cụ | `Locust 2.48.0` | `concurrent_api_stress.py v1.0.0` (`asyncio` + `aiohttp`) |
| Nhịp gửi request | Có `wait_time` ngẫu nhiên `1.0–2.0s` giữa mỗi request | **Closed-loop không nghỉ** (worker gửi request kế tiếp ngay khi nhận response) |
| Mức độ ép tải | Tải nhẹ hơn ở cùng số virtual users | Tải thực tế cao hơn nhiều ở cùng concurrency |
| Mục đích sử dụng | Dữ liệu tham chiếu lịch sử ban đầu | Dữ liệu chính thức đánh giá Stress & Reliability |

*Không gộp trực tiếp số liệu Locust Pilot và Asyncio Stress Test vào cùng một bảng/biểu đồ vì khác biệt cơ chế `wait_time` và thời điểm chạy.*

---

## 6. Kết Quả Locust Pilot (Tham Chiếu Lịch Sử)

Chi tiết xem tại [`data/locust_pilot_comparison.csv`](data/locust_pilot_comparison.csv):

| Model | Virtual Users | Duration (s) | Wait Time | Requests | Failures | RPS | Avg (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Uvicorn CPU Avg / Max (%) | Uvicorn RSS Avg / Max (MB) | Host RAM Avg / Max (%) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| `r50` | `2` | `180` | `1.0–2.0s` | `236` | `0` | `1.3180` | `503.508` | `500` | `920` | `990` | `361.77` / `618.0` | `438.35` / `515.55` | `90.22` / `95.3` |
| `mbf` | `2` | `180` | `1.0–2.0s` | `243` | `0` | `1.3551` | `483.475` | `460` | `910` | `1000` | `363.08` / `572.7` | `290.49` / `435.96` | `89.15` / `95.2` |

---

## 7. Kết Quả Asyncio Stress Test

### 7.1. R50 (`w600k_r50.onnx`) — [`data/async_r50_summary.csv`](data/async_r50_summary.csv)

| Concurrency | Trạng thái | Elapsed (s) | Total / Success / Failed | Error Rate | HTTP Status | Total RPS | Min / Avg / P50 / P95 / P99 / Max (ms) | Stop Reason |
|---:|---|---:|---|---:|---|---:|---|---|
| `1` | `COMPLETED` | `180.500` | `373` / `373` / `0` | `0.0%` | `200: 373` | `2.0665` | `291.79` / `483.78` / `511.21` / `619.64` / `705.40` / `763.95` | `completed_duration` |
| `2` | `COMPLETED` | `300.703` | `770` / `770` / `0` | `0.0%` | `200: 770` | `2.5607` | `293.39` / `778.96` / `696.48` / `1140.94` / `1550.82` / `1637.78` | `completed_duration` |
| `5` | `COMPLETED` | `302.500` | `652` / `652` / `0` | `0.0%` | `200: 652` | `2.1554` | `486.69` / `2297.06` / `2273.89` / `3282.94` / `4328.30` / `5151.17` | `completed_duration` |
| `8` | `INTERRUPTED_SAFETY_STOP` | `160.391` | `375` / `360` / `15` | `4.0%` | `200: 360, 0: 15` | `2.3380` | `4.50` / `3330.84` / `3145.19` / `5354.10` / `7534.19` / `8344.29` | `safety_stop_consecutive_connection_errors (5)` |
| `10` | `SKIPPED` | — | — | — | — | — | — | `health_check_failed_after_r50_c8` |

### 7.2. MBF (`w600k_mbf.onnx`) — [`data/async_mbf_summary.csv`](data/async_mbf_summary.csv)

| Concurrency | Trạng thái | Elapsed (s) | Total / Success / Failed | Error Rate | HTTP Status | Total RPS | Min / Avg / P50 / P95 / P99 / Max (ms) | Stop Reason |
|---:|---|---:|---|---:|---|---:|---|---|
| `1` | `COMPLETED` | `180.218` | `469` / `469` / `0` | `0.0%` | `200: 469` | `2.6024` | `250.35` / `384.19` / `354.06` / `521.91` / `580.30` / `655.15` | `completed_duration` |
| `2` | `COMPLETED` | `300.578` | `679` / `679` / `0` | `0.0%` | `200: 679` | `2.2590` | `287.83` / `883.10` / `905.54` / `1299.34` / `1485.00` / `1574.20` | `completed_duration` |
| `5` | `COMPLETED` | `301.422` | `765` / `765` / `0` | `0.0%` | `200: 765` | `2.5380` | `420.72` / `1953.57` / `1849.90` / `3036.59` / `3943.36` / `4557.43` | `completed_duration` |
| `8`, `10` | `NOT_RUN_OUT_OF_SCOPE` | — | — | — | — | — | — | Không thuộc phạm vi Phase 3 MBF |

---

## 8. Bảng So Sánh R50 Và MBF

Chi tiết đầy đủ xem tại [`data/r50_mbf_comparison.csv`](data/r50_mbf_comparison.csv) và [`data/resource_comparison.csv`](data/resource_comparison.csv):

### 8.1. So sánh hiệu năng (chỉ các mức hoàn thành cả 2 model: `c=1, 2, 5`)

| Concurrency | R50 RPS | MBF RPS | Chênh lệch RPS (MBF vs R50) | R50 P50 / P95 / P99 (ms) | MBF P50 / P95 / P99 (ms) | Error Rate (R50 / MBF) |
|---:|---:|---:|---:|---|---|---|
| `1` | `2.0665` | `2.6024` | `+25.93%` | `511.21` / `619.64` / `705.40` | `354.06` / `521.91` / `580.30` | `0.0%` / `0.0%` |
| `2` | `2.5607` | `2.2590` | `-11.78%` | `696.48` / `1140.94` / `1550.82` | `905.54` / `1299.34` / `1485.00` | `0.0%` / `0.0%` |
| `5` | `2.1554` | `2.5380` | `+17.75%` | `2273.89` / `3282.94` / `4328.30` | `1849.90` / `3036.59` / `3943.36` | `0.0%` / `0.0%` |

### 8.2. So sánh tài nguyên (`c=1, 2, 5`)

| Concurrency | R50 Uvicorn CPU Avg / Max (%) | MBF Uvicorn CPU Avg / Max (%) | R50 Uvicorn RSS Avg / Max (MB) | MBF Uvicorn RSS Avg / Max (MB) | R50 Host RAM Max (%) / Avail Min (MB) | MBF Host RAM Max (%) / Avail Min (MB) |
|---:|---|---|---|---|---|---|
| `1` | `656.45` / `757.2` | `656.51` / `709.5` | `499.09` / `527.73` | `455.62` / `563.36` | `90.5%` / `702.04` | `91.1%` / `652.76` |
| `2` | `692.22` / `765.4` | `647.83` / `701.6` | `419.10` / `441.82` | `272.19` / `311.57` | `90.0%` / `735.34` | `91.4%` / `632.73` |
| `5` | `680.39` / `750.1` | `654.73` / `713.4` | `419.56` / `435.27` | `260.77` / `275.29` | `91.6%` / `620.65` | `94.7%` / `387.59` |

---

## 9. Biểu Đồ

- **Latency P50 / P95 / P99 theo Concurrency (`c=1, 2, 5`):**  
  ![Latency Comparison](charts/latency_comparison.png)
- **Throughput (RPS) theo Concurrency (`c=1, 2, 5`):**  
  ![Throughput Comparison](charts/throughput_comparison.png)
- **Error Rate (%) theo Concurrency (bao gồm `r50 c=8` bị gián đoạn):**  
  ![Error Rate Comparison](charts/error_rate_comparison.png)
- **CPU Utilization theo Concurrency (`c=1, 2, 5`):**  
  ![CPU Comparison](charts/cpu_comparison.png)
- **RAM Utilization theo Concurrency (`c=1, 2, 5`):**  
  ![RAM Comparison](charts/ram_comparison.png)

---

## 10. Phân Tích Và Nhận Xét

Chi tiết phân tích xu hướng và kiểm tra dữ liệu xem tại [`analysis/statistical_analysis.md`](analysis/statistical_analysis.md) và [`analysis/data_validation_report.md`](analysis/data_validation_report.md):

1. **Nghẽn cổ chai CPU 1 worker:** Uvicorn CPU trung bình đạt `647%–692%` ngay từ `c=1`, khiến tổng RPS đạt trần quanh `~2.1–2.6 RPS` bất kể tăng concurrency từ `1` lên `5`. Tăng concurrency chủ yếu làm tăng hàng đợi và độ trễ.
2. **So sánh R50 vs MBF ở `c=1, 2, 5`:** MBF nhanh hơn ở `c=1` (`+25.93%` RPS, `-30.74%` P50) và `c=5` (`+17.75%` RPS, `-18.65%` P50), đồng thời tiêu tốn RSS tiến trình Uvicorn thấp hơn ở `c=2` và `c=5` (`~261–272 MB` vs `~419–420 MB`). Tuy nhiên tại `c=2`, R50 có `Avg` và `P50` thấp hơn do biến động tải nền OS trên máy thử nghiệm.
3. **Điểm bất ổn ở `r50 c=8`:** Lượt `r50 c=8` dừng sau `160.391s` vì `5` lỗi kết nối liên tiếp (`connection_error`, `http_status=0`) và `GET /health` sau đó thất bại (`status=0`). Lưu ý thư mục chi tiết `r50_c8_20261211_140640` không còn trên đĩa nên dữ liệu lượt này được đọc từ `one_shot_manifest.json`.

---

## 11. Giới Hạn Kiểm Thử

- **Giới hạn phần cứng:** Toàn bộ thử nghiệm chạy trên **một máy đơn 8 GB RAM (`7.19 GB` khả dụng)** với RAM nền cao (`> 85%`) và CPU chạy chung cả client benchmark lẫn server Uvicorn.
- **Mức concurrency cao nhất được kiểm thử hoàn chỉnh là `5` users.** Đây **không phải** giới hạn chịu tải tối đa của `Face-service`, và **chưa xác định được ngưỡng bão hòa thực tế** trên hạ tầng server chuyên dụng nhiều worker hoặc GPU.
- Không có dữ liệu hoàn chỉnh cho `c=8` và `c=10` ở cả hai model, do đó **không đưa ra tuyên bố về số lượng người dùng đồng thời trong môi trường production**.

---

## 12. Kết Luận Và Kiến Nghị

- **Kết luận trong phạm vi thử nghiệm:** Trên cấu hình local CPU (`1 worker`, `detector=retinaface`, `include_192=false`), cả **R50** và **MBF** đều vận hành ổn định (`0%` error rate) đến mức **5 concurrent users** trong khung `180–300s`. MBF cho thấy latency tốt hơn ở `c=1`, `c=5` và RSS tiến trình thấp hơn ở `c=2`, `c=5`, trong khi cả hai model đều bị giới hạn thông lượng quanh `2.1–2.6 RPS` do CPU 1 worker.
- **Kiến nghị kỹ thuật:**
  - Nếu triển khai thực tế cần throughput cao hơn `~2.5 RPS`, cần thử nghiệm tăng số worker Uvicorn (trên máy đủ RAM), tách riêng máy client/server khi benchmark, hoặc chuyển sang GPU/execution provider phù hợp.
  - Để đánh giá ngưỡng bão hòa thực tế cho `c >= 8` (đặc biệt với MBF), cần lặp lại phép thử trên môi trường server độc lập có RAM dư dả thay vì máy phát triển 8 GB RAM.
