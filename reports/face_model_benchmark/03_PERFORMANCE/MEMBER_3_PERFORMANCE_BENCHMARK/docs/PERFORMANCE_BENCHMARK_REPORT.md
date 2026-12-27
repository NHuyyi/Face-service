# Performance Benchmark Report – Member 3

> **Trạng thái:** Báo cáo sơ bộ synthetic tensor inference. Chưa phải benchmark chính thức CALFW/CPLFW/RFW, real-image pipeline hoặc HTTP API.

## 1. Objective
Kiểm tra quy trình đo model loading, synthetic inference latency và process resource cho R50/MBF, chuẩn bị log/metric cho giai đoạn dataset benchmark.

## 2. Environment
- OS: Windows 11
- Python: 3.11.9
- ONNX Runtime: 1.32.0
- NumPy: 2.4.6
- Provider: CPUExecutionProvider
- CPU logical cores: 12
- Installed RAM: 15.71 GB
- Input: `[1,3,112,112]`, float32; batch size 1
- Warm-up: 20
- Sampling interval: 0.1 s

Model files: `models\w600k_r50.onnx`, `models\w600k_mbf.onnx`. Model size, SHA-256, Git commit/branch cần được ghi theo từng run.

## 3. Methodology
Synthetic inference dùng tensor ngẫu nhiên float32 `[1,3,112,112]`. Sau 20 warm-up iterations, đo latency theo iterations và sampling process CPU/RSS bằng psutil. Kết quả lưu trong `results\inference_resource\<model>_<timestamp>\` gồm `latency.csv`, `resource_samples.csv`, `summary.json`.

Không tính đọc ảnh, detection, alignment, preprocessing từ file ảnh, API transport hoặc pair matching.

## 4. Model Loading
| Model | Mean load time | Trials |
|---|---:|---:|
| R50 | 319.26 ms | 10 |
| MBF | 29.03 ms | 10 |

Đính kèm raw loading log và metadata để tái lập.

## 5. Synthetic Inference
| Model | Iterations | Mean ms | P95 ms | P99 ms | CPU mean sampled | CPU max sampled | RSS mean MB | RSS peak sampled MB |
|---|---:|---:|---:|---:|---:|---:|---:|
| R50 | 3,000 | 109.865 | 118.190 | 181.280 | 762.93% | 947.50% | 247.38 | 251.52 |
| MBF | 3,000 | 4.179 | 5.173 | 7.346 | 778.53% | 947.50% | 83.77 | 84.15 |
| MBF | 10,000 | 4.059 | 4.579 | 6.267 | 793.22% | 940.90% | 84.50 | 85.96 |

Interpretation:
- 3k run: MBF mean latency khoảng 26.3 lần thấp hơn R50.
- 3k run: MBF sampled RSS mean thấp hơn khoảng 2.95 lần.
- Process CPU có thể vượt 100% khi utilization được cộng trên nhiều logical cores; không diễn giải thành system CPU.
- Kết quả không chứng minh accuracy tương đương hay pipeline/API performance.

## 6. Pipeline Stage Results
Chưa đo detection, alignment/preprocessing, embedding extraction từ ảnh thật hoặc end-to-end pipeline.

## 7. HTTP API Results
Chưa đo API latency/RPS. Endpoint, payload, worker/process config và concurrency cần xác minh trước khi test.

## 8. CPU/RAM
CPU/RSS sampled đồng thời trong synthetic inference. Sampling interval gần đây 0.1 s; sampled peak có thể bỏ sót spike ngắn. Phân biệt process CPU/RSS với system CPU/RAM.

## 9. R50 vs MBF
MBF có latency và sampled RSS thấp hơn R50 ở các run hiện có. Đây là kết luận sơ bộ về runtime/resource trong cấu hình đo, không phải kết luận về chất lượng nhận diện hay khả năng thay thế model.

## 10. Bottlenecks and Interpretation
R50 latency cao hơn rõ rệt trong các run hiện tại. Cần repeat với cùng cấu hình, theo dõi workload nền và xem xét thread/provider settings trước khi kết luận ổn định hoặc nguyên nhân.

## 11. Limitations
- Chưa dùng dataset chung CALFW/CPLFW/RFW.
- Chưa có dataset version/checksum/manifest trong synthetic runs.
- Chưa đo embedding extraction từ ảnh thật.
- Chưa đo detection/alignment/pipeline end-to-end.
- Chưa đo HTTP API RPS, error rate hoặc concurrency.
- Model file size/SHA-256 chưa được đưa vào bảng.
- Cần tái lập/repeat và gắn raw logs/config.

## 12. Conclusion and Recommendations
Đã có công cụ và kết quả sơ bộ cho loading, synthetic inference và process CPU/RSS. Bước tiếp theo là thống nhất dataset source of truth và manifest CALFW/CPLFW/RFW; sau đó triển khai real-image embedding benchmark dùng cùng danh sách ảnh với Accuracy, giữ inference-only, pipeline và API measurements thành các phạm vi riêng.

Raw result folders (kiểm tra sự tồn tại trong repo trước khi bàn giao):
- R50 3k: `results\inference_resource\w600k_r50_20261225_001228`
- MBF 10k: `results\inference_resource\w600k_mbf_20261225_002846`
- MBF 3k: `results\inference_resource\w600k_mbf_20261225_004316`
