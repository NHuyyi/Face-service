# PHASE 0 – BÁO CÁO AUDIT READ-ONLY CHO STRESS TEST & RELIABILITY BENCHMARK
## Project: Face-service – Project_HKDN

**Ngày audit:** 2026-12-11  
**Chế độ thực hiện:** READ-ONLY SOURCE AUDIT *(Không sửa source, cấu hình, model, `.env`, không cài package, không chạy benchmark/service/E2E).*  
**Workspace:** `F:\Project_HKDN\Project_HKDN\Face-service`

---

## 1. Executive Summary

`Face-service` là dịch vụ Python/FastAPI chạy trên Uvicorn, sử dụng ONNX Runtime (`CPUExecutionProvider`) cho phát hiện khuôn mặt (`RetinaFace` mặc định / `SCRFD`) và trích xuất face embedding 512D với **hai model độc lập**: **ArcFace R50 (`w600k_r50.onnx`)** và **ArcFace MBF (`w600k_mbf.onnx`)**, cùng model phụ **MobileFaceNet (`mobile_face_net.tflite`, 192D)**.

**Kết luận tổng thể:** **PASS (Sẵn sàng về mặt kiến trúc & API để bước sang Phase 1 – Locust Setup, nhưng cần cài đặt `locust` + `psutil` vào môi trường test và chốt chế độ chạy server 1 worker trước khi chạy Pilot Test).**

- API `POST /v1/embeddings` hỗ trợ chọn độc lập `model=r50` (hoặc bỏ trống) và `model=mbf`, trả về tường minh trường `model` trong JSON response để Locust xác nhận.
- Cả 5 file model đều có mặt trong `models/` và khớp SHA-256.
- Service hiện **chưa** cài `locust` và `psutil` trong `.venv` (theo `requirements.txt` chỉ có `pytest` và `httpx`).

---

## 2. Git Baseline

*(Trạng thái: **VERIFIED**)*

- **Branch hiện tại:** `main...origin/main`
- **HEAD commit:** `36ea9c43744295078abb6ac050d7a87b01503f74`
- **Commit gần nhất:** `36ea9c4 Merge pull request #21 from NHuyyi/feature/threshold-calibration`
- **`git status --short --branch`:** `## main...origin/main` (working tree sạch, không có file modified/untracked trước khi tạo báo cáo này)
- **`git diff --stat`:** trống
- **`git diff --cached --stat`:** trống

---

## 3. Workspace Structure

*(Trạng thái: **VERIFIED**)*

| Thành phần | Đường dẫn thực tế | Vai trò |
|---|---|---|
| **FastAPI Application / Entry point** | `app/main.py` (`app = create_app()`) | Định tuyến HTTP, auth `X-API-Key`, xử lý multipart upload |
| **Cấu hình môi trường** | `app/config.py` (`Settings`), `.env` (`NOT FOUND` – không tồn tại ở root) | Đọc biến môi trường qua `os.environ.get` |
| **Core Engine** | `app/engine/engine.py` (`FaceEngine`), `align.py`, `image.py` | EXIF + xoay 4 hướng, detector, 5-landmark alignment, điều phối recognizer |
| **Recognizers** | `app/engine/arcface.py` (R50), `app/engine/mbf.py` (MBF), `app/engine/mobilefacenet.py` (192D) | Inference ONNX Runtime / TFLite và chuẩn hóa L2 |
| **FaceStore & Matching** | `app/db.py` (`FaceStore`), `app/matching.py`, `app/schemas.py` | SQLite đa model (`r50`\|`mbf`), cosine similarity, Pydantic schemas |
| **Dependencies** | `requirements.txt` *(không có `pyproject.toml`)* | `fastapi>=0.110`, `uvicorn[standard]>=0.29`, `onnxruntime>=1.17`, `python-multipart>=0.0.9` |
| **Container** | `Dockerfile`, `docker-compose.yml` | Build Python 3.11-slim, mount `./models` (`:ro`) và `./data` |
| **Models** | `models/` | Chứa đủ 5 file model ONNX & TFLite |
| **Dữ liệu ảnh mẫu hiện có** | `dataset/` (`82` files), `datasets/` (`3,226` `.jpg` WIDER FACE) | Có sẵn ảnh chân dung đơn (`dataset/Person1/...`) để lọc bộ ảnh test |
| **Reports / Artifacts** | `reports/`, `artifacts/` | Lưu báo cáo benchmark và tài liệu bàn giao |

---

## 4. API Audit

*(Trạng thái: **VERIFIED** từ `app/main.py`, `app/schemas.py`, `app/config.py`)*

