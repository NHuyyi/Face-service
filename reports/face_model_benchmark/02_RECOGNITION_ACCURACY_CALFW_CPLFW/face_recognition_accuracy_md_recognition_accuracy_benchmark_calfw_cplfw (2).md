# FACE_RECOGNITION_ACCURACY.md — Recognition Accuracy Benchmark (CALFW & CPLFW)

## 1. Phạm vi, nguồn dữ liệu và cấu hình đánh giá

* **Mô hình so sánh:** `R50 512D` (`w600k_r50.onnx`) và `MBF 512D` (`w600k_mbf.onnx`) trên cả 2 bộ dữ liệu.
* **Pipeline đánh giá hiện tại:** **`unaligned_direct_resize_112x112`** (ảnh đầu vào từ thư mục `aligned images/` được resize trực tiếp về `112x112`, chưa qua bước phát hiện khuôn mặt & căn chỉnh 5 điểm landmark chuẩn ArcFace). Pipeline **Aligned 5-pt (ArcFace)** sẽ được thực hiện ở giai đoạn tiếp theo để đối chiếu.
* **Ngưỡng quyết định cố định:** `threshold = 0.40` (áp dụng thống nhất cho cả hai mô hình và cả hai dataset trong các chỉ số phụ thuộc quyết định Match/Non-match; tách biệt với ngưỡng EER hoặc 10-fold CV).
* **Nguyên tắc báo cáo:** Không gộp các dataset thành một accuracy duy nhất; đánh giá riêng từng bộ dữ liệu. *(RFW đã chính thức được loại trừ theo thống nhất nhóm trong `manifest_calfw_cplfw_3.json`.)*

### 1.1. Manifest bộ dữ liệu (`manifest_calfw_cplfw_3.json`)

