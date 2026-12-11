# HƯỚNG DẪN CHẠY OFFICIAL STRESS TEST ĐỘC LẬP (KHÔNG CẦN MỞ IDE)
## Face-service R50 vs MBF – PowerShell Standalone Execution Guide

**Mục đích:** Hướng dẫn chạy Official Stress Test hoàn toàn bằng PowerShell sau khi đóng Antigravity IDE (giải phóng ~2 GB RAM trên máy 8 GB RAM), tái sử dụng nguyên vẹn `locustfile.py`, `resource_monitor.py` và `dataset_manifest.csv` hiện có.

**Quy tắc an toàn:**
- Chạy **tuần tự**: Hoàn tất toàn bộ **R50 trước**, kiểm tra ổn định rồi mới chạy **MBF sau**. Không chạy hai model đồng thời.
- Luôn lưu kết quả vào `results/official_stress/...`, **không ghi đè** các file Pilot trong `results/`.
- Dừng ngay lượt đang chạy nếu **Host RAM >= 90%**, Uvicorn mất kết nối, hoặc timeout liên tục.

---

## 1. Chuẩn bị & Khởi động Uvicorn (Terminal 1 – giữ mở suốt buổi test)

Mở **PowerShell #1** tại `F:\Project_HKDN\Project_HKDN\Face-service` *(đã đóng IDE và các ứng dụng nặng khác)*:

```powershell
cd F:\Project_HKDN\Project_HKDN\Face-service

# (Nếu dùng API_KEY, set biến môi trường trước khi chạy; nếu không bật thì bỏ qua dòng này)
# $env:API_KEY = "<YOUR_API_KEY>"

# Khởi động Uvicorn local với ĐÚNG 1 worker, KHÔNG bật --reload
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

*(Nếu Uvicorn đã đang chạy sẵn từ trước với `--workers 1`, không cần khởi động lại).*

---

## 2. Preflight Thủ Công (Terminal 2)

Mở **PowerShell #2** tại `F:\Project_HKDN\Project_HKDN\Face-service`:

```powershell
cd F:\Project_HKDN\Project_HKDN\Face-service
$py = ".\reports\face_model_benchmark\04_STRESS_RELIABILITY\benchmark\.venv-benchmark\Scripts\python.exe"

# 1. Kiểm tra RAM toàn máy (PHẢI <= 80%, khuyến nghị <= 75%) và CPU nền
& $py -c "import psutil; psutil.cpu_percent(0.5); c=psutil.cpu_percent(0.5); vm=psutil.virtual_memory(); print(f'Host CPU={c:.1f}%, Host RAM={vm.percent:.1f}% (avail={vm.available/(1024**3):.2f}GB / total={vm.total/(1024**3):.2f}GB)')"

# 2. Kiểm tra /health (PHẢI trả HTTP 200)
& $py -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5).read().decode())"

# 3. Lấy đúng PID của Uvicorn và kiểm tra KHÔNG có process con (workers=1)
$uvPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object -First 1).OwningProcess
Write-Output "UVICORN_PID = $uvPid"
Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -eq $uvPid -or $_.ParentProcessId -eq $uvPid } | Select-Object ProcessId, ParentProcessId, CommandLine | Format-List

# 4. Tạo thư mục lưu kết quả Official Stress Test (không đụng file Pilot)
New-Item -ItemType Directory -Force -Path "reports\face_model_benchmark\04_STRESS_RELIABILITY\results\official_stress\r50","reports\face_model_benchmark\04_STRESS_RELIABILITY\results\official_stress\mbf" | Out-Null
```

> **Điều kiện bắt buộc:** Chỉ tiếp tục khi `Host RAM <= 80%`, `/health` trả HTTP 200, và `$uvPid` chỉ có 1 tiến trình `--workers 1`.

---

## 3. Khởi động Resource Monitor (Terminal 3 – chạy song song)

Mở **PowerShell #3** tại `F:\Project_HKDN\Project_HKDN\Face-service`.  
Thay `<UVICORN_PID>` bằng số `$uvPid` vừa lấy ở Bước 2 (hoặc chạy lấy lại `$uvPid`):

### Lượt 1: Theo dõi tài nguyên cho R50
```powershell
cd F:\Project_HKDN\Project_HKDN\Face-service
$uvPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object -First 1).OwningProcess
.\reports\face_model_benchmark\04_STRESS_RELIABILITY\benchmark\.venv-benchmark\Scripts\python.exe `
  reports\face_model_benchmark\04_STRESS_RELIABILITY\benchmark\monitoring\resource_monitor.py `
  --pid $uvPid --interval 2 `
  --out reports\face_model_benchmark\04_STRESS_RELIABILITY\results\official_stress\r50\resources.csv
```
*(Giữ Terminal 3 chạy trong suốt các mức tải của R50; khi kết thúc R50, nhấn `Ctrl+C` ở Terminal 3 để dừng monitor R50, rồi mới chạy lệnh tương tự cho `mbf\resources.csv`).*

