# BÁO CÁO PHASE 6 – TRỰC QUAN HÓA DỮ LIỆU CSV & EXCEL DASHBOARD

**Dự án:** Face-service (`F:\Project_HKDN\Project_HKDN\Face-service`)  
**Phạm vi:** Tạo bộ biểu đồ PNG độ phân giải cao và `STRESS_TEST_DASHBOARD.xlsx` từ 5 file CSV trong `FINAL_COMPARISON_REPORT/data/`

---

## 1. Git Baseline Trước Và Sau

- **Trước khi thực hiện:**
  - Branch: `main`
  - HEAD: `36ea9c43744295078abb6ac050d7a87b01503f74` (`36ea9c4 Merge pull request #21 from NHuyyi/feature/threshold-calibration`)
  - `git status --short`: `M .gitignore`, `?? models/*.onnx`, `?? reports/face_model_benchmark/`
  - `git diff --stat`: `.gitignore | 2 +-`
- **Sau khi hoàn thành:**
  - Branch, HEAD và `.gitignore` giữ nguyên hoàn toàn. Không có thay đổi nào ngoài `reports/face_model_benchmark/04_STRESS_RELIABILITY/`. Không sử dụng `git reset`, `git clean`, `git stash`, `git checkout`, `git restore`, `commit` hay `push`.

---

## 2. Danh Sách File Đã Tạo

1. `FINAL_COMPARISON_REPORT/STRESS_TEST_DASHBOARD.xlsx` (`18,769` bytes) — Workbook Excel Dashboard tương tác.
2. `FINAL_COMPARISON_REPORT/DASHBOARD_README.md` — Tài liệu hướng dẫn đọc và sử dụng Dashboard.
3. `FINAL_COMPARISON_REPORT/charts/dashboard/` — `9` biểu đồ PNG độc lập độ phân giải `>= 1680×930`.
4. `PHASE_6_VISUALIZATION_REPORT.md` — Báo cáo hoàn thành Phase 6 (file này).

---

## 3. Danh Sách Biểu Đồ PNG Đã Tạo (`charts/dashboard/`)

| STT | File PNG | Kích thước (px) | Nội dung trực quan hóa |
|---:|---|---:|---|
| 1 | `latency_p50_comparison.png` | `1680 × 945` | P50 Latency (ms) R50 vs MBF tại `C=1, 2, 5` |
| 2 | `latency_p95_comparison.png` | `1680 × 945` | P95 Latency (ms) R50 vs MBF tại `C=1, 2, 5` |
| 3 | `latency_p99_comparison.png` | `1680 × 945` | P99 Latency (ms) R50 vs MBF tại `C=1, 2, 5` |
| 4 | `throughput_rps_comparison.png` | `1680 × 945` | Throughput (RPS) R50 vs MBF tại `C=1, 2, 5` |
| 5 | `error_rate_comparison.png` | `1725 × 945` | Error Rate (%) phân biệt `0.0%` (`C=1, 2, 5`), `4.0%` Safety Stop (`R50 C=8`) và chưa chạy |
| 6 | `uvicorn_cpu_comparison.png` | `1725 × 945` | Uvicorn Process CPU Avg & Max (`%`, `psutil` multi-core) tại `C=1, 2, 5` |
| 7 | `ram_uvicorn_rss_comparison.png` | `1680 × 945` | Uvicorn Process RSS Avg & Max (`MB`) tại `C=1, 2, 5` |
| 8 | `ram_host_memory_comparison.png` | `1800 × 930` | Host RAM Max (`%`, ngưỡng `95%`) & Available RAM Min (`MB`, ngưỡng `350 MB`) |
| 9 | `reliability_summary.png` | `1830 × 930` | Tổng hợp Total / Successful / Failed Requests & Error Rate |

---

## 4. Số Lượng Sheet Và Chart Trong Workbook Excel

- **Tổng số sheet:** `6` (`Dashboard`, `Latency`, `Throughput`, `Reliability`, `Resources`, `Locust Pilot`).
- **Tổng số biểu đồ Excel gốc (editable, tham chiếu trực tiếp tới sheet dữ liệu):** `6` biểu đồ trên sheet `Dashboard`:
  1. `P50 Latency (ms) — R50 vs MBF` (nguồn `Latency!A14:C17`)
  2. `P95 Latency (ms) — R50 vs MBF` (nguồn `Latency!A14,D14:E17`)
  3. `Throughput (RPS) — R50 vs MBF` (nguồn `Throughput!A14:C17`)
  4. `Error Rate (%) — R50 vs MBF (R50 C=8 Safety Stop)` (nguồn `Reliability!A14:C18`)
  5. `Uvicorn Process CPU Avg & Max (%)` (nguồn `Resources!A12:E15`)
  6. `Uvicorn Process RSS Avg & Max (MB)` (nguồn `Resources!A12,F12:I15`)

---

## 5. Kết Quả Đối Chiếu CSV Và Excel

- Đã mở lại `STRESS_TEST_DASHBOARD.xlsx` bằng `openpyxl` để xác nhận đủ `6` sheet và `6` chart.
- Kiểm tra tính nhất quán trên toàn bộ các lượt chạy: `total_requests == successful_requests + failed_requests` và `error_rate_pct` khớp tuyệt đối.
- Các mức chưa chạy (`R50 C=10`, `MBF C=8`, `MBF C=10`) được để trống (`None`/blank) trong Excel, không quy về `0`.
- Locust Pilot được tách riêng tại sheet `Locust Pilot`, không gộp với Official Asyncio.

---

## 6. Xác Nhận Dữ Liệu Gốc Không Bị Thay Đổi

SHA-256 (16 ký tự đầu) của 5 file CSV trong `FINAL_COMPARISON_REPORT/data/` trước và sau Phase 6 hoàn toàn trùng khớp:
- `async_mbf_summary.csv`: `96b7b0adc0fca51a`
- `async_r50_summary.csv`: `f5d073983c6cb775`
- `locust_pilot_comparison.csv`: `a4cb8f7cdba46b0c`
- `r50_mbf_comparison.csv`: `34301c2c2db2ee9a`
- `resource_comparison.csv`: `188962f529d571fb`

Không thay đổi `app/`, `tests/`, `models/`, `.venv/`, `.gitignore`, hay dữ liệu `results/` gốc.

---

## 7. Giới Hạn Còn Tồn Tại

- Các biểu đồ và Dashboard phản ánh dữ liệu thực tế trên máy đơn `7.19 GB` RAM (`1` worker Uvicorn CPU), chỉ hoàn thành đối xứng đến `C=5` (`MBF C=8, C=10` và `R50 C=10` chưa có dữ liệu; `R50 C=8` bị ngắt bởi safety stop và chỉ có summary trong `one_shot_manifest.json`).
- Chưa xác định được ngưỡng chịu tải tối đa cho môi trường production.