### 4.1. Health Endpoint
- **`GET /health`** (`app/main.py:208-211`): Không yêu cầu `X-API-Key`. Trả về HTTP `200`:
  `{"status": "ok", "dim": 512, "detector": cfg.detector_backend, "threshold": cfg.match_threshold, "stored_vectors": store.count()}`.

### 4.2. Embedding Endpoint (`POST /v1/embeddings`)
- **Method & Path:** `POST /v1/embeddings` (`app/main.py:213-233`)
- **Request Content-Type:** `multipart/form-data`
- **Multipart field name:** `file` (`UploadFile = File(...)`)
- **Query parameters:**
  - `model`: `Optional[str] = None` (`"r50"` hoặc `"mbf"`).
    - **Không truyền `model`:** `run_extract` (`app/main.py:185`) đặt `model_key = (model or "r50").strip().lower()` → **mặc định gọi R50 (`ArcFaceRecognizer`)**.
    - **`model=r50`:** gọi `ArcFaceRecognizer` (`w600k_r50.onnx`).
    - **`model=mbf`:** gọi `MbfRecognizer` (`w600k_mbf.onnx`) thông qua `FaceEngine._init_recognizer("mbf")` (`app/engine/engine.py:96-120`).
    - **Giá trị khác:** trả **HTTP 422**.
  - `detector`: `Optional[str] = None` (`retinaface` mặc định hoặc `scrfd`).
  - `include_192`: `bool = True` (trả thêm `dim_192` + `embedding_192` nếu `mobile_face_net.tflite` tồn tại; nên truyền `include_192=false` khi benchmark riêng 512D để tránh tốn thêm chi phí TFLite 192D!).
- **Authentication (`check_key`, `app/main.py:158-161`):**
  - Header: `X-API-Key`.
  - Nếu `API_KEY` trong env khác rỗng và header sai/thiếu → **HTTP 401** (`"API key không hợp lệ"`).
  - Nếu `API_KEY` rỗng (mặc định khi chạy local không set env) → không bắt buộc; riêng `docker-compose.yml:12` đặt `API_KEY: "my-secret-key-2026"`.
- **Response Schema (`EmbeddingResponse`, `app/schemas.py:17-25`):**
  - `dim` (`int`), `embedding` (`List[float]`), `face` (`FaceInfo`), `dim_192` (`Optional[int]`), `embedding_192` (`Optional[List[float]]`), `detector` (`Optional[str]`), `model` (`Optional[str]` — trả `"r50"` hoặc `"mbf"`).
- **HTTP Status Codes & Error Handling (`app/main.py:172-205, 343-346`):**
  - `200`: Thành công (đúng 1 khuôn mặt hợp lệ).
  - `400`: File rỗng (`"File ảnh rỗng"`) hoặc ảnh hỏng không decode được (`decode_image` ném `ValueError`).
  - `401`: Sai/thiếu `X-API-Key`.
  - `413`: Dung lượng vượt `MAX_UPLOAD_MB` (mặc định `10` MB).
  - `422`: Không có mặt (`NoFaceError`), `>= 2` mặt (`MultipleFacesError`), lỗi 5 landmarks (`AlignmentError`), hoặc `model` không hợp lệ.
  - `500`: Ngoại lệ không mong đợi (`unhandled` handler).

---

## 5. Model & Runtime Audit

*(Trạng thái: **VERIFIED** từ `models/`, `app/engine/`, `app/config.py`)*

### 5.1. Danh sách Model Files & SHA-256 Thực tế

| File trong `models/` | Kích thước (bytes) | SHA-256 | Vai trò |
|---|---:|---|---|
| `w600k_r50.onnx` | `174,383,860` | `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc693685f06ae04` | Recognizer **R50 512D** (mặc định) |
| `w600k_mbf.onnx` | `13,616,099` | `9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f` | Recognizer **MBF 512D** |
| `retinaface.onnx` | `109,106,939` | `ed011b65dcc7e3f10f307c3d013bf2d0260ded5007314a96fb20339322463544` | Detector mặc định |
| `det_10g.onnx` | `16,923,827` | `5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91` | Detector SCRFD-10G |
| `mobile_face_net.tflite` | `5,243,108` | `b67366e085ec9f6c2afb05c10397a46edeb823367abaec77f64f5ce946ac2847` | MobileFaceNet 192D |

