# HƯỚNG DẪN SỬ DỤNG DASHBOARD & BIỂU ĐỒ STRESS TEST

Tài liệu này hướng dẫn cách mở, đọc và trình bày bộ trực quan hóa cho kết quả Stress Test & Reliability của **Face-service (R50 vs MBF)**.

---

## 1. Danh Sách File Dashboard

- **Excel Dashboard tương tác:** [`STRESS_TEST_DASHBOARD.xlsx`](STRESS_TEST_DASHBOARD.xlsx)
- **Thư mục biểu đồ PNG độ phân giải cao (`charts/dashboard/`):**
  - `latency_p50_comparison.png` (`1680×945`) — P50 Latency (`C=1, 2, 5`)
  - `latency_p95_comparison.png` (`1680×945`) — P95 Latency (`C=1, 2, 5`)
  - `latency_p99_comparison.png` (`1680×945`) — P99 Latency (`C=1, 2, 5`)
  - `throughput_rps_comparison.png` (`1680×945`) — Throughput RPS (`C=1, 2, 5`)
  - `error_rate_comparison.png` (`1725×945`) — Error Rate (`C=1, 2, 5`, `R50 C=8` Safety Stop, `C=10` chưa chạy)
  - `uvicorn_cpu_comparison.png` (`1725×945`) — Uvicorn Process CPU Avg/Max (%)
  - `ram_uvicorn_rss_comparison.png` (`1680×945`) — Uvicorn Process RSS Avg/Max (MB)
  - `ram_host_memory_comparison.png` (`1800×930`) — Host RAM Max (%) & Available RAM Min (MB)
  - `reliability_summary.png` (`1830×930`) — Tổng hợp Total/Success/Failed Requests & Error Rate

---

## 2. Ý Nghĩa Từng Sheet Trong `STRESS_TEST_DASHBOARD.xlsx`

1. **`Dashboard`:** Trang tổng hợp cho mentor — gồm thông tin môi trường, bảng KPI tham chiếu công thức từ các sheet dữ liệu, và **6 biểu đồ Excel gốc** (P50, P95, Throughput RPS, Error Rate, Uvicorn CPU, Uvicorn RSS).
2. **`Latency`:** Bảng đầy đủ Min, Avg, P50, P95, P99, Max (ms) theo từng model và concurrency, kèm bảng nguồn cho biểu đồ `C=1, 2, 5`. Các mức chưa chạy (`R50 C=10`, `MBF C=8, 10`) được để trống (`blank`), **không điền `0`**.
3. **`Throughput`:** Số request, thời gian chạy thực tế (`Elapsed`), `Total RPS` và `Successful RPS`.
4. **`Reliability`:** `Total`, `Successful`, `Failed`, `Error Rate (%)`, phân bố HTTP Status và `Stop Reason`.
5. **`Resources`:** Uvicorn Process CPU/RSS và Host CPU/RAM/Available RAM.
6. **`Locust Pilot`:** Dữ liệu tham chiếu lịch sử của Locust Pilot Phase 2 (`2` users, `wait_time 1–2s`), tách riêng hoàn toàn khỏi Official Asyncio.

---

## 3. Cách Đọc Các Chỉ Số Chính

- **P50 / P95 / P99 Latency (ms):** Độ trễ mà `50%`, `95%`, `99%` số request hoàn thành nhanh hơn hoặc bằng mức đó. P95 và P99 phản ánh trải nghiệm đuôi chậm khi hàng đợi tăng ở `C=5`.
- **RPS (Requests Per Second):** Tổng số request xử lý mỗi giây. Trên cấu hình `1` worker CPU, RPS đạt trần quanh `2.07–2.60 RPS` ngay từ `C=1–2`; tăng concurrency lên `5` chỉ làm tăng latency.
- **Error Rate (%):** Ở `C=1, 2, 5`, cả hai model đều đạt `0.0%` lỗi. Tại `R50 C=8`, xuất hiện `15` lỗi kết nối (`4.0%`), kích hoạt `safety_stop_consecutive_connection_errors (5)` và `/health` sau chạy thất bại.
- **Uvicorn CPU (%):** Đo theo `psutil` trên tiến trình Python Uvicorn (tổng `%` trên `12` logical cores, nên mức `~650%–692%` tương đương sử dụng ~`6.5–6.9` cores). Không nhầm với `Host CPU (%)` (`0–100%` toàn máy).
- **Uvicorn RSS (MB) vs Host RAM (%):** `RSS` là RAM riêng của tiến trình Uvicorn (`~261–456 MB` với MBF, `~419–499 MB` với R50 ở `C=1, 2, 5`). `Host RAM (%)` và `Available RAM Min (MB)` phản ánh toàn máy `7.19 GB` RAM (đỉnh `94.7%` / còn `387.59 MB` ở MBF `C=5`).

---

## 4. Giới Hạn Dữ Liệu Cần Lưu Ý

- Không gộp **Locust Pilot** (`wait_time 1–2s`) với **Official Asyncio** (closed-loop không nghỉ).
- `R50 C=8` là lượt bị gián đoạn (dữ liệu summary lấy từ `one_shot_manifest.json`), không phải lượt hoàn thành.
- `MBF C=8, C=10` và `R50 C=10` chưa chạy, nên chưa xác định được ngưỡng bão hòa thực tế cho môi trường production.

---

## 5. Hướng Dẫn Mở Và Sử Dụng File Excel

- Mở `STRESS_TEST_DASHBOARD.xlsx` bằng Microsoft Excel (hoặc LibreOffice Calc).
- Bắt đầu tại sheet **`Dashboard`** để xem nhanh KPI và 6 biểu đồ; nhấp vào từng biểu đồ nếu cần phóng to hoặc chỉnh tiêu đề/màu sắc trực tiếp trong Excel.
- Khi cần kiểm tra số liệu chi tiết từng lượt chạy, chuyển sang các sheet **`Latency`**, **`Throughput`**, **`Reliability`**, **`Resources`**, hoặc dùng bộ lọc (AutoFilter) ở hàng tiêu đề.
