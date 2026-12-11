# BÁO CÁO HOÀN THÀNH DỌN DẸP TÀI LIỆU (PHASE 5)

**Phạm vi:** `reports/face_model_benchmark/04_STRESS_RELIABILITY/`

---

## 1. Git Baseline Trước Và Sau

- **Trước khi thực hiện:**
  - Branch: `main`
  - HEAD: `36ea9c43744295078abb6ac050d7a87b01503f74` (`36ea9c4 Merge pull request #21 from NHuyyi/feature/threshold-calibration`)
  - `git status --short`: `M .gitignore`, `?? models/det_10g.onnx`, `?? models/retinaface.onnx`, `?? models/w600k_mbf.onnx`, `?? models/w600k_r50.onnx`, `?? reports/face_model_benchmark/`
  - `git diff --stat`: `.gitignore | 2 +-`
- **Sau khi hoàn thành:**
  - Branch, HEAD và `.gitignore` giữ nguyên hoàn toàn. Không có thay đổi nào ngoài `reports/face_model_benchmark/04_STRESS_RELIABILITY/`. Không sử dụng `git reset`, `git clean`, `git stash`, `git checkout`, `git restore`, `commit` hay `push`.

---

## 2. Tổng Số File Markdown Ban Đầu

- Tổng số file `.md` ban đầu (ngoài `.venv-benchmark`): **`16`** file.

---

## 3. Số File Giữ Lại

- Số file gốc giữ lại: **`9`** file (gồm `7` file chính thức/hướng dẫn bắt buộc giữ và `2` file `RETAINED_UNCERTAIN`).
- Cộng thêm `2` file quản lý cleanup tại thư mục này (`DOCUMENT_CLEANUP_PLAN.md` và `DOCUMENT_CLEANUP_REPORT.md`), tổng số file `.md` sau dọn dẹp là **`11`** file.

---

## 4. Số File Đã Xóa

- Tổng số file `.md` đã xóa: **`7`** file.

---

## 5. Danh Sách File Đã Xóa Và Lý Do Cụ Thể

| File đã xóa | Lý do xóa | Tài liệu thay thế |
|---|---|---|
| `PHASE_1_SETUP_REPORT.md` | Báo cáo setup môi trường benchmark & Locust trung gian | `benchmark/README.md`, `FINAL_STRESS_TEST_REPORT.md` |
| `PHASE_1_FINAL_REVIEW.md` | Báo cáo review nhỏ sau setup Locust, không còn giá trị độc lập | `benchmark/README.md` |
| `PHASE_2_PILOT_REPORT.md` | Số liệu Locust Pilot Phase 2 đã được tổng hợp đầy đủ | `FINAL_COMPARISON_REPORT/data/locust_pilot_comparison.csv`, `FINAL_STRESS_TEST_REPORT.md` (Mục 6) |
| `PHASE_3_PREFLIGHT_REPORT.md` | Báo cáo tạm thời bị BLOCKED theo ngưỡng RAM cũ trước khi chạy chính thức | `FINAL_STRESS_TEST_REPORT.md`, `FINAL_COMPARISON_REPORT/analysis/data_validation_report.md` |
| `PHASE_3_MBF_OFFICIAL_STRESS_REPORT.md` | Số liệu 3 stage MBF đã được hợp nhất đầy đủ vào báo cáo cuối | `FINAL_COMPARISON_REPORT/data/async_mbf_summary.csv`, `r50_mbf_comparison.csv`, `FINAL_STRESS_TEST_REPORT.md` (Mục 7.2, 8) |
| `PHASE_D_CODE_REVIEW_FIX_REPORT.md` | Báo cáo sửa lỗi code review trung gian của công cụ Asyncio | `benchmark/README_ASYNC_STRESS.md` |
| `PHASE_D1_FINAL_SAFETY_FIX_REPORT.md` | Báo cáo sửa lỗi safety review vòng cuối của công cụ Asyncio | `benchmark/README_ASYNC_STRESS.md` |

---

## 6. Danh Sách Tài Liệu Chính Thức Còn Lại

1. `FINAL_COMPARISON_REPORT/FINAL_STRESS_TEST_REPORT.md` — Báo cáo tổng hợp cuối cùng.
2. `FINAL_COMPARISON_REPORT/README.md` — Chỉ mục bộ báo cáo cuối.
3. `FINAL_COMPARISON_REPORT/analysis/statistical_analysis.md` — Phân tích thống kê.
4. `FINAL_COMPARISON_REPORT/analysis/data_validation_report.md` — Kiểm tra chất lượng dữ liệu.
5. `benchmark/README.md` — Hướng dẫn bộ công cụ benchmark & Locust.
6. `benchmark/README_ASYNC_STRESS.md` — Hướng dẫn công cụ Asyncio Stress Test.
7. `STANDALONE_EXECUTION_GUIDE.md` — Hướng dẫn chạy độc lập không cần IDE.
8. `PHASE_0_STRESS_TEST_AUDIT.md` — Tài liệu audit gốc (`RETAINED_UNCERTAIN`).
9. `PHASE_ASYNC_IMPLEMENTATION_REPORT.md` — Tài liệu thiết kế công cụ Asyncio (`RETAINED_UNCERTAIN`).
10. `DOCUMENT_CLEANUP_PLAN.md` — Kế hoạch phân loại trước khi dọn dẹp.
11. `DOCUMENT_CLEANUP_REPORT.md` — Báo cáo hoàn thành dọn dẹp (file này).

---

## 7. Kết Quả Kiểm Tra Liên Kết Markdown

- Đã kiểm tra toàn bộ **`25`** liên kết nội bộ (`.md`, `.csv`, `.png`) trên tất cả file `.md` còn lại.
- Số liên kết bị hỏng (`BROKEN_LINKS`): **`0`**.

---

## 8. Xác Nhận Bảo Toàn Dữ Liệu Gốc Và Source Code

- Không xóa hoặc chỉnh sửa bất kỳ file dữ liệu hay mã nguồn nào trong `04_STRESS_RELIABILITY/` (ngoài `.venv-benchmark`):
  - `*.csv`: `28` file (gồm dữ liệu gốc Locust Pilot, `requests.csv`, `resources.csv`, `dataset_manifest.csv` và `5` CSV tổng hợp).
  - `*.json`: `10` file (gồm `summary.json` các lượt chạy, `one_shot_manifest.json`, `mbf_manifest.json`, `async_stress_config.example.json`).
  - `*.log`: `7` file (`execution.log` các lượt chạy và Pilot).
  - `*.png`: `5` biểu đồ trong `FINAL_COMPARISON_REPORT/charts/`.
  - `*.py`: `4` file công cụ benchmark trong `benchmark/`.
- Toàn bộ `app/`, `tests/`, `models/`, `.venv/` và `.gitignore` không bị tác động.

---

## 9. Các File Chưa Chắc Chắn Được Giữ Lại (`RETAINED_UNCERTAIN`)

- `PHASE_0_STRESS_TEST_AUDIT.md`: Giữ lại vì chứa thông tin audit API/model/SHA-256 gốc phục vụ kiểm chứng.
- `PHASE_ASYNC_IMPLEMENTATION_REPORT.md`: Giữ lại vì ghi nhận thiết kế kiến trúc ban đầu của công cụ Asyncio Stress Test.

---

## 10. Git Status Sau Khi Hoàn Thành

- `main` @ `36ea9c43744295078abb6ac050d7a87b01503f74`
- `M .gitignore` (thay đổi có sẵn từ trước)
- `?? models/*.onnx`
- `?? reports/face_model_benchmark/`
