# Hướng Dẫn Sử Dụng Công Cụ Asyncio Stress Test (`concurrent_api_stress.py`)

Công cụ sử dụng **Python `asyncio` + `aiohttp` + `psutil`** để mô phỏng tải đồng thời lên `POST /v1/embeddings` trên máy cấu hình 8 GB RAM, thay thế Locust cho Official Stress Test khi được phê duyệt.

## 1. Môi trường chạy
Sử dụng lại môi trường ảo benchmark đã cài `aiohttp==3.14.5` và `psutil==7.2.2`:
```powershell
.\reports\face_model_benchmark\04_STRESS_RELIABILITY\benchmark\.venv-benchmark\Scripts\Activate.ps1
```

## 2. Xác minh Uvicorn PID & Chạy mẫu bằng PowerShell *(chỉ chạy sau khi được phê duyệt)*

Trước khi chạy, **bắt buộc** xác minh đúng PID Uvicorn (và kiểm tra process tree xem có process con hay không):

```powershell
$base = "reports\face_model_benchmark\04_STRESS_RELIABILITY"
$py = "$base\benchmark\.venv-benchmark\Scripts\python.exe"

# 1. Lấy PID đang LISTEN cổng 8000 và kiểm tra process tree (CommandLine phải là uvicorn app.main:app --workers 1)
$uvPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object -First 1).OwningProcess
Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -eq $uvPid -or $_.ParentProcessId -eq $uvPid } | Select-Object ProcessId, ParentProcessId, CommandLine | Format-List

# (Nếu server bật API_KEY)
# $env:FACE_SERVICE_API_KEY = "<YOUR_API_KEY>"

# 2. Chạy R50 trước (bắt buộc truyền --uvicorn-pid; tool sẽ preflight PID và RAM <= 80%)
& $py "$base\benchmark\concurrent_api_stress.py" `
  --model r50 --concurrency 2 --duration 180 --spawn-rate 1 --timeout 30 `
  --uvicorn-pid $uvPid --detector retinaface --include-192 false

# 3. Chờ hệ thống ổn định, sau đó chạy MBF với cấu hình tương đương
& $py "$base\benchmark\concurrent_api_stress.py" `
  --model mbf --concurrency 2 --duration 180 --spawn-rate 1 --timeout 30 `
  --uvicorn-pid $uvPid --detector retinaface --include-192 false
```

Mỗi lần chạy tự tạo thư mục riêng tại `results/async/<model>_<timestamp>/` gồm `requests.csv`, `resources.csv`, `summary.json`, `execution.log`.

---

## 3. Mẫu Báo Cáo Tổng Hợp R50 vs MBF (Asyncio Stress)

> **Lưu ý:** Không so sánh trực tiếp số liệu **Locust Pilot cũ** với **Asyncio Stress mới** nếu số users, thời lượng hoặc điều kiện RAM nền không tương đương.

| Chỉ số | R50 (Asyncio) | MBF (Asyncio) | Ghi chú |
|---|---:|---:|---|
| Configured / Actual Peak Concurrency | | | |
| Total / Successful / Failed Requests | | | |
| Error Rate (%) | | | |
| Total / Successful RPS | | | |
| Avg / P50 / P95 / P99 Latency (ms) | | | |
| Uvicorn Avg / Peak CPU (%) | | | |
| Uvicorn Avg / Peak RSS (MB) | | | |
| Host RAM Peak (%) & Stop Reason | | | |
