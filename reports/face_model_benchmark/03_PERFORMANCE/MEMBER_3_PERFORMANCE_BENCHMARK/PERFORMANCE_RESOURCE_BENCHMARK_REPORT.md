# BÁO CÁO ĐÁNH GIÁ HIỆU NĂNG VÀ TÀI NGUYÊN FACE-SERVICE

**Thư mục dữ liệu nguồn:** `results`
**Tạo tự động:** Script đọc các tệp CSV/JSON đã có, không chạy lại phép benchmark.

## 1. Môi trường thử nghiệm

Các tệp JSON tổng hợp ghi nhận Python 3.11.9, ONNX Runtime 1.32.0, CPUExecutionProvider, CPU 12 lõi logic và RAM hệ thống 15,712 GB. Benchmark API, toàn pipeline và inference có phạm vi đo khác nhau; không so sánh trực tiếp độ trễ giữa các loại.

## 2. Đánh giá thời gian tải mô hình

| Model   |   Model size MB |   Trials |   Load mean ms |   Load min ms |   Load max ms | Provider             | Run                       |
|:--------|----------------:|---------:|---------------:|--------------:|--------------:|:---------------------|:--------------------------|
| MBF     |          12.985 |       10 |          29.03 |       26.6226 |       34.8906 | CPUExecutionProvider | w600k_mbf_20261224_233129 |
| R50     |         166.305 |       10 |         319.26 |      280.809  |      509.774  | CPUExecutionProvider | w600k_r50_20261224_233129 |

## 3. Đánh giá suy luận và tài nguyên

| Model   |   Iterations |   Mean ms |   P50 ms |    P95 ms |    P99 ms |   Throughput inference/s |   CPU mean % |   CPU peak % |   RSS mean MB |   RSS peak MB |   Load time ms | Run                       |
|:--------|-------------:|----------:|---------:|----------:|----------:|-------------------------:|-------------:|-------------:|--------------:|--------------:|---------------:|:--------------------------|
| MBF     |        10000 |   4.05923 |   3.9448 |   4.57893 |   6.26658 |                246.352   |      793.225 |        940.9 |       84.5018 |        85.957 |       133.674  | w600k_mbf_20261225_002846 |
| MBF     |         3000 |   4.17906 |   3.978  |   5.17262 |   7.34627 |                239.288   |      778.534 |        947.5 |       83.7711 |        84.152 |        56.7422 | w600k_mbf_20261225_004316 |
| R50     |         3000 | 109.865   | 104.664  | 118.19    | 181.28    |                  9.10204 |      762.93  |        947.5 |      247.377  |       251.523 |       488.519  | w600k_r50_20261225_001228 |

![Độ trễ suy luận trung bình](charts/inference_mean_latency.png)

![Độ trễ suy luận P95](charts/inference_p95_latency.png)

![RSS trung bình của tiến trình suy luận](charts/inference_rss_mean.png)

## 4. Đánh giá toàn bộ quy trình xử lý (lượt chạy chính, không gồm thử nghiệm pilot)

| Model   | Dataset   |   Images |   Success |   NoFace |   Multiple faces |   Other errors |   Success rate % |   Decode mean ms |   Extract mean ms |   Extract P50 ms |   Extract P95 ms |   Extract P99 ms |   Total mean ms |   Total P50 ms |   Total P95 ms |   Total P99 ms |
|:--------|:----------|---------:|----------:|---------:|-----------------:|---------------:|-----------------:|-----------------:|------------------:|-----------------:|-----------------:|-----------------:|----------------:|---------------:|---------------:|---------------:|
| r50     | CALFW     |    24348 |     23831 |        3 |              514 |              0 |          97.8766 |          20.9138 |           738.251 |          699.454 |          842.462 |         1050.04  |         754.716 |        718.255 |        866.46  |       1091.21  |
| r50     | CPLFW     |    23304 |     21218 |       65 |             2021 |              0 |          91.0487 |          17.8147 |           666.861 |          675.535 |          765.291 |          822.601 |         667.709 |        687.957 |        782.753 |        852.379 |
| mbf     | CALFW     |    24348 |     23831 |        3 |              514 |              0 |          97.8766 |          13.8023 |           484.386 |          490.093 |          573.25  |          613.535 |         498.06  |        503.198 |        588.273 |        626.785 |
| mbf     | CPLFW     |    23304 |     21218 |       65 |             2021 |              0 |          91.0487 |          18.1917 |           471.439 |          486.114 |          566.681 |          602.482 |         490.138 |        503.239 |        585.652 |        627.318 |

