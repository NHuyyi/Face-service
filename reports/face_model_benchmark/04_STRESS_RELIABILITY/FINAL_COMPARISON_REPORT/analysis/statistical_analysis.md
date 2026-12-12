# PHÂN TÍCH THỐNG KÊ HIỆU NĂNG & ĐỘ TIN CẬY (STATISTICAL ANALYSIS)

**Phạm vi dữ liệu hợp lệ để so sánh đối xứng:** Concurrency `1`, `2`, `5` (cả R50 và MBF đều `COMPLETED`, `0%` error rate, Uvicorn `--workers 1`, `CPUExecutionProvider`, `detector=retinaface`, `include_192=false`).

---

## 1. Xu Hướng Latency Theo Concurrency

| Concurrency | R50 Avg / P50 / P95 / P99 (ms) | MBF Avg / P50 / P95 / P99 (ms) | Chênh lệch MBF vs R50 (Avg / P50 / P95 / P99) |
|---:|---|---|---|
| `1` | `483.78` / `511.21` / `619.64` / `705.40` | `384.19` / `354.06` / `521.91` / `580.30` | `-20.59%` / `-30.74%` / `-15.77%` / `-17.74%` |
| `2` | `778.96` / `696.48` / `1140.94` / `1550.82` | `883.10` / `905.54` / `1299.34` / `1485.00` | `+13.37%` / `+30.02%` / `+13.88%` / `-4.24%` |
| `5` | `2297.06` / `2273.89` / `3282.94` / `4328.30` | `1953.57` / `1849.90` / `3036.59` / `3943.36` | `-14.95%` / `-18.65%` / `-7.50%` / `-8.89%` |

- **Xu hướng chung:** Khi concurrency tăng từ `1` → `2` → `5`, latency tăng gần tuyến tính theo hệ số đồng thời (do Uvicorn chỉ có **1 worker** CPU-bound; các request đồng thời phải xếp hàng hoặc chia sẻ thread CPU trong ONNX Runtime):
  - R50 P50 tăng `511.21 ms` (`c=1`) → `696.48 ms` (`c=2`, `×1.36`) → `2,273.89 ms` (`c=5`, `×4.45`).
  - MBF P50 tăng `354.06 ms` (`c=1`) → `905.54 ms` (`c=2`, `×2.56`) → `1,849.90 ms` (`c=5`, `×5.22`).
- **So sánh R50 vs MBF:**
  - Tại `c=1` và `c=5`, MBF có latency thấp hơn R50 đáng kể (`Avg` thấp hơn `20.59%` ở `c=1` và `14.95%` ở `c=5`; `P95` thấp hơn `15.77%` và `7.50%`).
  - Tại `c=2`, R50 lại nhanh hơn MBF ở `Avg` (`-13.37%` theo chiều ngược lại) và `P50`, trong khi `P99` của MBF vẫn thấp hơn nhẹ (`1,485.00 ms` vs `1,550.82 ms`). Sự dao động tại `c=2` cho thấy ảnh hưởng của nhiễu tải nền OS / RAM (`Host CPU max` của MBF ở `c=2` đạt `92.3%` vs `85.6%` của R50) trên máy thử nghiệm dùng chung.

---

## 2. Xu Hướng Throughput (RPS)

- **R50:** `2.0665 RPS` (`c=1`) → `2.5607 RPS` (`c=2`) → `2.1554 RPS` (`c=5`).
- **MBF:** `2.6024 RPS` (`c=1`) → `2.2590 RPS` (`c=2`) → `2.5380 RPS` (`c=5`).
- **Nhận xét:** Throughput **không tăng tỷ lệ thuận** với concurrency mà dao động quanh trần ~`2.1–2.6 RPS` ngay từ `c=1–2`. Nguyên nhân trực tiếp là kiến trúc `1 worker` trên CPU (`6` physical / `12` logical cores): chỉ một lượng hữu hạn phép tính RetinaFace + ArcFace chạy song song hiệu quả; tăng concurrency từ `2` lên `5` chủ yếu làm tăng hàng đợi và context-switching thay vì tăng RPS.

---

## 3. Tỷ Lệ Lỗi & Sự Cố

- Ở cả `c=1, 2, 5`, cả R50 và MBF đều đạt **0.0% error rate** (`0` timeout, `0` connection error, `0` HTTP 4xx/5xx, `0` invalid embedding).
- Ở **`r50 c=8`** (lượt bị gián đoạn): sau `360` request thành công (`160.391s`), xảy ra `15` lỗi `connection_error` (`http_status=0`, error rate `4.0%`), kích hoạt `safety_stop_consecutive_connection_errors (5)` và `GET /health` sau lượt chạy thất bại (`status=0`). Mức `c=8` cho MBF không được chạy theo phạm vi Phase 3 MBF.

---

## 4. Mức Sử Dụng CPU & RAM

- **Uvicorn CPU (`PID` đơn lẻ):** Ở cả R50 và MBF, Uvicorn CPU trung bình đạt `647%–692%` (tổng trên nhiều logical cores, tương đương ~`6.5–6.9` cores), đỉnh `701%–765%`, cho thấy pipeline RetinaFace + recognition khai thác gần tối đa tài nguyên CPU khả dụng của máy.
- **Uvicorn RSS (bộ nhớ tiến trình):**
  - Ở `c=2` và `c=5`, RSS trung bình của MBF (`272.19 MB` và `260.77 MB`) thấp hơn rõ rệt so với R50 (`419.10 MB` và `419.56 MB`). Lưu ý ở `c=1` (lượt đầu tiên của mỗi tiến trình Uvicorn), RSS của MBF cao hơn (`455.62 MB`, max `563.36 MB`) trước khi ổn định ở `~261–272 MB` ở `c=2, 5`.
- **Host RAM:** Toàn bộ các lượt chạy đều diễn ra trên máy `7.19 GB` RAM với mức RAM nền rất cao (`85%–90%`). Đỉnh Host RAM ở MBF `c=5` đạt `94.7%` (RAM khả dụng tối thiểu `387.59 MB`), tiệm cận sát ngưỡng khẩn cấp `95.0%` / `350 MB`.

---

## 5. Kết Luận Thống Kê Trong Phạm Vi Dữ Liệu

- Với cấu hình hiện tại (`1 worker`, `CPUExecutionProvider`, `detector=retinaface`), cả R50 và MBF đều **ổn định 100% đến mức `concurrency=5`** (`0%` error rate).
- MBF cho thấy lợi thế về **latency ở `c=1` và `c=5`** cũng như **mức tiêu thụ RSS thấp hơn ở `c=2` và `c=5`**, nhưng chưa đủ dữ liệu ở `c=8, 10` và có dao động tại `c=2` do nhiễu tải nền trên máy đơn `8 GB` RAM, nên **không kết luận tuyệt đối mô hình nào vượt trội ở mọi mức tải**.
