# BÁO CÁO KIỂM TRA CHẤT LƯỢNG DỮ LIỆU (DATA VALIDATION REPORT)

**Phạm vi:** Đối chiếu toàn bộ dữ liệu gốc Locust Pilot (Phase 2) và Asyncio Stress Test (Phase 3 R50 + Phase 3 MBF) trước khi tổng hợp vào `FINAL_COMPARISON_REPORT/`.

---

## 1. Phương Pháp Kiểm Tra

- Đọc trực tiếp từng file `summary.json`, `requests.csv`, `resources.csv`, `execution.log` trong `results/async/` và đối chiếu với `one_shot_manifest.json` + `mbf_manifest.json`.
- Tính lại độc lập từ `requests.csv`:
  - `total_requests = len(requests.csv)`
  - `successful = count(category == "success")`
  - `failed = total - successful`
  - `error_rate_pct = failed / total * 100`
  - `total_rps = total / elapsed_seconds`
  - `P50 / P95 / P99` bằng nội suy tuyến tính (`linear_interpolation`) khớp với `async_benchmark_utils.percentile()`.
- Đọc trực tiếp `pilot_r50_stats.csv`, `pilot_mbf_stats.csv`, `resources_r50.csv`, `resources_mbf.csv` cho Locust Pilot Phase 2.

---

## 2. Kết Quả Đối Chiếu Asyncio Stress Test

| Run Directory | Model | Concurrency | Status | Stop Reason | `requests.csv` rows | `resources.csv` rows | `execution.log` lines | Sai lệch với `summary.json` |
|---|---|---:|---|---|---:|---:|---:|---|
| `r50_c1_20261211_135326` | `r50` | `1` | `COMPLETED` | `completed_duration` | `373` | `90` | `3` | Không (`0` sai lệch) |
| `r50_c2_20261211_135630` | `r50` | `2` | `COMPLETED` | `completed_duration` | `770` | `150` | `3` | Không (`0` sai lệch) |
| `r50_c5_20261211_140134` | `r50` | `5` | `COMPLETED` | `completed_duration` | `652` | `150` | `3` | Không (`0` sai lệch) |
| `r50_c8_20261211_140640` | `r50` | `8` | `INTERRUPTED_SAFETY_STOP` | `safety_stop_consecutive_connection_errors (5)` | *Không có thư mục trên đĩa* | *Không có thư mục trên đĩa* | *Không có* | Dữ liệu tổng hợp lấy từ `one_shot_manifest.json` |
| `mbf_c1_20261211_141107` | `mbf` | `1` | `COMPLETED` | `completed_duration` | `469` | `90` | `3` | Không (`0` sai lệch) |
| `mbf_c2_20261211_141411` | `mbf` | `2` | `COMPLETED` | `completed_duration` | `679` | `149` | `3` | Không (`0` sai lệch) |
| `mbf_c5_20261211_141915` | `mbf` | `5` | `COMPLETED` | `completed_duration` | `765` | `150` | `3` | Không (`0` sai lệch) |

---

## 3. Dữ Liệu Thiếu & Bất Thường Đã Ghi Nhận

1. **Thư mục `r50_c8_20261211_140640` không còn trên đĩa:**
   - Trong `one_shot_manifest.json`, lượt `r50 c=8` bị ngắt lúc `160.391s` do `safety_stop_consecutive_connection_errors (5)` và `post_health=0` (`360` thành công, `15` lỗi `http_status=0`, `4.0%` error rate). Thư mục con `r50_c8_20261211_140640` hiện không tồn tại trong `results/async/`, nên `summary` của lượt này chỉ có trong `one_shot_manifest.json` (không thể đối chiếu từng dòng `requests.csv`).
   - Do đó, `r50 c=8` được phân loại rõ là `INTERRUPTED_SAFETY_STOP` và **không đưa vào nhóm kết quả hoàn thành hoặc so sánh đối xứng với MBF**.
2. **Các mức chưa chạy (`SKIPPED` / `NOT_RUN`):**
   - `r50 c=10`: `SKIPPED` do safety stop toàn cục kích hoạt sau `r50 c=8` (`health_check_failed_after_r50_c8`).
   - `mbf c=8` và `mbf c=10`: `NOT_RUN_OUT_OF_SCOPE` (Phase 3 MBF chỉ chạy 3 mức `1`, `2`, `5` tương ứng với 3 mức hoàn thành của R50).
3. **Lưu ý về `mbf_c2_20261211_141411`:** `resources.csv` có `149` mẫu thay vì `150` mẫu (chênh 1 chu kỳ `2.0s` do thời điểm dừng vòng lặp monitor), không ảnh hưởng đến tính hợp lệ của số liệu.
4. **Khác biệt giữa Locust Pilot và Asyncio Stress Test:**
   - Locust Pilot chạy với `wait_time = 1.0–2.0s`, `2` virtual users, `180s` (lưu ý: `RPS ~ 1.32–1.36` thấp hơn Asyncio `c=2` vì có thời gian nghỉ giữa các request). Không gộp chung dữ liệu Locust và Asyncio.

---

## 4. Kết Luận Kiểm Tra Chất Lượng

- Toàn bộ `6` lượt chạy hoàn thành (`r50` ở `c=1, 2, 5` và `mbf` ở `c=1, 2, 5`) đều khớp **100%** giữa `requests.csv`, `resources.csv`, `summary.json`, và manifest.
- Tất cả biểu đồ và bảng so sánh đối xứng trong `FINAL_COMPARISON_REPORT/` chỉ sử dụng dữ liệu thực tế đã xác minh, không nội suy và không gộp lượt bị gián đoạn vào lượt hoàn thành.
