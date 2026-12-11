# BÁO CÁO TRIỂN KHAI CÔNG CỤ ASYNCIO STRESS TEST (PHASE A–C)
## Face-service R50 vs MBF – Single-Machine 8 GB RAM

**Ngày hoàn thành:** 2026-12-11  
**Trạng thái:** **COMPLETED (Offline Validated)** — Đã dừng đúng quy định sau Phase C, **không** chạy Pilot API, **không** chạy Official Stress Test, **không** thay đổi logic Face-service.

---

## 1. Git Baseline Trước / Sau

- **Branch:** `main`
- **HEAD commit:** `36ea9c43744295078abb6ac050d7a87b01503f74` (`36ea9c4 Merge pull request #21 from NHuyyi/feature/threshold-calibration`)
- **`git diff --stat` (trước và sau không đổi):** `.gitignore | 2 +-` (thay đổi có sẵn từ trước)
- **Bảo toàn nguyên vẹn:** `app/`, `tests/`, `models/`, `.venv/`, `.gitignore`, `locustfile.py`, dữ liệu Pilot Phase 2 (`results/pilot_*.csv`, `resources_*.csv`) và báo cáo Phase 0–3.1.

---

## 2. Các File Đã Tạo Mới (`reports/face_model_benchmark/04_STRESS_RELIABILITY/`)

- `benchmark/async_benchmark_utils.py` — Module thuần xử lý dataset manifest, response validation, tính percentile, tổng hợp metrics, safety guard và xuất CSV/JSON.
- `benchmark/concurrent_api_stress.py` — Công cụ CLI Asyncio + `aiohttp` + `psutil` tạo tải đồng thời có kiểm soát cho `POST /v1/embeddings`.
- `benchmark/requirements-async-benchmark.txt` — Ghi nhận `aiohttp==3.14.5`, `psutil==7.2.2` (cài riêng trong `.venv-benchmark`, không cài vào `.venv` của Face-service).
- `benchmark/async_stress_config.example.json` — Cấu hình mẫu an toàn cho máy 8 GB RAM (`concurrency=2`, `duration=180s`, `max_start_ram=80%`, `stop_ram=90%`).
- `benchmark/README_ASYNC_STRESS.md` — Hướng dẫn chạy PowerShell và mẫu bảng tổng hợp R50 vs MBF (tách biệt với Locust Pilot cũ).
- `results/async/.gitkeep` — Thư mục lưu kết quả từng lượt chạy (`<model>_<timestamp>/`).
- `PHASE_ASYNC_IMPLEMENTATION_REPORT.md` — Báo cáo này.

---

## 3. Thiết Kế Kỹ Thuật & Mô Phỏng Concurrent Requests

- **Giới hạn đồng thời chặt chẽ:** Sử dụng `asyncio.Semaphore(concurrency)` kết hợp đúng `concurrency` worker coroutines (tùy chọn `--spawn-rate` ramp-up) và `aiohttp.TCPConnector(limit=concurrency, limit_per_host=concurrency)` + `aiohttp.ClientTimeout(total=timeout)`. Không sinh hàng nghìn task không kiểm soát.
- **Phân tách rõ chỉ số đồng thời:** Ghi nhận riêng `configured_concurrency`, `actual_peak_concurrency` (đỉnh `active_requests` đo thực tế), `completed_requests`, `failed_requests`.
- **An toàn tài nguyên & Cleanup:** Preflight từ chối chạy nếu `Host RAM > max_start_ram` (`80%`); trong khi chạy, nếu `Host RAM >= stop_ram` (`90%`), `5` connection errors liên tiếp hoặc `15` failures liên tiếp, `stop_event` được kích hoạt để dừng an toàn, đóng `ClientSession`/`TCPConnector` và vẫn xuất đầy đủ `requests.csv`, `resources.csv`, `summary.json`, `execution.log`.

---

## 4. Cách Tính Latency, RPS, Error Rate & Phân Loại Lỗi

- **Latency (đơn vị `ms`):** Đo từng request bằng `time.perf_counter()` (`min`, `max`, `average`, `p50`, `p95`, `p99`). Các phân vị P50/P95/P99 tính bằng **nội suy tuyến tính** (`idx = (n - 1) * p / 100`, `lo + (hi - lo) * frac`) trên mảng latency thực tế; trả `null` nếu chưa có request nào.
- **Throughput:** `total_rps = total_requests / actual_elapsed_s`, `successful_rps = successful_requests / actual_elapsed_s`.
- **Phân loại response (`validate_embedding_response`):** Chỉ HTTP `200` + JSON hợp lệ + đúng `model` + `dim == 512` + `512` số hữu hạn mới là `success`. Mọi HTTP `4xx` (kể cả `422` trên ảnh hợp lệ `verified_single_face`) được phân loại là `http_4xx` và tính vào `failed` — **không** gán là `expected_validation`.