| Dataset | Archive | Nguồn tải (`source_url`) | Ngày tải | Quy mô cặp (`Same / Diff`) | Pair List File | Trường `sha256` *(cần cập nhật)* | Ghi chú bản quyền |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **CALFW** | `calfw.zip` | [Google Drive](https://drive.google.com/file/d/1_cYgy7VFCy6JqkR8EvOxCVS02jHN1ozm/view) | `2026-12-26` | **6.000** (`3.000 / 3.000`) | `pairs_calfw.txt` | `pairs_CALFW.txt` | Kiểm tra điều khoản upstream; không commit ảnh lên repo |
| **CPLFW** | `cplfw.zip` | [Google Drive](https://drive.google.com/file/d/1aInOZtuvKkiV-Gtitcv1-daZshL-8PAE/view) | `2026-12-26` | **6.000** (`3.000 / 3.000`) | `pairs_cplfw.txt` | `pairs_CPLFW.txt` | Kiểm tra điều khoản upstream; không commit ảnh lên repo |

* **Đường dẫn lưu trữ cục bộ:**
  * `CALFW`: `C:\Users\ASUS\Downloads\face_benchmark\data\calfw`
  * `CPLFW`: `C:\Users\ASUS\Downloads\face_benchmark\data\cplfw`

### 1.2. Môi trường thực thi & Model Checksums

* **Hệ điều hành:** `Windows-11-10.0.26300-SP0`
* **Python:** `3.12.9`
* **ONNX Runtime:** `1.32.0`
  * Providers khả dụng: `['AzureExecutionProvider', 'CPUExecutionProvider']`
  * Provider thực chạy (và ép cứng trong script đối chứng RGB vs BGR): `CPUExecutionProvider`
* **Cấu hình suy luận:** `batch_size = 1`, `USE_FLIP_TTA = True`, kích thước đầu vào `112x112`, chuẩn hóa `(x / 127.5) - 1.0`, hệ màu `RGB`.
* **SHA-256 `w600k_r50.onnx`:** `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43`
* **SHA-256 `w600k_mbf.onnx`:** `9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f`

---

## 2. Định nghĩa các chỉ số (Metrics)

Đặt `label = 1` cho cặp cùng danh tính (Match) và `label = 0` cho cặp khác danh tính (Non-match); `pred = 1` nếu `similarity >= 0.40`, ngược lại `pred = 0`.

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
* **ROC-AUC & EER:** Tính trên toàn bộ phân bố `similarity` (không phụ thuộc ngưỡng cố định `0.40`). **EER (Equal Error Rate)** là điểm tại đó `FAR(tau) = FRR(tau)`.
* **TAR@FAR:** Giá trị `TPR` (TAR) lớn nhất đạt được với điều kiện `FPR <= target_far` (`1%`, `0.1%`, `0.01%`).

---

## 3. Kết quả tổng hợp theo từng Dataset và Model *(Unaligned Baseline)*

### 3.1. Chỉ số tại ngưỡng cố định `threshold = 0.40` & ROC-AUC

| Dataset | Model | Acc@0.40 | Precision | Recall | F1-score | FAR/FMR | FRR/FNMR | ROC-AUC |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CALFW** (6.000) | `r50_512d` | `0.6808` | `0.8765` | `0.4210` | `0.5688` | `0.0593` | `0.5790` | `0.8088` |
| **CALFW** (6.000) | `mbf_512d` | `0.6050` | `0.5897` | `0.6903` | `0.6361` | `0.4803` | `0.3097` | `0.6596` |
| **CPLFW** (6.000) | `r50_512d` | `0.6483` | `0.8672` | `0.3503` | `0.4991` | `0.0537` | `0.6497` | `0.7725` |
| **CPLFW** (6.000) | `mbf_512d` | `0.6102` | `0.6156` | `0.5867` | `0.6008` | `0.3663` | `0.4133` | `0.6588` |

*(Ghi chú: Các giá trị `Precision`, `Recall`, `F1-score`, `FAR/FMR`, `FRR/FNMR` được tính trực tiếp từ ma trận nhầm lẫn tại `threshold = 0.40`. Riêng kết quả **10-fold CV tối ưu ngưỡng** của `mbf_512d` trên CALFW đạt `61.35% +/- 2.47%` — được báo cáo tách biệt với baseline cố định `0.40`.)*

### 3.2. Confusion Matrix tại `threshold = 0.40`

| Dataset | Model | TP | TN | FP (FA) | FN (FR) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **CALFW** (6.000) | `r50_512d` | `1.263` | `2.822` | `178` | `1.737` |
| **CALFW** (6.000) | `mbf_512d` | `2.071` | `1.559` | `1.441` | `929` |
| **CPLFW** (6.000) | `r50_512d` | `1.051` | `2.839` | `161` | `1.949` |
| **CPLFW** (6.000) | `mbf_512d` | `1.760` | `1.901` | `1.099` | `1.240` |

### 3.3. Chỉ số EER, Ngưỡng EER, TAR@FAR và phân bố Match / Non-match

*(Nguồn: `eer_tar_mean_std_summary.csv` & đối chiếu chéo với `accuracy_metrics_summary_4.csv` / `accuracy_metrics_summary.csv`.)*

| Dataset | Model | EER | EER Thr | TAR@1% | TAR@0.1% | TAR@0.01% *(ref)* | Match Mean ± Std | Non-match Mean ± Std |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CALFW** | `r50_512d` | `0.2630` | `0.2884` | `0.1913` | `0.0600` | `0.0053` | `0.3737 ± 0.1329` | `0.2255 ± 0.1048` |
| **CALFW** | `mbf_512d` | `0.3835` | `0.4275` | `0.0527` | `0.0103` | `0.0087` | `0.4666 ± 0.1277` | `0.3961 ± 0.1148` |
| **CPLFW** | `r50_512d` | `0.2987` | `0.2666` | `0.1840` | `0.0753` | `0.0123` | `0.3448 ± 0.1379` | `0.2127 ± 0.1093` |
| **CPLFW** | `mbf_512d` | `0.3877` | `0.3916` | `0.0480` | `0.0137` | `0.0067` | `0.4289 ± 0.1245` | `0.3597 ± 0.1171` |

> *Ghi chú đối chiếu:* `accuracy_metrics_summary.csv` và `eer_tar_mean_std_summary.csv` khớp nhau ở mức làm tròn (`<= 4e-5`), riêng `EER` của `CALFW` + `mbf_512d` lệch nhỏ `0.0002` (`0.3837` vs `0.3835`) do cách chọn điểm/nội suy trên `roc_curve`.

### 3.4. Kết quả đối chứng kênh màu RGB vs BGR (`CALFW` + `r50_512d`, Unaligned)

*(Nguồn: `calfw_r50_rgb_vs_bgr.csv` — 6.000 cặp, `sim_rgb` khớp `calfw_results_3.csv` / `calfw_results.csv` với sai số `<= 5e-7`, `label` khớp `6.000/6.000`.)*

| Chỉ số | RGB | BGR | Chênh lệch (BGR − RGB) |
| :--- | :---: | :---: | :---: |
| **Accuracy @ 0.40** | **`0.6808`** | `0.6467` | `−0.0342` |
| **Precision** | **`0.8765`** | `0.8099` | `−0.0666` |
| **Recall** | **`0.4210`** | `0.3833` | `−0.0377` |
| **F1-score** | **`0.5688`** | `0.5204` | `−0.0484` |
| **Confusion Matrix (TP / TN / FP / FN)** | `1263 / 2822 / 178 / 1737` | `1150 / 2730 / 270 / 1850` | — |
| **FAR @ 0.40** | **`0.0593`** | `0.0900` | `+0.0307` |
| **FRR @ 0.40** | **`0.5790`** | `0.6167` | `+0.0377` |
| **ROC-AUC** | **`0.8088`** | `0.7531` | `−0.0556` |
| **EER** | **`0.2630`** | `0.3117` | `+0.0487` |
| **Ngưỡng EER ước lượng** | `0.2884` | `0.2965` | `+0.0081` |
| **TAR @ FAR = 1%** | **`0.1913`** | `0.1033` | `−0.0880` |
| **TAR @ FAR = 0.1%** | **`0.0600`** | `0.0293` | `−0.0307` |
| **TAR @ FAR = 0.01%** *(ref)* | `0.0053` | `0.0077` | `+0.0023` |
| **Match Mean ± Std** | `0.3737 ± 0.1329` | `0.3639 ± 0.1280` | `−0.0097` |
| **Non-match Mean ± Std** | `0.2255 ± 0.1048` | `0.2486 ± 0.1095` | `+0.0231` |

* **Kết luận đối chứng:** Tương quan giữa `sim_rgb` và `sim_bgr` đạt `r = 0.9012`, độ lệch trung bình `sim_bgr - sim_rgb = +0.0067` (std `0.0612`). **RGB vượt trội rõ rệt so với BGR** vì việc đảo kênh kéo điểm trung bình `non-match` tăng từ `0.2255` lên `0.2486` (làm `FAR` tăng từ `5.93%` lên `9.00%`). Vì vậy, pipeline chuẩn tiếp tục **khóa cứng đầu vào `RGB`**.

---

## 4. Phân tích trực quan từ biểu đồ Benchmark (`plots/`)

### 4.1. ROC Curves (`plots/roc_curves_2.png`)
![ROC Curves](plots/roc_curves_2.png)

* Đường cong ROC của **`r50_512d` (xanh dương)** nằm cao hơn đáng kể so với **`mbf_512d` (cam)** trên toàn bộ dải FPR ở cả hai bộ dữ liệu:
  * **CALFW:** `AUC = 0.8088` (`r50_512d`) vs `0.6596` (`mbf_512d`) — chênh lệch `+0.1492`.
  * **CPLFW:** `AUC = 0.7725` (`r50_512d`) vs `0.6588` (`mbf_512d`) — chênh lệch `+0.1137`.
* Ở vùng **FAR thấp (`< 0.1`)**, `r50_512d` vẫn giữ độ dốc tốt, trong khi `mbf_512d` tiến rất gần đường chéo ngẫu nhiên, xác nhận kiến trúc nhẹ suy giảm mạnh khả năng tách biệt trên ảnh chưa căn chỉnh chuẩn.

### 4.2. Score Distributions (`plots/score_distributions_2.png`)
![Score Distributions](plots/score_distributions_2.png)

* **`r50_512d`:** Đỉnh phân bố *Non-match* (xanh) nằm quanh `~0.20`, trong khi *Match* (cam) trải rộng từ `~0.15` đến `~0.60`. Đường ngưỡng cố định **`thr = 0.40`** (nét đứt đỏ) cắt rất sâu vào phần thân của phân bố *Match*, giải thích trực quan vì sao **FAR rất thấp** nhưng **FRR lại cao (`57.9%` / `65.0%`)**.
* **`mbf_512d`:** Cả hai phân bố *Match* và *Non-match* đều bị đẩy lệch sang phải và chồng lấn mạnh quanh `0.35–0.45`. Đường **`thr = 0.40`** nằm ngay giữa vùng giao thoa dày đặc nhất, khiến cả số lượng *False Accept* lẫn *False Reject* đều ở mức rất cao.

### 4.3. Confusion Matrices (`plots/confusion_matrices_2.png`)
![Confusion Matrices](plots/confusion_matrices_2.png)

* **`r50_512d`:** Tối ưu mạnh cho độ an toàn (`TN` rất cao: `2.822` trên CALFW và `2.839` trên CPLFW; `FP` thấp: `178` và `161`), nhưng đánh đổi bằng lượng `FN` lớn (`1.737` và `1.949`).
* **`mbf_512d`:** Trên CALFW bắt được nhiều cặp cùng người (`TP = 2.071`) nhưng nhận nhầm tới `1.441` cặp khác người (`FP`). Trên CPLFW sai số phân bổ khá cân bằng giữa `FP = 1.099` và `FN = 1.240`, phản ánh khả năng phân loại chỉ nhỉnh hơn ngẫu nhiên.

### 4.4. Đối chứng RGB vs BGR (`plots/calfw_r50_unaligned_rgb_vs_bgr_roc_diff_2.png`)
![RGB vs BGR ROC and Difference Distribution](plots/calfw_r50_unaligned_rgb_vs_bgr_roc_diff_2.png)

* **Biểu đồ trái (ROC trên trục log FPR):** Đường **RGB (`AUC = 0.8088`)** nằm trên đường **BGR (`AUC = 0.7531`)** xuyên suốt từ `FPR = 10^-3` đến `10^0`, chứng minh sai khác kênh màu ảnh hưởng nặng ngay cả ở vùng bảo mật cao (`TAR@FAR = 1%` tụt từ `19.13%` xuống `10.33%`).
* **Biểu đồ phải (`sim_bgr - sim_rgb`):** Dù độ lệch trung bình toàn tập nhỏ (`+0.0067`), biểu đồ phân tách rõ hai hướng dịch chuyển bất lợi:
  * Nhóm **Same (`label = 1`, xanh dương)** lệch nhẹ về phía âm (điểm tương đồng cùng người bị kéo giảm).
  * Nhóm **Diff (`label = 0`, cam)** lệch rõ về phía dương (điểm tương đồng khác người bị kéo tăng), gây xói mòn trực tiếp biên độ tách lớp.

---

## 5. Phân tích lỗi (False Accept / False Reject) & Cơ sở thống kê TAR@FAR

* **Cơ sở thống kê TAR@FAR:** Với `N_neg = 3.000` (CALFW và CPLFW), mức FAR khác `0` nhỏ nhất có thể quan sát trực tiếp là `1 / 3000 ≈ 0.000333` (`0.0333%`). Theo cờ kiểm tra trong `accuracy_metrics_summary.csv` / `accuracy_metrics_summary_4.csv`:
  * **`TAR@FAR = 1%`:** `stat_ok_1% = True` (đủ cơ sở thống kê).
  * **`TAR@FAR = 0.1%` và `0.01%`:** `False` (trong đó `TAR@FAR = 0.01%` không đủ cơ sở thống kê trực tiếp trên `3.000` cặp âm và chỉ mang tính nội suy/tham chiếu).
* **Tác động của ngưỡng cố định `0.40`:**
  * **`r50_512d`:** Khả năng tách lớp tốt hơn rõ rệt (`ROC-AUC = 0.8088` trên CALFW và `0.7725` trên CPLFW). Tại ngưỡng `0.40`, mô hình giữ được **FAR thấp** (`0.0593` và `0.0537`), nhưng gặp tình trạng **FRR rất cao** (`0.5790` và `0.6497`) do ngưỡng `0.40` cao hơn nhiều so với ngưỡng EER thực tế (`0.2884` và `0.2666`).
  * **`mbf_512d`:** Phân phối điểm *Match* và *Non-match* chồng lấn mạnh và đều bị đẩy lên cao quanh `0.40` (`Match = 0.4666 / 0.4289`, `Non-match = 0.3961 / 0.3597`), dẫn đến **FAR rất cao** (`0.4803` trên CALFW với `1.441` False Accept; `0.3663` trên CPLFW với `1.099` False Accept).

### 5.1. Kiểm chứng Top 5 cặp lỗi cực đoan (trên `r50_512d`)

Qua kiểm tra trực tiếp từ `calfw_results_3.csv` / `calfw_results.csv` và `cplfw_results.csv` (đối chiếu nguồn cặp với `calfw_pairs_2.csv` và `cplfw_pairs_2.csv`), **pipeline ghép cặp và gán nhãn hoạt động chính xác** (không có lỗi đảo nhãn hay ghép nhầm danh tính).

**CALFW — Top 5 False Negative (`label = 1`, similarity thấp nhất):**

| `pair_idx` | `similarity` | `img1` | `img2` |
| :---: | :---: | :--- | :--- |
| `2905` | `-0.1292` | `Henrique_Meirelles_0001.jpg` | `Henrique_Meirelles_0002.jpg` |
| `661` | `-0.0248` | `Claude_Jorda_0001.jpg` | `Claude_Jorda_0004.jpg` |
| `2435` | `-0.0012` | `Eduardo_Romero_0001.jpg` | `Eduardo_Romero_0002.jpg` |
| `1772` | `0.0068` | `Robert_Nardelli_0001.jpg` | `Robert_Nardelli_0003.jpg` |
| `498` | `0.0166` | `Mike_Sherman_0001.jpg` | `Mike_Sherman_0003.jpg` |

**CALFW — Top 5 False Positive (`label = 0`, similarity cao nhất):**

| `pair_idx` | `similarity` | `img1` | `img2` |
| :---: | :---: | :--- | :--- |
| `5093` | `0.7013` | `Cheryl_Hines_0001.jpg` | `Kyra_Sedgwick_0002.jpg` |
| `3055` | `0.6363` | `Jeanne_Moreau_0002.jpg` | `Valerie_Harper_0004.jpg` |
| `4504` | `0.6333` | `Cyndi_Thompson_0004.jpg` | `Megan_Mullally_0001.jpg` |
| `5296` | `0.5838` | `Kathryn_Morris_0004.jpg` | `Nicole_Hiltz_0001.jpg` |
| `4382` | `0.5764` | `Alec_Baldwin_0001.jpg` | `Ben_Affleck_0002.jpg` |

**CPLFW — Top 5 False Negative (`label = 1`, similarity thấp nhất):**

| `pair_idx` | `similarity` | `img1` | `img2` |
| :---: | :---: | :--- | :--- |
| `2628` | `-0.1401` | `Natasha_Henstridge_1.jpg` | `Natasha_Henstridge_2.jpg` |
| `2819` | `-0.1064` | `Ray_Liotta_1.jpg` | `Ray_Liotta_3.jpg` |
| `1258` | `-0.0727` | `Adrian_Murrell_1.jpg` | `Adrian_Murrell_2.jpg` |
| `2599` | `-0.0581` | `Michel_Duclos_1.jpg` | `Michel_Duclos_3.jpg` |
| `742` | `-0.0478` | `Warren_Buffett_1.jpg` | `Warren_Buffett_3.jpg` |

**CPLFW — Top 5 False Positive (`label = 0`, similarity cao nhất):**

| `pair_idx` | `similarity` | `img1` | `img2` |
| :---: | :---: | :--- | :--- |
| `3759` | `0.6487` | `Martin_Brodeur_2.jpg` | `Todd_MacCulloch_2.jpg` |
| `5172` | `0.5521` | `Olivia_Newton-John_1.jpg` | `Suzanne_Somers_1.jpg` |
| `3849` | `0.5484` | `Carly_Fiorina_1.jpg` | `Judy_Genshaft_1.jpg` |
| `4109` | `0.5434` | `Madonna_1.jpg` | `Sarah_Jessica_Parker_1.jpg` |
| `3288` | `0.5420` | `Geovani_Lapentti_2.jpg` | `Lleyton_Hewitt_2.jpg` |

> **Nhận xét lỗi chéo giữa hai mô hình:** Các cặp cực đoan như `pair 2905` (`Henrique_Meirelles`), `pair 5093` (`Cheryl_Hines` ↔ `Kyra_Sedgwick`), `pair 2628` (`Natasha_Henstridge`), `pair 2819` (`Ray_Liotta`) và `pair 5172` (`Olivia_Newton-John` ↔ `Suzanne_Somers`) đều nằm trong nhóm lỗi nặng nhất của cả `r50_512d` lẫn `mbf_512d`.

---

## 6. Hạn chế, kiểm chứng dữ liệu & Danh mục bàn giao

* **Tiền xử lý ảnh & Alignment:** Kết quả trong báo cáo này là **Unaligned baseline** (`unaligned_direct_resize_112x112`, chưa qua 5-point ArcFace alignment). Điều này ảnh hưởng rõ rệt đến các bộ dữ liệu có biến thiên tuổi tác (`CALFW`) hoặc góc nghiêng lớn (`CPLFW`).
* **Lỗi phát hiện mặt khi chuẩn bị Aligned 5-pt:** Tệp `align_failures.csv` ghi nhận **41 trường hợp `no_face_detected`** (toàn bộ thuộc **CPLFW**, 0 trường hợp trên CALFW), cần xử lý fallback (`fallback_resize_112` hoặc flip/det_score thấp) trước khi đối chiếu công bằng.
* **Trạng thái đối chứng kênh màu:** Đã hoàn thành đối chứng **RGB vs BGR** cho `CALFW` + `r50_512d` (mục 3.4 & 4.4). Việc mở rộng đối chứng cho `mbf_512d` / `CPLFW` và chạy lại toàn bộ sau khi **5-point alignment** là hạng mục tiếp theo (pending).
* **Ghi chú cần cập nhật ở file phụ trợ trước khi chốt đóng gói:**
  * `manifest_calfw_cplfw_3.json`: Trường `sha256` hiện đang ghi tên file (`pairs_CALFW.txt` / `pairs_CPLFW.txt`) thay vì mã băm SHA-256 thật; cần thay bằng SHA-256 thật và đồng bộ chữ hoa/thường của `pair_list_file`.
  * `accuracy_metrics_summary.csv` / `accuracy_metrics_summary_4.csv`: Nên bổ sung cột `pipeline = unaligned_direct_resize_112x112` để đồng nhất schema với `eer_tar_mean_std_summary.csv`.
  * **Kiểm tra tệp CSV đính kèm ở các đợt cập nhật:** Các tệp phiên bản gửi kèm (`calfw_r50_rgb_vs_bgr_3.csv`, `cplfw_results_3.csv`, `similarity_scores_3.csv`, `run_metadata_3.csv`, `align_failures_2.csv`, `align_failures (1).csv`, `eer_tar_mean_std_summary_3.csv`, `eer_tar_mean_std_summary (1).csv`, `accuracy_metrics_summary_3.csv`, và 4 tệp mới nhất gồm `accuracy_metrics_summary_4.csv`, `calfw_results_3.csv`, `cplfw_pairs_2.csv`, `calfw_pairs_2.csv`) hiện **rỗng** trong phần đính kèm — chỉ đóng vai trò đối chiếu tên/phiên bản, cần giữ bản gốc đầy đủ khi đóng gói repo.

### Danh mục file & biểu đồ đính kèm (`report_calfw_cplfw/`)

* **Metadata & Manifest:** `run_metadata.csv` (ref: `run_metadata_3.csv`), `manifest_calfw_cplfw_3.json`
* **Bảng tổng hợp & kết quả chi tiết:**
  * `accuracy_metrics_summary.csv` (ref: `accuracy_metrics_summary_3.csv`, `accuracy_metrics_summary_4.csv`)
  * `eer_tar_mean_std_summary.csv` (ref: `eer_tar_mean_std_summary_3.csv`, `eer_tar_mean_std_summary (1).csv`)
  * `calfw_r50_rgb_vs_bgr.csv` (ref: `calfw_r50_rgb_vs_bgr_3.csv`), `similarity_scores.csv` (ref: `similarity_scores_3.csv`)
  * `calfw_results.csv` (ref: `calfw_results_3.csv`), `cplfw_results.csv` (ref: `cplfw_results_3.csv`)
  * `calfw_pairs.csv` (ref: `calfw_pairs_2.csv`), `cplfw_pairs.csv` (ref: `cplfw_pairs_2.csv`)
  * `align_failures.csv` (ref: `align_failures_2.csv`, `align_failures (1).csv`)
* **Biểu đồ trực quan (`report_calfw_cplfw/plots/` — toàn bộ thuộc Unaligned baseline):**
  * `roc_curves_2.png`
  * `score_distributions_2.png`
  * `confusion_matrices_2.png`
  * `calfw_r50_unaligned_rgb_vs_bgr_roc_diff_2.png` *(chỉ giữ 1 bản duy nhất)*

---

## 7. Kết luận và khuyến nghị triển khai

* **`r50_512d` (`w600k_r50.onnx`) vượt trội về chất lượng tách lớp và độ an toàn (Precision / FAR / EER):**
  * Đạt `ROC-AUC` cao hơn rõ rệt trên cả hai bộ dữ liệu: **`0.8088`** vs `0.6596` trên **CALFW** (`+0.1492`) và **`0.7725`** vs `0.6588` trên **CPLFW** (`+0.1137`).
  * Giảm **EER** mạnh: **`0.2630`** vs `0.3835` trên **CALFW** (`−12.05` điểm %) và **`0.2987`** vs `0.3877` trên **CPLFW** (`−8.90` điểm %); đồng thời vượt trội ở `TAR@FAR = 1%` và `0.1%`.
  * Tại ngưỡng cố định `0.40`, `r50_512d` đạt **Accuracy** cao hơn (`0.6808` vs `0.6050` trên CALFW; `0.6483` vs `0.6102` trên CPLFW) và giữ **FAR rất thấp** (`5.93%` và `5.37%`).
* **`mbf_512d` (`w600k_mbf.onnx`) ưu tiên tốc độ nhưng suy giảm mạnh khả năng phân biệt ở baseline Unaligned:** Phân phối điểm chồng lấn lớn và lệch phải, dẫn đến `FAR` rất cao (`48.03%` CALFW; `36.63%` CPLFW) tại ngưỡng `0.40`.
* **Khuyến nghị triển khai:**
  * Chọn **`r50_512d`** với đầu vào **`RGB`** làm mô hình chính cho các bài toán yêu cầu độ chính xác và tính bảo mật cao, kết hợp tinh chỉnh ngưỡng quyết định theo tập validation thực tế (gần ngưỡng EER `~0.27–0.29`) thay vì giữ cứng `0.40`.