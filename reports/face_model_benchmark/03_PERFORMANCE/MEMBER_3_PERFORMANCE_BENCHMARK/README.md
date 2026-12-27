# Member 3 - Performance & Resource Benchmark

Bộ công cụ benchmark độc lập dành cho nhiệm vụ Thành viên 3 của Face-service.
Chạy từ repository root `D:\HKDN\face-service\face-service` và dùng model tại `models/`.

## Phạm vi
- Model loading: đo thời gian tạo ONNX Runtime session.
- Inference: đo latency forward-pass trên tensor tổng hợp đúng input metadata.
- Resource monitor: ghi CPU/RSS RAM của process và CPU/RAM hệ thống theo chu kỳ.
- API/pipeline/stress: thư mục kết quả và tài liệu chuẩn bị; cần hoàn thiện theo API contract thực tế trước khi chạy.

## Lưu ý quan trọng
- Benchmark inference dùng tensor ngẫu nhiên, KHÔNG phải ảnh thật và KHÔNG bao gồm preprocessing, detection, alignment, normalization, matching hoặc HTTP.
- Model-loading benchmark khởi tạo session mới mỗi trial; kết quả có thể chịu ảnh hưởng cache/OS/runtime.
- Dùng cùng máy, provider, model, warmup, số lần đo và cấu hình khi so sánh R50 với MBF.
- Không chạy stress test lớn trên server đang phục vụ người dùng. Bắt đầu concurrency thấp và tăng có kiểm soát.
- Các script không thay đổi code Face-service.

## Cài đặt
Tốt nhất tạo virtual environment riêng:
```cmd
py -3.11 -m venv .venv-benchmark
.venv-benchmark\Scripts\activate
python -m pip install -r reports\face_model_benchmark\03_PERFORMANCE\MEMBER_3_PERFORMANCE_BENCHMARK\benchmark\requirements.txt
```
Có thể dùng `.venv` hiện tại nếu đã có các dependency cần thiết, nhưng nên tránh cài/thay đổi package trong môi trường service.

## Chạy từ repository root
```cmd
python reports\face_model_benchmark\03_PERFORMANCE\MEMBER_3_PERFORMANCE_BENCHMARK\benchmark\model_loading_benchmark.py --models models\w600k_r50.onnx models\w600k_mbf.onnx --trials 10
python reports\face_model_benchmark\03_PERFORMANCE\MEMBER_3_PERFORMANCE_BENCHMARK\benchmark\inference_benchmark.py --models models\w600k_r50.onnx models\w600k_mbf.onnx --warmup 20 --iterations 200
```

Kết quả được ghi vào folder `results` trong bộ Member 3.

## Trước khi benchmark pipeline/API
1. Xác định endpoint chính xác, request schema, xác thực và response code từ source/API docs.
2. Dùng ảnh test có quyền sử dụng và cùng bộ ảnh cho các model.
3. Kiểm tra service health và bắt đầu với 1 request đồng thời.
4. Ghi status code, success/error, timeout, latency; không loại bỏ lỗi khỏi báo cáo.
5. Tăng tải từng mức nhỏ, theo dõi CPU/RAM và dừng nếu service mất ổn định.

## Deliverables
- Raw CSV từng trial/request.
- Summary JSON.
- Environment specification và benchmark protocol.
- Biểu đồ so sánh.
- Báo cáo có phương pháp, kết quả, giới hạn và kết luận.
