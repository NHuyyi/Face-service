# FACE_RECOGNITION_ACCURACY.md — Recognition Accuracy Benchmark (Thành viên 1)

## 1. Phạm vi và cấu hình đánh giá
* **Mô hình so sánh:** `R50 512D` (`w600k_r50.onnx`) và `MBF 512D` (`w600k_mbf.onnx`) trên cả 3 bộ dữ liệu.
* **Ngưỡng quyết định cố định:** `threshold = 0.40` (áp dụng thống nhất cho cả hai mô hình và cả ba dataset trong các chỉ số phụ thuộc quyết định Match/Non-match).
* **Bộ dữ liệu & quy mô cặp:**
  * **LFW:** 6.000 cặp (3.000 cặp cùng người `label = 1`, 3.000 cặp khác người `label = 0`).
  * **CFP-FP (`mode = FP`):** 7.000 cặp (3.500 cặp cùng người `label = 1`, 3.500 cặp khác người `label = 0`).
  * **AgeDB-30:** 6.000 cặp (3.000 cặp cùng người `label = 1`, 3.000 cặp khác người `label = 0`; nhãn gốc `-1` chuẩn hóa thành `0`).
* **Nguyên tắc báo cáo:** Không gộp 3 dataset thành một accuracy duy nhất; đánh giá riêng từng bộ dữ liệu.

### Môi trường thực thi & Model Checksums
* **Hệ điều hành:** `Windows-11-10.0.26300-SP0`
* **Python:** `3.12.9`
* **ONNX Runtime:** `1.32.0` (providers khả dụng: `['AzureExecutionProvider', 'CPUExecutionProvider']`, chạy trên `CPUExecutionProvider`)
* **SHA-256 `w600k_r50.onnx`:** `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43`
* **SHA-256 `w600k_mbf.onnx`:** `9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f`

---

## 2. Định nghĩa các chỉ số (Metrics)
Đặt `label = 1` cho cặp cùng ảnh/cùng danh tính (Match) và `label = 0` cho cặp khác danh tính (Non-match); `pred = 1` nếu `similarity >= 0.40`, ngược lại `pred = 0`.

* **TP, TN, FP (False Accept), FN (False Reject):**
  * `TP`: `label = 1` và `pred = 1`
  * `TN`: `label = 0` và `pred = 0`
  * `FP` (False Accept): `label = 0` nhưng `pred = 1`
  * `FN` (False Reject): `label = 1` nhưng `pred = 0`
* **Accuracy:** `(TP + TN) / (TP + TN + FP + FN)`
* **Precision:** `TP / (TP + FP)` (bằng `0` nếu `TP + FP = 0`)
* **Recall (TPR / TAR tại ngưỡng 0.40):** `TP / (TP + FN)` (bằng `0` nếu `TP + FN = 0`)
* **F1-score:** `2 * Precision * Recall / (Precision + Recall)` (bằng `0` nếu mẫu số bằng `0`)
* **FAR / FMR (False Accept Rate / False Match Rate tại ngưỡng 0.40):** `FP / N_neg`, với `N_neg = TN + FP`
* **FRR / FNMR (False Reject Rate / False Non-Match Rate tại ngưỡng 0.40):** `FN / N_pos`, với `N_pos = TP + FN`
* **ROC-AUC & EER:** Tính trên toàn bộ phân bố `similarity` (không phụ thuộc ngưỡng cố định `0.40`). **EER (Equal Error Rate)** là điểm tại đó `FAR(tau) = FRR(tau)` (nội suy tuyến tính trên đường ROC).
* **TAR@FAR:** Giá trị `TPR` (TAR) lớn nhất đạt được với điều kiện `FPR <= target_far` (`1%`, `0.1%`, `0.01%`).

---

## 3. Kết quả tổng hợp theo từng Dataset và Model

| Dataset | Model | Acc@0.40 | Precision | Recall | F1-score | FAR/FMR | FRR/FNMR | ROC-AUC | EER | TAR@FAR=1% | TAR@FAR=0.1% | TAR@FAR=0.01% |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LFW** (6.000) | `mbf_512d` | `0.8502` | `0.9096` | `0.7777` | `0.8385` | `0.0773` | `0.2223` | `0.9329` | `0.1410` | `0.5007` | `0.2173` | `0.1587` |
| **LFW** (6.000) | `r50_512d` | `0.8098` | `0.9979` | `0.6210` | `0.7656` | `0.0013` | `0.3790` | `0.9830` | `0.0563` | `0.8303` | `0.6097` | `0.2087` |
| **CFP-FP** (7.000) | `mbf_512d` | `0.5127` | `0.9083` | `0.0283` | `0.0549` | `0.0029` | `0.9717` | `0.7034` | `0.3560` | `0.0749` | `0.0211` | `0.0023` |
| **CFP-FP** (7.000) | `r50_512d` | `0.5200` | `0.8365` | `0.0497` | `0.0939` | `0.0097` | `0.9503` | `0.6579` | `0.3803` | `0.0523` | `0.0097` | `0.0003` |
| **AgeDB-30** (6.000) | `mbf_512d` | `0.5328` | `0.6409` | `0.1493` | `0.2422` | `0.0837` | `0.8507` | `0.5994` | `0.4257` | `0.0257` | `0.0050` | `0.0010` |
| **AgeDB-30** (6.000) | `r50_512d` | `0.5293` | `0.5898` | `0.1927` | `0.2905` | `0.1340` | `0.8073` | `0.6101` | `0.4073` | `0.0170` | `0.0023` | `0.0010` |