![Thời gian trích xuất trung bình theo bộ dữ liệu và mô hình](charts/pipeline_extract_mean.png)

![Thời gian toàn pipeline trung bình theo bộ dữ liệu và mô hình](charts/pipeline_total_mean.png)

![Tỷ lệ xử lý thành công theo bộ dữ liệu và mô hình](charts/pipeline_success_rate.png)

## 5. Đánh giá hiệu năng API HTTP

|   Run timestamp |   Concurrency | Model   |   Requests |   Success |   Errors |   Success rate % |   Mean ms |   P50 ms |   P95 ms |   P99 ms | Concurrency run                  |
|----------------:|--------------:|:--------|-----------:|----------:|---------:|-----------------:|----------:|---------:|---------:|---------:|:---------------------------------|
| 20261227_075307 |             1 | R50     |        500 |       472 |       28 |             94.4 |   2768.58 |  2526    |  5502.13 |  5782.12 | api_summary_20261227_075307.json |
| 20261227_075307 |             1 | MBF     |        500 |       472 |       28 |             94.4 |   2323.92 |  2316.68 |  2392.06 |  2426.81 | api_summary_20261227_075307.json |
| 20261227_091046 |             2 | R50     |        200 |       189 |       11 |             94.5 |   2524.28 |  2515.15 |  2694.05 |  2833.36 | api_summary_20261227_091046.json |
| 20261227_091046 |             2 | MBF     |        200 |       189 |       11 |             94.5 |   2336.75 |  2323.35 |  2415.4  |  2533.86 | api_summary_20261227_091046.json |
| 20261227_092656 |             4 | R50     |        200 |       189 |       11 |             94.5 |   3059.37 |  3045.92 |  3432.62 |  4442.96 | api_summary_20261227_092656.json |
| 20261227_092656 |             4 | MBF     |        200 |       189 |       11 |             94.5 |   2523.88 |  2509.55 |  2712.41 |  3403.19 | api_summary_20261227_092656.json |
| 20261227_093335 |             8 | R50     |        200 |       189 |       11 |             94.5 |   5984.86 |  6057.63 |  7173.79 |  7492.18 | api_summary_20261227_093335.json |
| 20261227_093335 |             8 | MBF     |        200 |       189 |       11 |             94.5 |   4012.33 |  3966.6  |  4825.8  |  5223.06 | api_summary_20261227_093335.json |
| 20261227_102806 |             4 | R50     |        200 |       189 |       11 |             94.5 |   3130.53 |  3125.92 |  3525.15 |  4583.2  | api_summary_20261227_102806.json |
| 20261227_102806 |             4 | MBF     |        200 |       189 |       11 |             94.5 |   2589.11 |  2571.61 |  2934.72 |  3398.25 | api_summary_20261227_102806.json |
| 20261227_103832 |             8 | R50     |        200 |       189 |       11 |             94.5 |   6167.67 |  6224.94 |  7258.57 |  7447.68 | api_summary_20261227_103832.json |
| 20261227_103832 |             8 | MBF     |        200 |       189 |       11 |             94.5 |   5961.42 |  4589.46 | 18703.9  | 21556.9  | api_summary_20261227_103832.json |

![Độ trễ API trung bình theo mức đồng thời và lần chạy](charts/api_mean_latency.png)

![Độ trễ API P95 theo mức đồng thời và lần chạy](charts/api_p95_latency.png)

![Độ trễ API P99 theo mức đồng thời và lần chạy](charts/api_p99_latency.png)

![Tỷ lệ request API thành công](charts/api_success_rate.png)

![Theo dõi CPU của Face-service — face_service_resources_20261227_094315.csv](charts/face_service_resources_20261227_094315_api_server_cpu.png)

![Working Set của Face-service — face_service_resources_20261227_094315.csv](charts/face_service_resources_20261227_094315_api_server_working_set.png)

![Bộ nhớ riêng của Face-service — face_service_resources_20261227_094315.csv](charts/face_service_resources_20261227_094315_api_server_private_memory.png)