---

## 4. Chạy Official Stress Test Tuần Tự (Terminal 2)

### 4.1. Cấu hình biến môi trường cho R50 & Warm-up 5 request

```powershell
$base = "reports\face_model_benchmark\04_STRESS_RELIABILITY"
$py = "$base\benchmark\.venv-benchmark\Scripts\python.exe"
$locust = "$base\benchmark\.venv-benchmark\Scripts\locust.exe"
$outR50 = "$base\results\official_stress\r50"

$env:FACE_SERVICE_URL = "http://127.0.0.1:8000"
# $env:FACE_SERVICE_API_KEY = "<YOUR_API_KEY>"  # Mở comment nếu server bật API_KEY
$env:MODEL = "r50"
$env:DETECTOR = "retinaface"
$env:INCLUDE_192 = "false"
$env:REQUEST_TIMEOUT = "30"

# Warm-up 5 request cho R50 (dùng pathlib để không lỗi đường dẫn Windows)
& $py -c "
import csv, math, time, requests
from pathlib import Path
rows = [r for r in csv.DictReader(open(Path('$base/benchmark/dataset_manifest.csv'), encoding='utf-8')) if r['verification_status']=='verified_single_face'][:5]
ok = fail = 0; t0 = time.perf_counter()
for r in rows:
    with open(Path(r['relative_path']), 'rb') as f:
        resp = requests.post('http://127.0.0.1:8000/v1/embeddings?model=r50&detector=retinaface&include_192=false', files={'file': (Path(r['relative_path']).name, f, 'image/jpeg')}, timeout=30)
    d = resp.json() if resp.status_code == 200 else {}
    if resp.status_code == 200 and d.get('model') == 'r50' and d.get('dim') == 512 and len(d.get('embedding', [])) == 512 and all(math.isfinite(x) for x in d.get('embedding', [])):
        ok += 1
    else:
        fail += 1
print(f'R50 Warm-up: ok={ok}/5, fail={fail}, elapsed={time.perf_counter()-t0:.2f}s')
assert ok == 5, 'Warm-up R50 khong dat 5/5!'
"
```

### 4.2. Chạy từng mức tải R50 (chỉ tăng mức tiếp theo khi mức trước ổn định & RAM < 90%)

```powershell
# Mức 0 – Baseline: 1 user, 3 phút
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 1 -r 1 -t 3m --csv="$outR50\lvl0_1u" 2>&1 | Tee-Object -FilePath "$outR50\execution.log" -Append

# Kiểm tra RAM nhanh trước khi lên mức tiếp theo:
& $py -c "import psutil; vm=psutil.virtual_memory(); print(f'RAM={vm.percent:.1f}% avail={vm.available/(1024**3):.2f}GB')"

# Mức 1 – Stress Level 1: 2 users, 5 phút
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 2 -r 1 -t 5m --csv="$outR50\lvl1_2u" 2>&1 | Tee-Object -FilePath "$outR50\execution.log" -Append
& $py -c "import psutil; vm=psutil.virtual_memory(); print(f'RAM={vm.percent:.1f}% avail={vm.available/(1024**3):.2f}GB')"

# Mức 2 – Stress Level 2: 5 users, 5 phút
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 5 -r 1 -t 5m --csv="$outR50\lvl2_5u" 2>&1 | Tee-Object -FilePath "$outR50\execution.log" -Append
& $py -c "import psutil; vm=psutil.virtual_memory(); print(f'RAM={vm.percent:.1f}% avail={vm.available/(1024**3):.2f}GB')"

# Mức 3 – Stress Level 3: 8 users, 5 phút
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 8 -r 1 -t 5m --csv="$outR50\lvl3_8u" 2>&1 | Tee-Object -FilePath "$outR50\execution.log" -Append
& $py -c "import psutil; vm=psutil.virtual_memory(); print(f'RAM={vm.percent:.1f}% avail={vm.available/(1024**3):.2f}GB')"

# Mức 4 – Stress Level 4 (CÓ ĐIỀU KIỆN): 10 users, 5 phút — CHỈ CHẠY nếu mức 8u ổn định & RAM < 85%
# & $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 10 -r 1 -t 5m --csv="$outR50\lvl4_10u" 2>&1 | Tee-Object -FilePath "$outR50\execution.log" -Append
```

