# BÁO CÁO TỔNG KẾT ĐÁNH GIÁ HIỆU NĂNG

## So sánh mô hình nhận diện khuôn mặt ArcFace R50 và MobileFaceNet

**Dự án:** Face-service  
**Ngày cập nhật báo cáo:** 15/12/2026  
**Ngày thực hiện benchmark API chính thức:** 14/12/2026  
**Môi trường benchmark chính thức:** Python 3.11.9, ONNX Runtime 1.31.1  
**Bộ thực thi:** CPUExecutionProvider  
**Số CPU logic:** 12  
**Ngưỡng so sánh:** 0.40

---

# 1. TÓM TẮT KẾT QUẢ

Báo cáo trình bày kết quả đánh giá hai mô hình nhận diện khuôn mặt ArcFace R50 và MobileFaceNet (MBF) trên hai bộ dữ liệu LFW và CFP-FP.

Các nội dung đánh giá gồm:

- Thời gian xử lý inference offline.
- Độ trễ và thông lượng của HTTP API.
- Độ chính xác nhận diện.
- Các chỉ số FAR, FRR, ROC và EER.
- Mức sử dụng CPU và RAM.
- Khả năng đáp ứng yêu cầu tối ưu tài nguyên.

Kết quả nổi bật:

- MBF có tốc độ inference nhanh hơn R50 khoảng **18.85 lần trên LFW**.
- MBF có tốc độ inference nhanh hơn R50 khoảng **17.55 lần trên CFP-FP**.
- RAM trung bình của MBF thấp hơn R50 khoảng **29.64% trên LFW**.
- RAM trung bình của MBF thấp hơn R50 khoảng **34.06% trên CFP-FP**.
- R50 có độ chính xác nhận diện cao hơn MBF trên cả hai bộ dữ liệu tại ngưỡng 0.40.
- MBF có thông lượng API cao hơn R50 trong cả hai bộ dữ liệu được thử nghiệm.

Như vậy, MBF có lợi thế về tốc độ xử lý, thông lượng và bộ nhớ, trong khi R50 có lợi thế về độ chính xác nhận diện trong các thử nghiệm này.

# 2. MÔI TRƯỜNG THỬ NGHIỆM

| Thành phần                    | Cấu hình             |
| ----------------------------- | -------------------- |
| Ngôn ngữ lập trình            | Python 3.11.9        |
| ONNX Runtime                  | 1.31.1               |
| Execution Provider            | CPUExecutionProvider |
| Số CPU logic                  | 12                   |
| Kích thước đầu vào recognizer | 112 x 112            |
| Số chiều embedding            | 512                  |
| Detector                      | RetinaFace           |
| Ngưỡng nhận diện              | 0.40                 |
| Hình thức kiểm thử            | Offline và HTTP API  |

Môi trường Python global cùng ONNX Runtime 1.31.1 được sử dụng làm môi trường benchmark chính thức. Môi trường `.venv` được sử dụng cho các công cụ tổng hợp dữ liệu và tạo báo cáo.

# 3. THÔNG SỐ KỸ THUẬT MÔ HÌNH

| Thông số           |    ArcFace R50 |  MobileFaceNet |
| ------------------ | -------------: | -------------: |
| File mô hình       | w600k_r50.onnx | w600k_mbf.onnx |
| Kích thước         |      166.31 MB |       12.99 MB |
| Kích thước đầu vào |  3 x 112 x 112 |  3 x 112 x 112 |
| Số chiều đầu ra    |            512 |            512 |
| Bộ thực thi        |            CPU |            CPU |

Cả hai mô hình đều tạo embedding 512 chiều. Pipeline thử nghiệm sử dụng chung RetinaFace để phát hiện khuôn mặt trước khi đưa ảnh vào mô hình nhận diện.

Các thông số kỹ thuật chi tiết, kích thước file và mã SHA256 của các model được lưu trong `model_technical_specs.csv`.

# 4. DỮ LIỆU THỬ NGHIỆM

| Bộ dữ liệu | Tổng ảnh | Ảnh hợp lệ | Ảnh bị loại | Số cặp so sánh |
| ---------- | -------: | ---------: | ----------: | -------------: |
| LFW        |    7,701 |      6,353 |       1,348 |          4,128 |
| CFP-FP     |    5,901 |      5,873 |          28 |          6,917 |

Hai mô hình được thử nghiệm trên cùng tập ảnh hợp lệ và cùng nhãn của các cặp so sánh trong từng bộ dữ liệu.

