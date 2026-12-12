# FINAL COMPARISON REPORT – FACE-SERVICE R50 VS MBF (STRESS & RELIABILITY)

Thư mục này chứa bộ báo cáo tổng hợp cuối cùng (Phase 4) cho nhiệm vụ Stress Test & Reliability của `Face-service`, không làm thay đổi dữ liệu gốc tại `../results/`.

## Cấu trúc thư mục

- [`FINAL_STRESS_TEST_REPORT.md`](FINAL_STRESS_TEST_REPORT.md): Báo cáo kỹ thuật tổng hợp chính bằng tiếng Việt.
- `data/`:
  - [`locust_pilot_comparison.csv`](data/locust_pilot_comparison.csv): Tổng hợp riêng Locust Pilot Phase 2 (R50 và MBF, `2` users, `wait_time 1–2s`).
  - [`async_r50_summary.csv`](data/async_r50_summary.csv): Toàn bộ lượt chạy Asyncio R50 (`c=1, 2, 5` hoàn thành; `c=8` bị gián đoạn do safety stop).
  - [`async_mbf_summary.csv`](data/async_mbf_summary.csv): Toàn bộ lượt chạy Asyncio MBF (`c=1, 2, 5` hoàn thành).
  - [`r50_mbf_comparison.csv`](data/r50_mbf_comparison.csv): Bảng so sánh R50 vs MBF theo từng mức concurrency (`c=1, 2, 5, 8, 10`), phân biệt rõ trạng thái hoàn thành, gián đoạn và chưa chạy.
  - [`resource_comparison.csv`](data/resource_comparison.csv): So sánh CPU/RAM của Uvicorn và toàn máy.
- `charts/`:
  - [`latency_comparison.png`](charts/latency_comparison.png): Latency P50/P95/P99 theo concurrency (`c=1, 2, 5`).
  - [`throughput_comparison.png`](charts/throughput_comparison.png): Throughput (RPS) theo concurrency (`c=1, 2, 5`).
  - [`error_rate_comparison.png`](charts/error_rate_comparison.png): Tỷ lệ lỗi (%) theo concurrency (bao gồm `r50 c=8` được gắn nhãn bị gián đoạn).
  - [`cpu_comparison.png`](charts/cpu_comparison.png): Uvicorn CPU & Host CPU theo concurrency (`c=1, 2, 5`).
  - [`ram_comparison.png`](charts/ram_comparison.png): Uvicorn RSS & Host RAM (%) theo concurrency (`c=1, 2, 5`).
- `analysis/`:
  - [`statistical_analysis.md`](analysis/statistical_analysis.md): Phân tích xu hướng thống kê latency, RPS, lỗi và CPU/RAM.
  - [`data_validation_report.md`](analysis/data_validation_report.md): Báo cáo kiểm tra chéo CSV/JSON/log và ghi nhận dữ liệu thiếu/bất thường.