---

## 5. Cách Giám Sát CPU / RAM (`psutil`)

- Vòng lặp `resource_monitor_loop` chạy bất đồng bộ theo chu kỳ `--monitor-interval` (mặc định `2s`), lấy riêng:
  - **Uvicorn PID** (`--uvicorn-pid` truyền tường minh, không tự đoán PID script/Locust): `uvicorn_cpu_pct`, `uvicorn_rss_mb`. Nếu PID có process con (`children(recursive=True)`), ghi rõ cảnh báo `has_children=...` và chỉ theo dõi PID được chỉ định, không cộng trùng parent/child.
  - **Host:** `host_cpu_pct`, `host_ram_pct`, `host_ram_used_mb`, `host_ram_avail_mb`.

---

## 6. Kết Quả Offline Validation (Phase B)

Toàn bộ kiểm tra chạy hoàn toàn offline trong `.venv-benchmark` (không gọi API Face-service, không E2E):
1. `py_compile` trên `async_benchmark_utils.py` và `concurrent_api_stress.py`: **PASS**.
2. `concurrent_api_stress.py --help` & `resolve_config` (JSON config + reject `--concurrency 0`): **PASS**.
3. `load_verified_dataset` đọc `dataset_manifest.csv`: nạp đúng `24` ảnh `verified_single_face`, kiểm tra tồn tại trên đĩa: **PASS**.
4. `validate_embedding_response`: kiểm chứng `200` valid, `422` trên ảnh hợp lệ → `http_4xx`, `500` → `http_5xx`, JSON hỏng, sai `model`, sai `dim`, `NaN`: **PASS**.
5. `percentile` & `compute_summary` + xuất `requests.csv`, `resources.csv`, `summary.json` vào thư mục tạm: **PASS**.
6. `evaluate_safety_stop`: kích hoạt đúng với mock RAM `90%`, `5` connection errors liên tiếp, `15` failures liên tiếp: **PASS**.
7. Mock `asyncio.Semaphore(3)` (`actual_peak == 3`) & `CancelledError` cleanup: **PASS**.

---

## 7. Những Giới Hạn Đã Biết

1. Chưa chạy thử trên Uvicorn thật (theo quy định dừng của Phase triển khai).
2. Khi Face-service dùng 1 worker chạy ONNX sync trong `async def`, tăng concurrency lên cao sẽ gây xếp hàng tại event loop của Uvicorn và làm tăng latency tuyến tính.
3. Trên máy 8 GB RAM, nếu mở đồng thời IDE nặng + Uvicorn + stress script, Host RAM có thể vượt 80% dẫn đến Preflight BLOCKED.

---

## 8. Xác Nhận An Toàn Tuyệt Đối

- **Không sửa** bất kỳ logic, route, model, preprocessing, threshold, config hay `.gitignore` nào của `Face-service`.
- **Không cài** package vào `.venv` của `Face-service`.
- **Không gửi** bất kỳ request nào tới API, không khởi động/dừng Uvicorn và không chạy benchmark thực tế.

---

## 9. Hướng Dẫn Chạy Thủ Công Sau Khi Được Phê Duyệt

1. Đảm bảo Uvicorn đang chạy (`--host 127.0.0.1 --port 8000 --workers 1`) và `Host RAM <= 80%`.
2. Lấy PID Uvicorn và chạy tuần tự R50 trước, MBF sau:
   ```powershell
   $base = "reports\face_model_benchmark\04_STRESS_RELIABILITY"
   $py = "$base\benchmark\.venv-benchmark\Scripts\python.exe"
   $uvPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object -First 1).OwningProcess

   & $py "$base\benchmark\concurrent_api_stress.py" --model r50 --concurrency 2 --duration 180 --uvicorn-pid $uvPid
   & $py "$base\benchmark\concurrent_api_stress.py" --model mbf --concurrency 2 --duration 180 --uvicorn-pid $uvPid
   ```
3. Kết quả từng lượt được lưu riêng tại `results/async/<model>_<timestamp>/`.