Một số ảnh bị loại do không đáp ứng điều kiện kiểm tra ảnh hoặc phát hiện khuôn mặt. Vì vậy, kết quả cần được hiểu trong phạm vi dữ liệu thực tế đã sử dụng, không mặc nhiên đồng nhất với kết quả benchmark công bố của toàn bộ bộ dữ liệu gốc.

# 5. ĐÁNH GIÁ TỐC ĐỘ INFERENCE OFFLINE

Các số liệu dưới đây chỉ đo thời gian inference của recognizer, không bao gồm thời gian phát hiện khuôn mặt.

| Bộ dữ liệu | Mô hình | Trung bình (ms) | P50 (ms) | P95 (ms) |
| ---------- | ------- | --------------: | -------: | -------: |
| LFW        | R50     |         161.662 |  157.052 |  188.092 |
| LFW        | MBF     |           8.578 |    5.387 |   19.599 |
| CFP-FP     | R50     |         152.472 |  155.066 |  185.209 |
| CFP-FP     | MBF     |           8.685 |    6.245 |   19.735 |

![So sánh thời gian inference](plots/01_inference_latency.png)

**Nhận xét:**

- Trên LFW, MBF có tốc độ inference nhanh hơn R50 khoảng **18.85 lần**.
- Trên CFP-FP, MBF có tốc độ inference nhanh hơn R50 khoảng **17.55 lần**.
- Đây là lợi thế đáng kể của MBF khi yêu cầu hệ thống xử lý embedding nhanh.

**Lưu ý:** Thời gian inference không đại diện cho toàn bộ thời gian xử lý một yêu cầu nhận diện. Detection, alignment, preprocessing, matching và các bước HTTP vẫn có chi phí riêng.

# 6. ĐÁNH GIÁ HIỆU NĂNG HTTP API

Benchmark API chính thức có tổng cộng **22,090 yêu cầu**, tỷ lệ thành công 100% và không ghi nhận yêu cầu thất bại.

## 6.1. Độ trễ HTTP API và kết quả nhận diện