### 5.2. Tensor I/O, Runtime, Caching & Preprocessing
- **ONNX Runtime (`1.31.1` trong `.venv`):** Dùng `ORT_PROVIDERS` mặc định `"CPUExecutionProvider"` (`app/config.py:24`). Không cấu hình GPU trong Docker (`python:3.11-slim`, `onnxruntime>=1.17`).
- **Cách load & Cache trong bộ nhớ (`app/main.py:148`, `app/engine/engine.py:55-78`):**
  - `FaceEngine(cfg)` được khởi tạo **1 lần duy nhất** khi FastAPI `lifespan` startup và gắn vào `app.state.engine`.
  - Trong `FaceEngine.__init__`: nạp sẵn `RetinaFace` (detector mặc định), `ArcFaceRecognizer` (`"r50"`), `MbfRecognizer` (`"mbf"` nếu file tồn tại), và `MobileFaceNetRecognizer` (nếu file tồn tại) vào `self._recognizers` / `self._detectors`.
  - Các request tái sử dụng chung `ort.InferenceSession` đã cache, **không** tải lại model mỗi request.
- **Tensor & Preprocessing (`app/engine/arcface.py`, `app/engine/mbf.py`):**
  - R50 & MBF đều nhận ảnh aligned `112×112` BGR (qua `align_face` 5 landmarks `ARCFACE_TEMPLATE`), `cv2.dnn.blobFromImage(..., 1.0/127.5, (112, 112), (127.5, 127.5, 127.5), swapRB=True)` → NCHW `(1, 3, 112, 112)` `float32` RGB → ONNX `sess.run` → output `(1, 512)` → `l2_normalize` → `(512,)` `float32`.
  - MBF kiểm tra thêm input shape, output dim và `np.isfinite()` (`app/engine/mbf.py:37-71`).

---

## 6. Server Configuration Audit

*(Trạng thái: **VERIFIED** từ `Dockerfile`, `docker-compose.yml`, `.vscode/launch.json`, `README.md`)*

| Cấu hình | Giá trị tìm thấy trong source/config | Trạng thái | Tác động tới Stress / Reliability Benchmark |
|---|---|---|---|
| **Entry command (Docker)** | `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1` (`Dockerfile:11`) | **VERIFIED** | 1 worker → toàn bộ model load 1 lần vào RAM, không tranh chấp giữa các worker |
| **Host & Port mặc định** | `0.0.0.0:8000` (`Dockerfile:11`, `.vscode/launch.json:9`) | **VERIFIED** | Rõ ràng; hiện chưa có tiến trình lắng nghe trên port `8000` |
| **Concurrency / Async vs Sync** | Endpoint `embeddings` là `async def`, nhưng gọi `run_extract(...)` (ONNX CPU sync) trực tiếp trên event loop (`app/main.py:214, 223`) | **VERIFIED** | **Quan trọng:** CPU inference sync trong `async def` sẽ block event loop của Uvicorn trong lúc 1 request chạy ONNX → throughput đồng thời trên 1 worker bị tuần tự hóa |
| **ONNX Runtime Intra/Inter Threads** | Không cấu hình `SessionOptions` (`intra_op_num_threads` / `inter_op_num_threads`) trong `arcface.py` hay `mbf.py` | **NOT FOUND** | ONNX Runtime tự dùng mặc định theo số core CPU (máy hiện tại có `12` logical cores, `~7.19 GB` RAM) |
| **Timeout / Keep-alive Uvicorn** | Không cấu hình `--timeout-keep-alive` hay `--limit-concurrency` | **NOT FOUND** | Dùng mặc định của Uvicorn (`0.54.0` trong `.venv`) |
| **Docker Networking** | `ports: "8000:8000"`, `container_name: face-recognition-service`, `restart: always` (`docker-compose.yml:4-7`) | **VERIFIED** | Sẵn sàng test qua `localhost:8000` nếu chạy Docker |
| **Logging** | `log = logging.getLogger("face-service")` (`app/main.py:26`), chưa cấu hình file log/format riêng | **PARTIALLY VERIFIED** | Ghi log chuẩn qua Uvicorn stdout/stderr |
| **Threshold cấu hình** | `MATCH_THRESHOLD=0.40`, `MBF_MATCH_THRESHOLD=0.40` (`app/config.py:32-34`) | **VERIFIED** | Khớp thỏa thuận `0.40`; lưu ý `/v1/embeddings` chỉ trả vector, không thực hiện matching |

---

## 7. Benchmark Readiness (Đánh giá 10 câu hỏi Locust)