![Theo dõi CPU của Face-service — face_service_resources_20261227_103823.csv](charts/face_service_resources_20261227_103823_api_server_cpu.png)

![Working Set của Face-service — face_service_resources_20261227_103823.csv](charts/face_service_resources_20261227_103823_api_server_working_set.png)

![Bộ nhớ riêng của Face-service — face_service_resources_20261227_103823.csv](charts/face_service_resources_20261227_103823_api_server_private_memory.png)

![Theo dõi CPU của Face-service — server_resource_monitor.csv](charts/server_resource_monitor_api_server_cpu.png)

![Working Set của Face-service — server_resource_monitor.csv](charts/server_resource_monitor_api_server_working_set.png)

![Bộ nhớ riêng của Face-service — server_resource_monitor.csv](charts/server_resource_monitor_api_server_private_memory.png)

## 6. Giám sát tài nguyên máy chủ API

| Monitor file                               |   Samples |   CPU avg |   CPU peak |   Working Set MB avg |   Working Set MB peak |   Private Memory MB avg |   Private Memory MB peak | Start               | End                 |
|:-------------------------------------------|----------:|----------:|-----------:|---------------------:|----------------------:|------------------------:|-------------------------:|:--------------------|:--------------------|
| face_service_resources_20261227_094315.csv |      3157 |     78.75 |    1173.19 |               145.26 |                434.33 |                  941.13 |                    954.8 | 2026-12-27 09:43:15 | 2026-12-27 10:38:06 |
| face_service_resources_20261227_103823.csv |       298 |    796.66 |    1172.4  |               425.27 |                437.45 |                  949.7  |                    956.9 | 2026-12-27 10:38:23 | 2026-12-27 10:44:41 |
| server_resource_monitor.csv                |       600 |      0.24 |       3.11 |                40.98 |                 40.98 |                  942.8  |                    942.8 | 2026-12-27 11:34:12 | 2026-12-27 11:44:20 |

Các tệp giám sát được trình bày riêng theo từng lần chạy. Cần kiểm tra thời gian ghi nhận có trùng với lượt benchmark API hay không trước khi xem đó là tài nguyên khi có tải. Không dùng kết quả giám sát lúc nhàn rỗi để đại diện cho tài nguyên khi benchmark.

## 7. Kiểm tra bộ dữ liệu

|   Total images |   Valid images |   Missing |   Unreadable |   Valid % |   CALFW |   CPLFW |
|---------------:|---------------:|----------:|-------------:|----------:|--------:|--------:|
|          47652 |          47652 |         0 |            0 |       100 |   24348 |   23304 |

## 8. Nhận xét và giới hạn đánh giá

- Độ trễ API là thời gian xử lý request đầu-cuối; độ trễ inference chỉ đo phần suy luận mô hình; độ trễ full pipeline gồm giải mã ảnh và trích xuất khuôn mặt. Đây là các phạm vi đo khác nhau.
- RPS API không được lấy trực tiếp từ JSON tổng hợp hiện có, vì vậy báo cáo không tự suy diễn thông lượng. Chỉ bổ sung RPS khi kết quả benchmark ghi rõ hoặc có thể tính hợp lệ từ tổng thời gian chạy.
- JSON tổng hợp API có thể chứa thống kê tài nguyên phía client; CSV giám sát tài nguyên server là dữ liệu riêng. Không nhầm lẫn hai loại số liệu.
- Báo cáo đọc kết quả pipeline chính từ `full_pipeline_full`; dữ liệu pilot được loại khỏi kết quả chính.
- Kết quả giám sát tài nguyên API được liệt kê theo từng tệp và cần đối chiếu thời gian với lượt benchmark tương ứng.
- Tỷ lệ request hoặc pipeline xử lý thành công không phải độ chính xác xác minh khuôn mặt.
- Biểu đồ và bảng được tạo từ các tệp kết quả nguồn. Cần kiểm tra báo cáo và cấu hình từng lượt chạy trước khi nộp.

## 9. Các tệp kết quả nguồn

- `results/model_loading/*/summary.json`
- `results/inference_resource/*/summary.json` and `latency.csv`
- `results/full_pipeline_full/summary.csv` and `summary.json`
- `results/api_performance/api_summary_*.json` and `api_requests_*.csv`
- `results/api_performance/face_service_resources_*.csv`
- `results/dataset_validation/validation_summary.json`