| Bộ dữ liệu | Mô hình | Số yêu cầu | Trung bình (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Thông lượng (req/s) | Accuracy |   FAR |    FRR |
| ---------- | ------- | ---------: | --------------: | -------: | -------: | -------: | ------------------: | -------: | ----: | -----: |
| LFW        | R50     |      4,128 |        1,568.42 | 1,574.14 | 1,771.32 | 1,874.26 |               0.633 |   99.42% | 0.00% |  1.17% |
| LFW        | MBF     |      4,128 |          990.72 |   968.75 | 1,253.08 | 1,340.14 |               1.009 |   97.67% | 0.00% |  4.69% |
| CFP-FP     | R50     |      6,917 |        1,553.95 | 1,559.61 | 1,759.28 | 1,880.80 |               0.641 |   91.83% | 0.00% | 16.31% |
| CFP-FP     | MBF     |      6,917 |        1,005.32 |   983.26 | 1,253.98 | 1,372.12 |               0.994 |   77.24% | 0.00% | 45.44% |

![So sánh độ trễ HTTP API](plots/02_api_http_latency.png)

**Nhận xét:**

- MBF có độ trễ HTTP trung bình thấp hơn R50 trên cả hai bộ dữ liệu.
- Độ trễ API bao gồm toàn bộ quá trình xử lý yêu cầu, không chỉ riêng inference.
- Thông lượng được tính bằng số yêu cầu xử lý trên một giây.

## 6.2. So sánh thông lượng API (Throughput)

Thông lượng thể hiện số lượng yêu cầu mà hệ thống xử lý được trong một giây. Chỉ số này được sử dụng để so sánh khả năng xử lý request giữa R50 và MBF trong các lần chạy benchmark.

![So sánh thông lượng API](plots/05_throughput_comparison.png)

**Nhận xét:**

- Trên LFW, MBF đạt khoảng 1.009 requests/s, cao hơn R50 ở mức 0.633 requests/s.
- Trên CFP-FP, MBF đạt khoảng 0.994 requests/s, cao hơn R50 ở mức 0.641 requests/s.
- MBF có thông lượng cao hơn R50 trong cả hai bộ dữ liệu thử nghiệm.

Không nên so sánh trực tiếp độ trễ HTTP API với thời gian inference offline vì phạm vi đo khác nhau.

# 7. ĐÁNH GIÁ ĐỘ CHÍNH XÁC NHẬN DIỆN

Kết quả API tại ngưỡng cố định 0.40:

| Bộ dữ liệu | Mô hình | Accuracy |   FAR |    FRR |
| ---------- | ------- | -------: | ----: | -----: |
| LFW        | R50     |   99.42% | 0.00% |  1.17% |
| LFW        | MBF     |   97.67% | 0.00% |  4.69% |
| CFP-FP     | R50     |   91.83% | 0.00% | 16.31% |
| CFP-FP     | MBF     |   77.24% | 0.00% | 45.44% |

Trong kết quả thử nghiệm:

- R50 có Accuracy cao hơn MBF trên cả LFW và CFP-FP.
- MBF có FRR cao hơn R50, đặc biệt trên CFP-FP.
- Sự khác biệt về độ chính xác giữa hai mô hình thể hiện rõ hơn trên CFP-FP.

**Lưu ý:** Các dòng `offline_pair_accuracy_smoke_subset` chỉ là kết quả trên tập kiểm tra smoke-test cân bằng, không phải kết quả Accuracy của toàn bộ protocol. Báo cáo sử dụng kết quả API đầy đủ làm số liệu Accuracy chính.

## 7.1. Phân tích ROC và EER

| Bộ dữ liệu | Mô hình |      AUC |       EER | Ngưỡng EER |
| ---------- | ------- | -------: | --------: | ---------: |
| LFW        | R50     | 0.999250 | 0.146699% |   0.270632 |
| LFW        | MBF     | 0.999255 | 0.388076% |   0.204836 |
| CFP-FP     | R50     | 0.998352 | 0.766207% |   0.164640 |
| CFP-FP     | MBF     | 0.996331 | 1.966037% |   0.153004 |

AUC phản ánh khả năng phân biệt giữa các cặp cùng danh tính và khác danh tính trên nhiều ngưỡng. EER là điểm mà FAR và FRR bằng nhau hoặc gần bằng nhau.

Các kết quả ROC/EER được trình bày riêng với kết quả API tại ngưỡng 0.40.

**Ghi chú đối soát:** Số liệu confusion matrix CFP-FP giữa API summary và ROC/EER summary đang chênh lệch một false negative ở mỗi mô hình. Vì vậy, không gộp các số đếm này thành một bảng chung trước khi đối chiếu lại dữ liệu nguồn.

# 8. ĐÁNH GIÁ MỨC SỬ DỤNG CPU VÀ RAM

Các chỉ số được tổng hợp từ những mẫu giám sát tài nguyên trong từng lần chạy.

| Bộ dữ liệu | Mô hình | Số mẫu | CPU trung bình toàn máy | RSS trung bình (MB) | RSS peak (MB) | RSS cuối (MB) |
| ---------- | ------- | -----: | ----------------------: | ------------------: | ------------: | ------------: |
| LFW        | R50     | 34,645 |                  88.67% |              429.19 |        592.71 |        440.02 |
| LFW        | MBF     | 16,193 |                  93.35% |              301.97 |        426.04 |        277.55 |
| CFP-FP     | R50     | 29,081 |                  92.66% |              453.40 |        605.11 |        462.41 |
| CFP-FP     | MBF     | 13,199 |                  96.72% |              298.95 |        441.46 |        291.24 |

## 8.1. Phân tích bộ nhớ RAM

![So sánh mức sử dụng bộ nhớ](plots/03_memory_rss_comparison.png)

Nhận xét:

- Trên LFW, RSS trung bình của MBF thấp hơn R50 khoảng **29.64%**.
- Trên CFP-FP, RSS trung bình của MBF thấp hơn R50 khoảng **34.06%**.
- RSS peak của MBF cũng thấp hơn R50 trong cả hai lần thử nghiệm.

Những kết quả này cho thấy MBF có lợi thế về mức sử dụng bộ nhớ trong môi trường benchmark đã ghi nhận.

## 8.2. Phân tích mức sử dụng CPU

![So sánh mức sử dụng CPU](plots/04_cpu_usage_comparison.png)

Mức sử dụng CPU trung bình toàn máy ở cả bốn lần thử nghiệm đều cao.

Tuy nhiên, thời lượng và số lượng mẫu giám sát giữa các lần chạy khác nhau. Vì vậy, chưa thể kết luận MBF tiêu thụ CPU nhiều hơn R50 trong một phép so sánh có cùng khối lượng công việc.

Các số liệu CPU toàn máy cũng không đồng nghĩa với CPU riêng của tiến trình Face Service.

# 9. HẠN CHẾ VÀ ĐỘ TIN CẬY CỦA KẾT QUẢ

1. Thời gian inference offline chỉ phản ánh giai đoạn recognizer, không phải toàn bộ pipeline.
2. HTTP latency bao gồm cả chi phí xử lý yêu cầu và hoạt động của server.
3. Accuracy offline smoke-test không đại diện cho Accuracy của toàn bộ protocol.
4. CPU toàn máy chịu ảnh hưởng từ các tiến trình khác đang hoạt động.
5. Các lần đo tài nguyên có thời lượng và số lượng mẫu khác nhau.
6. RSS giảm từ peak xuống final không chứng minh hệ thống không có memory leak.
7. Cần thực hiện thêm bài kiểm tra tải kéo dài, lặp lại nhiều chu kỳ và theo dõi xu hướng RSS.
8. Confusion matrix CFP-FP giữa hai nguồn API và ROC/EER cần được đối soát.
9. Kết quả chỉ có giá trị trong phạm vi cấu hình phần cứng, phần mềm, model và dữ liệu đã sử dụng.

# 10. ĐÁNH GIÁ TỔNG THỂ VÀ ĐỀ XUẤT

## 10.1. ArcFace R50

**Ưu điểm:**

- Có độ chính xác nhận diện cao hơn MBF trên hai bộ dữ liệu thử nghiệm.
- Có FRR thấp hơn MBF.
- Thể hiện khả năng nhận diện tốt hơn trên CFP-FP trong cấu hình thử nghiệm.

**Hạn chế:**

- Kích thước model lớn hơn.
- Sử dụng RAM trung bình và RAM peak cao hơn.
- Thời gian inference lớn hơn đáng kể so với MBF.

## 10.2. MobileFaceNet

**Ưu điểm:**

- Kích thước model nhỏ.
- Tốc độ inference nhanh.
- Mức sử dụng RAM thấp hơn R50 trong các lần benchmark.
- Thông lượng API cao hơn R50 trong hai bộ dữ liệu thử nghiệm.

**Hạn chế:**

- Accuracy thấp hơn R50.
- FRR cao hơn, đặc biệt trên CFP-FP.
- Cần đánh giá thêm nếu sử dụng cho các tình huống nhận diện yêu cầu độ tin cậy cao.

## 10.3. Đề xuất lựa chọn

Nếu ưu tiên độ chính xác nhận diện, ArcFace R50 là lựa chọn mạnh hơn dựa trên kết quả thử nghiệm hiện tại.

Nếu ưu tiên tốc độ, thông lượng và tiết kiệm bộ nhớ, MobileFaceNet có lợi thế rõ rệt. Tuy nhiên, mức suy giảm Accuracy trên CFP-FP cần được cân nhắc trước khi triển khai.

Ngưỡng 0.40 được giữ nguyên trong báo cáo để đảm bảo so sánh cùng điều kiện. Việc điều chỉnh threshold cần được thực hiện trên tập validation riêng, không lựa chọn chỉ dựa trên kết quả test.

# 11. KẾT LUẬN

Qua quá trình benchmark trên LFW và CFP-FP, hai mô hình thể hiện hai định hướng tối ưu khác nhau.

ArcFace R50 ưu tiên chất lượng nhận diện, trong khi MobileFaceNet ưu tiên tốc độ xử lý, thông lượng và tiết kiệm tài nguyên.

Việc lựa chọn mô hình cần căn cứ vào yêu cầu thực tế của hệ thống, đặc biệt là mức độ quan trọng giữa độ chính xác, độ trễ, thông lượng và khả năng sử dụng tài nguyên.

Các bài kiểm tra memory leak và đối soát confusion matrix vẫn cần được hoàn thiện trước khi đưa ra kết luận cuối cùng về độ ổn định và độ tin cậy của hệ thống.

# 12. DANH SÁCH TỆP DỮ LIỆU VÀ KẾT QUẢ

## 12.1. Các tệp dữ liệu tổng hợp

- `performance_results.csv`
- `resource_usage.csv`
- `model_technical_specs.csv`

## 12.2. Các biểu đồ benchmark

- `plots/01_inference_latency.png`
- `plots/02_api_http_latency.png`
- `plots/03_memory_rss_comparison.png`
- `plots/04_cpu_usage_comparison.png`
- `plots/05_throughput_comparison.png`

## 12.3. Dữ liệu benchmark gốc

Các kết quả benchmark gốc được lưu trong thư mục `v3/`, bao gồm:

- Kết quả benchmark offline của R50 và MBF trên LFW và CFP-FP.
- Kết quả benchmark HTTP API chính thức.
- Dữ liệu request và giám sát tài nguyên.
- Kết quả phân tích ROC/EER.
- Các script benchmark và phân tích dữ liệu.

Các tệp benchmark gốc, dữ liệu thô và kết quả của những lần chạy trước cần được giữ lại để phục vụ kiểm chứng và tái lập thí nghiệm. Không đưa dữ liệu cache, ảnh kiểm tra lỗi hoặc dữ liệu bộ dataset gốc vào bộ báo cáo công khai nếu không cần thiết.

---

**HẾT BÁO CÁO**
