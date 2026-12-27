# Environment Specification – Member 3

## 1. Môi trường đã ghi nhận
| Field | Giá trị | Ghi chú |
|---|---|---|
| OS | Windows 11 | Môi trường làm việc đã ghi nhận |
| Python | 3.11.9 | Benchmark environment |
| ONNX Runtime | 1.32.0 | Đã ghi nhận |
| NumPy | 2.4.6 | Đã ghi nhận |
| Provider | CPUExecutionProvider | Synthetic benchmark |
| CPU logical cores | 12 | Đã ghi nhận |
| Installed RAM | 15.71 GB | Đã ghi nhận |
| Batch size | 1 | Input `[1,3,112,112]` |
| Data type | float32 | Synthetic inference |
| Warm-up | 20 iterations | Các run tích hợp gần đây |
| Sampling interval | 0.1 s | Resource benchmark gần đây |
| Dataset/version | Chưa chốt trong run | Chờ source of truth/manifest |
| API worker config | Chưa đo | API phase chưa chạy |
| Git commit/branch | Cần điền theo run | Không suy đoán |

## 2. Model metadata
| Model | File | Input | Output | Size/SHA-256 |
|---|---|---|---|---|
| ArcFace R50 | `models\w600k_r50.onnx` | `[1,3,112,112]` float32 | `[1,512]` | Cần lấy file thực tế |
| MBF | `models\w600k_mbf.onnx` | `[1,3,112,112]` float32 | `[1,512]` | Cần lấy file thực tế |
| EdgeFace-XS | Chưa xác minh benchmark | Cần xác minh | Cần xác minh 512D theo Member 1 | Chưa đo |

## 3. Điều kiện cố định
OS/build, CPU/RAM, Python/ORT/NumPy, provider/options, model/hash/size, input dimensions/layout/type/batch, preprocessing/alignment/normalization, warm-up/iterations/repetitions, CPU/RAM sampling interval, dataset/version/checksum/manifest, API endpoint/payload/worker/concurrency và workload nền.

## 4. Snapshot mỗi run
Ghi run ID, date/time, Git branch/commit, model SHA-256/size, dataset/manifest nếu có, benchmark config, workload nền và limitations. Trường chưa xác minh ghi `Not measured` hoặc `Not confirmed`, không tự điền.