### Thống kê Cosine Similarity & Confusion Matrix tại `threshold = 0.40`

| Dataset | Model | TP | TN | FP (FA) | FN (FR) | Match mean | Non-match mean | Ngưỡng EER ước lượng |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LFW** | `mbf_512d` | `2.333` | `2.768` | `232` | `667` | `+0.4887` | `+0.2492` | `0.3585` |
| **LFW** | `r50_512d` | `1.863` | `2.996` | `4` | `1.137` | `+0.4336` | `+0.0934` | `0.2256` |
| **CFP-FP** | `mbf_512d` | `99` | `3.490` | `10` | `3.401` | `+0.1942` | `+0.1094` | `0.1487` |
| **CFP-FP** | `r50_512d` | `174` | `3.466` | `34` | `3.326` | `+0.1854` | `+0.1166` | `0.1408` |
| **AgeDB-30** | `mbf_512d` | `448` | `2.749` | `251` | `2.552` | `+0.2441` | `+0.1950` | `0.2090` |
| **AgeDB-30** | `r50_512d` | `578` | `2.598` | `402` | `2.422` | `+0.2427` | `+0.1811` | `0.1606` |

---

## 4. Phân tích lỗi (False Accept / False Reject) & Cơ sở thống kê TAR@FAR
* **Cơ sở thống kê TAR@FAR:** Với `N_neg = 3.000` (LFW, AgeDB-30) và `N_neg = 3.500` (CFP-FP), mức FAR khác 0 nhỏ nhất có thể quan sát trực tiếp là `1/3000 ≈ 0.000333` (`0.0333%`) và `1/3500 ≈ 0.000286` (`0.0286%`). Do đó `TAR@FAR=1%` và `TAR@FAR=0.1%` **đủ cơ sở thống kê**, còn `TAR@FAR=0.01%` (`0.0001`) **không đủ cơ sở thống kê** trên số lượng cặp âm hiện tại và chỉ mang tính tham chiếu nội suy.
* **Trên LFW:** `r50_512d` tách lớp rất tốt khi xét toàn bộ score (`ROC-AUC = 0.9830`, `EER = 0.0563`, `FAR = 0.0013` với chỉ `4` trường hợp False Accept), nhưng tại ngưỡng `0.40` có `1.137` trường hợp False Reject (`FRR = 0.3790`). `mbf_512d` đạt `Accuracy@0.40 = 0.8502` và `Recall = 0.7777` (ít FN hơn: `667`), nhưng có `232` False Accept (`FAR = 0.0773`).
* **Trên CFP-FP và AgeDB-30:** Điểm similarity trung bình của cặp cùng người chỉ khoảng `0.1854–0.2441` (thấp hơn ngưỡng `0.40`), khiến số lượng False Reject chiếm đa số (`FRR` từ `0.8073` đến `0.9717`) và độ tách biệt giữa hai lớp bị thu hẹp (`ROC-AUC` từ `0.5994` đến `0.7034`).

---

## 5. Hạn chế và ghi chú kiểm chứng dữ liệu
* **Tiền xử lý ảnh:** Ảnh đầu vào được resize trực tiếp về `112x112` và chuẩn hóa theo quy trình benchmark hiện tại mà chưa qua bước phát hiện khuôn mặt & căn chỉnh 5 điểm landmark chuẩn; điều này ảnh hưởng rõ rệt đến các bộ có góc nghiêng lớn (`CFP-FP`) hoặc biến thiên tuổi tác (`AgeDB-30`).
* **Nguồn tải, license & protocol dataset:** Cần bổ sung/xác minh đầy đủ nguồn gốc tải về, điều khoản license/sử dụng và đối chiếu protocol chuẩn của từng bộ (LFW, CFP-FP, AgeDB-30) trước khi gộp vào hồ sơ bàn giao cuối cùng.
* **Biểu đồ đính kèm (`plots/`):** `plots/roc_curves.png`, `plots/score_distributions.png`, `plots/confusion_matrices.png`.