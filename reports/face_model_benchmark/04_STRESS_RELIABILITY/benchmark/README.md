# Bộ công cụ Benchmark Stress & Reliability cho Face-service (R50 vs MBF)

Thư mục này chứa môi trường và script Locust độc lập để kiểm thử hiệu năng `POST /v1/embeddings` cho hai model **R50** (`w600k_r50.onnx`) và **MBF** (`w600k_mbf.onnx`).

## Lưu ý an toàn
- Không cài đặt `locust` / `psutil` vào `.venv` gốc của `Face-service`.
- Luôn dùng môi trường ảo riêng `.venv-benchmark` (không đưa `.venv-benchmark` vào Git).
- Không hardcode `API_KEY` trong code; luôn truyền qua biến môi trường `FACE_SERVICE_API_KEY`.
- Chạy **R50** và **MBF** thành **hai lượt độc lập**, cùng bộ ảnh `dataset_manifest.csv`, cùng `--workers 1`, cùng `include_192=false`.

## Cách chạy mẫu ở Phase 2 (Chưa chạy ở Phase 1)

```powershell
# 1. Kích hoạt môi trường benchmark
.\.venv-benchmark\Scripts\Activate.ps1

# 2. Thiết lập cấu hình (ví dụ cho MBF; thay MODEL=r50 cho lượt R50)
$env:FACE_SERVICE_URL = "http://localhost:8000"
$env:FACE_SERVICE_API_KEY = "<YOUR_API_KEY_IF_ENABLED>"
$env:MODEL = "mbf"
$env:DETECTOR = "retinaface"
$env:INCLUDE_192 = "false"

# 3. Chạy Locust headless (ví dụ 2 users trong 3 phút)
locust -f locustfile.py --host=$env:FACE_SERVICE_URL --headless -u 2 -r 1 -t 3m --csv=../results/pilot_mbf

# 4. Chạy resource monitor song song (Docker container hoặc PID)
python monitoring/resource_monitor.py --docker-container face-recognition-service --interval 2 --out ../results/resources_mbf.csv
```
