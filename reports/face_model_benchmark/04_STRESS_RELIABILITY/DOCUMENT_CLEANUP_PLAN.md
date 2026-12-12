# KẾ HOẠCH DỌN DẸP TÀI LIỆU MARKDOWN (PHASE 5.2)

**Phạm vi:** `reports/face_model_benchmark/04_STRESS_RELIABILITY/`  
**Tổng số file `.md` ban đầu:** `16`

---

## 1. Danh Sách KEEP (`9` file)

| File | Dung lượng | Vai trò / Lý do giữ |
|---|---:|---|
| `FINAL_COMPARISON_REPORT/FINAL_STRESS_TEST_REPORT.md` | 13,110 B | Báo cáo tổng hợp cuối cùng chính thức (bắt buộc giữ) |
| `FINAL_COMPARISON_REPORT/README.md` | 2,178 B | Chỉ mục bộ báo cáo cuối cùng (bắt buộc giữ) |
| `FINAL_COMPARISON_REPORT/analysis/statistical_analysis.md` | 4,932 B | Phân tích thống kê hiệu năng và độ tin cậy (bắt buộc giữ) |
| `FINAL_COMPARISON_REPORT/analysis/data_validation_report.md` | 4,447 B | Báo cáo kiểm tra chéo và chất lượng dữ liệu (bắt buộc giữ) |
| `benchmark/README.md` | 1,535 B | Hướng dẫn cấu trúc công cụ và chạy Locust |
| `benchmark/README_ASYNC_STRESS.md` | 2,839 B | Hướng dẫn sử dụng công cụ Asyncio Stress Test (`concurrent_api_stress.py`) |
| `STANDALONE_EXECUTION_GUIDE.md` | 11,351 B | Hướng dẫn chạy kiểm thử độc lập không cần IDE |
| `PHASE_0_STRESS_TEST_AUDIT.md` | 15,088 B | `RETAINED_UNCERTAIN` – Chứa thông tin audit API/model gốc phục vụ kiểm chứng |
| `PHASE_ASYNC_IMPLEMENTATION_REPORT.md` | 7,279 B | `RETAINED_UNCERTAIN` – Tài liệu thiết kế công cụ Asyncio (Phase A–C) |

---

## 2. Danh Sách DELETE (`7` file)

| File | Dung lượng | Lý do xóa | Tài liệu thay thế |
|---|---:|---|---|
| `PHASE_1_SETUP_REPORT.md` | 7,872 B | Báo cáo bước setup môi trường trung gian đã hoàn tất | `benchmark/README.md`, `FINAL_STRESS_TEST_REPORT.md` |
| `PHASE_1_FINAL_REVIEW.md` | 4,503 B | Ghi nhận review setup Locust trung gian, không còn giá trị tham khảo độc lập | `benchmark/README.md` |
| `PHASE_2_PILOT_REPORT.md` | 7,639 B | Toàn bộ số liệu Locust Pilot đã được tổng hợp đầy đủ | `FINAL_COMPARISON_REPORT/data/locust_pilot_comparison.csv`, `FINAL_STRESS_TEST_REPORT.md` (Mục 6) |
| `PHASE_3_PREFLIGHT_REPORT.md` | 3,180 B | Báo cáo tạm thời bị BLOCKED theo ngưỡng RAM cũ trước khi chạy chính thức | `FINAL_STRESS_TEST_REPORT.md`, `FINAL_COMPARISON_REPORT/analysis/data_validation_report.md` |
| `PHASE_3_MBF_OFFICIAL_STRESS_REPORT.md` | 5,276 B | Toàn bộ số liệu 3 stage MBF đã được hợp nhất đầy đủ vào báo cáo cuối | `FINAL_COMPARISON_REPORT/data/async_mbf_summary.csv`, `r50_mbf_comparison.csv`, `FINAL_STRESS_TEST_REPORT.md` (Mục 7.2, 8) |
| `PHASE_D_CODE_REVIEW_FIX_REPORT.md` | 9,526 B | Báo cáo sửa lỗi code review trung gian của công cụ Asyncio trước Phase 3 | `benchmark/README_ASYNC_STRESS.md` |
| `PHASE_D1_FINAL_SAFETY_FIX_REPORT.md` | 6,114 B | Báo cáo sửa lỗi safety review vòng cuối của công cụ Asyncio trước Phase 3 | `benchmark/README_ASYNC_STRESS.md` |

---

## 3. Kiểm Tra Liên Kết Cần Cập Nhật

- Qua rà soát toàn bộ `16` file `.md`, không có liên kết nội bộ nào trỏ tới `7` file thuộc nhóm `DELETE`.
- Không cần sửa liên kết nào trước khi xóa.
