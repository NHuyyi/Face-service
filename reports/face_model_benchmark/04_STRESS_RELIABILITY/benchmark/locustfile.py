"""Locust load/stress/spike/soak script cho Face-service (R50 vs MBF 512D).

Chế độ sử dụng (Phase 2 trở đi):
  Set biến môi trường hoặc dùng file JSON cấu hình ngoài:
    FACE_SERVICE_URL=http://localhost:8000
    FACE_SERVICE_API_KEY=... (tùy chọn, không hardcode trong code)
    MODEL=r50  (hoặc mbf)
    DETECTOR=retinaface
    INCLUDE_192=false
    REQUEST_TIMEOUT=30
"""
from __future__ import annotations

import csv
import json
import math
import os
import random
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

from locust import HttpUser, between, events, task

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[3]  # F:\Project_HKDN\Project_HKDN\Face-service


def _load_external_config() -> Dict[str, Any]:
    cfg_path = os.environ.get("BENCHMARK_CONFIG_JSON", "").strip()
    if cfg_path and Path(cfg_path).exists():
        with open(cfg_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


_EXT_CFG = _load_external_config()
_DEFAULTS = _EXT_CFG.get("defaults", {})

MODEL = os.environ.get("MODEL", str(_DEFAULTS.get("model", "r50"))).strip().lower()
DETECTOR = os.environ.get("DETECTOR", str(_DEFAULTS.get("detector", "retinaface"))).strip().lower()
INCLUDE_192 = os.environ.get("INCLUDE_192", str(_DEFAULTS.get("include_192", "false"))).strip().lower()
REQUEST_TIMEOUT = float(os.environ.get("REQUEST_TIMEOUT", str(_DEFAULTS.get("request_timeout", 30.0))))
WAIT_TIME_MIN = float(os.environ.get("WAIT_TIME_MIN", str(_DEFAULTS.get("wait_time_min", 0.5))))
WAIT_TIME_MAX = float(os.environ.get("WAIT_TIME_MAX", str(_DEFAULTS.get("wait_time_max", 1.5))))
FACE_SERVICE_API_KEY = os.environ.get("FACE_SERVICE_API_KEY", "").strip()
DATASET_MANIFEST = Path(
    os.environ.get("DATASET_MANIFEST", str(BASE_DIR / "dataset_manifest.csv"))
)

if MODEL not in ("r50", "mbf"):
    raise ValueError(f"MODEL không hợp lệ: '{MODEL}'. Chỉ hỗ trợ 'r50' hoặc 'mbf'.")
if INCLUDE_192 not in ("true", "false"):
    raise ValueError(f"INCLUDE_192 không hợp lệ: '{INCLUDE_192}'. Chỉ hỗ trợ 'true' hoặc 'false'.")


def load_verified_images(manifest_path: Path) -> List[Tuple[str, bytes, str]]:
    """Nạp sẵn ảnh hợp lệ (verified_single_face) vào RAM để tránh I/O đĩa làm nhiễu latency."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Không tìm thấy dataset_manifest.csv tại: {manifest_path}")

    samples: List[Tuple[str, bytes, str]] = []
    with open(manifest_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("verification_status") != "verified_single_face":
                continue
            rel = row["relative_path"]
            img_path = Path(rel) if Path(rel).is_absolute() else (REPO_ROOT / rel)
            if not img_path.exists():
                continue
            ext = img_path.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/jpeg"
            samples.append((img_path.name, img_path.read_bytes(), mime))

    if not samples:
        raise RuntimeError(
            f"Không có ảnh 'verified_single_face' nào khả dụng trong {manifest_path}."
        )
    return samples


_IMAGES: List[Tuple[str, bytes, str]] = []
_CATEGORY_COUNTS: Counter[str] = Counter()


@events.test_start.add_listener
def _on_test_start(environment, **kwargs):
    global _IMAGES
    _IMAGES = load_verified_images(DATASET_MANIFEST)
    _CATEGORY_COUNTS.clear()
    print(
        f"[Benchmark Start] model={MODEL}, detector={DETECTOR}, "
        f"include_192={INCLUDE_192}, timeout={REQUEST_TIMEOUT}s, images={len(_IMAGES)}"
    )


@events.test_stop.add_listener
def _on_test_stop(environment, **kwargs):
    print(f"[Benchmark Stop] Response category breakdown ({MODEL}): {dict(_CATEGORY_COUNTS)}")


def classify_response(resp, expect_valid: bool = True) -> str:
    """Phân loại response HTTP tách biệt theo kỳ vọng của test case.

    - Với ảnh hợp lệ (`verified_single_face`, expect_valid=True): HTTP 422 bị ghi nhận là
      `unexpected_application_response` và đánh dấu failure để không làm sai lệch error rate.
    - Chỉ ghi nhận `expected_validation` khi test case chủ động gửi dữ liệu không hợp lệ
      (`expect_valid=False`).
    """
    status = resp.status_code

    if status == 0:
        _CATEGORY_COUNTS["timeout_network_error"] += 1
        resp.failure("Timeout hoặc lỗi kết nối mạng")
        return "timeout_network_error"

    if status in (401, 403):
        _CATEGORY_COUNTS["auth_error"] += 1
        resp.failure(f"Authentication error HTTP {status}")
        return "auth_error"

    if status == 422:
        if not expect_valid:
            _CATEGORY_COUNTS["expected_validation"] += 1
            resp.success()
            return "expected_validation"
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure(f"Unexpected HTTP 422 on verified_single_face: {resp.text[:120]}")
        return "unexpected_application_response"

    if status >= 500:
        _CATEGORY_COUNTS["server_error"] += 1
        resp.failure(f"Server error HTTP {status}")
        return "server_error"

    if status != 200:
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure(f"Unexpected HTTP {status}")
        return "unexpected_application_response"

    if not expect_valid:
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure("Expected HTTP 422 for invalid input, but got HTTP 200")
        return "unexpected_application_response"

    try:
        payload = resp.json()
    except Exception as exc:
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure(f"Invalid JSON: {exc}")
        return "unexpected_application_response"

    if payload.get("model") != MODEL:
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure(f"Model mismatch: expected {MODEL}, got {payload.get('model')}")
        return "unexpected_application_response"

    if payload.get("dim") != 512:
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure(f"Invalid dim: expected 512, got {payload.get('dim')}")
        return "unexpected_application_response"

    emb = payload.get("embedding")
    if not isinstance(emb, list) or len(emb) != 512:
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure(f"Invalid embedding length: {len(emb) if isinstance(emb, list) else type(emb)}")
        return "unexpected_application_response"

    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in emb):
        _CATEGORY_COUNTS["unexpected_application_response"] += 1
        resp.failure("Embedding contains NaN/Inf or non-numeric values")
        return "unexpected_application_response"

    _CATEGORY_COUNTS["success"] += 1
    resp.success()
    return "success"


class FaceEmbeddingUser(HttpUser):
    wait_time = between(WAIT_TIME_MIN, WAIT_TIME_MAX)

    def _headers(self) -> Dict[str, str]:
        if FACE_SERVICE_API_KEY:
            return {"X-API-Key": FACE_SERVICE_API_KEY}
        return {}

    @task
    def extract_embedding(self):
        if not _IMAGES:
            # Fallback an toàn nếu gọi trực tiếp ngoài lifecycle chuẩn
            _IMAGES.extend(load_verified_images(DATASET_MANIFEST))

        filename, img_bytes, mime = random.choice(_IMAGES)
        endpoint = f"/v1/embeddings?model={MODEL}&detector={DETECTOR}&include_192={INCLUDE_192}"
        files = {"file": (filename, img_bytes, mime)}

        with self.client.post(
            endpoint,
            files=files,
            headers=self._headers(),
            timeout=REQUEST_TIMEOUT,
            name=f"POST /v1/embeddings?model={MODEL}",
            catch_response=True,
        ) as resp:
            classify_response(resp, expect_valid=True)