> **Chuyển tiếp sang MBF:**  
> 1. Kiểm tra `/health` (`urllib.request.urlopen('http://127.0.0.1:8000/health')`).  
> 2. Ở Terminal 3, nhấn `Ctrl+C` dừng `resources.csv` của R50, sau đó chạy lại `resource_monitor.py` ghi ra `results\official_stress\mbf\resources.csv`.  
> 3. Đợi 15–30 giây cho CPU/RAM lắng xuống rồi chạy phần MBF bên dưới.

### 4.3. Cấu hình MBF, Warm-up 5 request & Chạy từng mức tải MBF

```powershell
$outMbf = "$base\results\official_stress\mbf"
$env:MODEL = "mbf"

# Warm-up 5 request cho MBF
& $py -c "
import csv, math, time, requests
from pathlib import Path
rows = [r for r in csv.DictReader(open(Path('$base/benchmark/dataset_manifest.csv'), encoding='utf-8')) if r['verification_status']=='verified_single_face'][:5]
ok = fail = 0; t0 = time.perf_counter()
for r in rows:
    with open(Path(r['relative_path']), 'rb') as f:
        resp = requests.post('http://127.0.0.1:8000/v1/embeddings?model=mbf&detector=retinaface&include_192=false', files={'file': (Path(r['relative_path']).name, f, 'image/jpeg')}, timeout=30)
    d = resp.json() if resp.status_code == 200 else {}
    if resp.status_code == 200 and d.get('model') == 'mbf' and d.get('dim') == 512 and len(d.get('embedding', [])) == 512 and all(math.isfinite(x) for x in d.get('embedding', [])):
        ok += 1
    else:
        fail += 1
print(f'MBF Warm-up: ok={ok}/5, fail={fail}, elapsed={time.perf_counter()-t0:.2f}s')
assert ok == 5, 'Warm-up MBF khong dat 5/5!'
"

# Chạy lần lượt các mức tải MBF (cùng quy tắc an toàn RAM < 90%)
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 1 -r 1 -t 3m --csv="$outMbf\lvl0_1u" 2>&1 | Tee-Object -FilePath "$outMbf\execution.log" -Append
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 2 -r 1 -t 5m --csv="$outMbf\lvl1_2u" 2>&1 | Tee-Object -FilePath "$outMbf\execution.log" -Append
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 5 -r 1 -t 5m --csv="$outMbf\lvl2_5u" 2>&1 | Tee-Object -FilePath "$outMbf\execution.log" -Append
& $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 8 -r 1 -t 5m --csv="$outMbf\lvl3_8u" 2>&1 | Tee-Object -FilePath "$outMbf\execution.log" -Append
# Mức 10 users (chỉ chạy nếu mức 8u ổn định & RAM < 85%):
# & $locust -f "$base\benchmark\locustfile.py" --host=$env:FACE_SERVICE_URL --headless -u 10 -r 1 -t 5m --csv="$outMbf\lvl4_10u" 2>&1 | Tee-Object -FilePath "$outMbf\execution.log" -Append
```

---

## 5. Cách Dừng An Toàn & Kiểm Tra Sau Benchmark

1. **Dừng khẩn cấp trong lúc chạy:** Nhấn `Ctrl+C` ở Terminal 2 (Locust sẽ xuất CSV thống kê tính tới thời điểm dừng) và nhấn `Ctrl+C` ở Terminal 3 (`resource_monitor.py` đã flush từng dòng nên CSV vẫn nguyên vẹn).
2. **Xác nhận file kết quả đã được lưu:**
   ```powershell
   Get-ChildItem -Path reports\face_model_benchmark\04_STRESS_RELIABILITY\results\official_stress -Recurse -File | Select-Object FullName, Length
   ```
3. **Kiểm tra Uvicorn sau khi kết thúc:**
   ```powershell
   & $py -c "import urllib.request; print('FINAL_HEALTH:', urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5).read().decode())"
   ```
4. Sau khi hoàn tất các lượt chạy, có thể mở lại Antigravity IDE và yêu cầu tổng hợp kết quả CSV thành `PHASE_3_OFFICIAL_STRESS_REPORT.md`.