| # | Tiêu chí | Trạng thái | Ghi chú chi tiết |
|---|---|---|---|
| 1 | Gửi multipart request đến API? | **VERIFIED** | `POST /v1/embeddings` nhận `files={"file": (...)}` |
| 2 | Chỉ định R50 / MBF độc lập? | **VERIFIED** | `?model=r50` (hoặc bỏ trống) và `?model=mbf` |
| 3 | Xác nhận response trả đúng model? | **VERIFIED** | Response JSON có `"model": "r50"` hoặc `"mbf"`, `"dim": 512` |
| 4 | Có endpoint health check? | **VERIFIED** | `GET /health` trả HTTP 200 |
| 5 | Có API authentication? | **VERIFIED** | Header `X-API-Key` khi `API_KEY` được bật (`docker-compose.yml` có key mặc định) |
| 6 | Có bộ ảnh hợp lệ chạy thử? | **VERIFIED** | `dataset/` có `82` ảnh chân dung; cần lọc trước ảnh 1 mặt hợp lệ (chỉ ~10–20 ảnh đại diện hoặc toàn bộ ảnh pass 1 mặt) |
| 7 | Có dữ liệu ảnh cho trường hợp lỗi? | **PARTIALLY VERIFIED** | Có ảnh nhiều mặt trong `datasets/wider_face/` (`3,226` ảnh); ảnh 0 mặt/ảnh hỏng có thể tạo mẫu cố định khi chạy Locust |
| 8 | Có thể theo dõi CPU/RAM? | **PARTIALLY VERIFIED** | Có `docker` (`29.7.2`) dùng `docker stats`, nhưng `psutil` **chưa cài** trong `.venv` |
| 9 | Chạy R50 và MBF riêng biệt cùng môi trường? | **VERIFIED** | Cả hai session nằm sẵn trong `FaceEngine`, nhưng nên benchmark **tuần tự từng model** (không trộn) và truyền `include_192=false` nếu chỉ đo 512D |
| 10 | Nguy cơ nhiễu do nhiều worker / tiến trình? | **VERIFIED** | `Dockerfile` chạy `--workers 1`; nếu chạy nhiều worker, mỗi worker sẽ nhân bản toàn bộ RAM model + tranh chấp thread CPU |

---

## 8. Potential Risks & Limitations

1. **Block Event Loop trên `async def embeddings` (`app/main.py:214`):** Do gọi inference đồng bộ trong coroutine `async def`, một worker Uvicorn xử lý tuần tự các request AI; khi tăng tải đồng thời (Stress/Spike), latency sẽ xếp hàng tuyến tính và có nguy cơ timeout.
2. **Chưa cài `locust` và `psutil` trong `.venv`:** Không thể chạy Locust hoặc đo CPU/RAM Python nếu chưa cài vào môi trường kiểm thử riêng (hoặc ngoài `.venv` của service).
3. **`include_192=True` mặc định ở `POST /v1/embeddings` (`app/main.py:217`):** Nếu Locust không truyền `include_192=false`, mỗi request sẽ chạy thêm `MobileFaceNet` TFLite (`192D`), làm sai lệch đo hiệu năng thuần 512D giữa R50 và MBF (trừ khi cố ý benchmark luồng mặc định của Backend).
4. **Giới hạn phần cứng máy hiện tại (`12` logical cores, `~7.19 GB` RAM):** Đủ chạy 1 worker `Face-service` + Locust, nhưng không nên chạy quá nhiều workers song song vì `retinaface` + `r50` + `mbf` sẽ nhân bản bộ nhớ.
5. **Không đo accuracy:** Threshold `0.40` là cấu hình đã thống nhất cho kịch bản match/compare nếu có, không dùng để đánh giá `/v1/embeddings`.

---

## 9. Prerequisites for Phase 1 (Điều kiện cần trước Pilot Test)

1. Chuẩn bị môi trường chạy Locust (`locust` + `psutil` — nên dùng virtualenv riêng cho benchmark hoặc được người dùng cho phép cài).
2. Chốt **1 chế độ chạy server cố định** (khuyến nghị Docker `--workers 1` hoặc Uvicorn local `--workers 1`, không bật `--reload`) và chốt `include_192=false` hay `true` tùy kịch bản giống Backend.
3. Chuẩn bị tập ảnh test cố định (valid 1-face images từ `dataset/`, multi-face từ `datasets/wider_face/`, no-face / corrupt payload cho error cases).
4. Xác định rõ có bật `API_KEY` hay không (nếu dùng `docker-compose.yml` thì truyền `X-API-Key: my-secret-key-2026`).

---

## 10. Final Verdict

**Phase 0: PASS** — Hệ thống `Face-service` trên nhánh `main` (`36ea9c4`) đã sẵn sàng đầy đủ về API contract (`model=r50|mbf`), model artifacts và runtime cho việc thiết kế Locust benchmark ở **Phase 1**. Đã dừng tại Phase 0 theo đúng quy định, không chỉnh sửa mã nguồn hay khởi chạy benchmark.
