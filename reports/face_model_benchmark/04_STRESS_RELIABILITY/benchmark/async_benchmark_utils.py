"""Tiện ích thuần (pure logic) cho công cụ Asyncio Stress Test Face-service.

Tách biệt phần đọc dataset, validate response, tính percentile, tổng hợp metrics,
kiểm tra safety guard và xuất CSV/JSON để có thể kiểm thử offline 100% không cần gọi API.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import statistics
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import psutil

TOOL_VERSION = "1.0.0"
VALID_MODELS = ("r50", "mbf")


@dataclass(frozen=True)
class ImageSample:
    name: str
    data: bytes
    content_type: str
    relative_path: str


@dataclass
class RequestRecord:
    request_id: int
    start_ts_iso: str
    end_ts_iso: str
    latency_ms: float
    http_status: int
    category: str
    model_returned: Optional[str]
    dim_returned: Optional[int]
    error_detail: str
    image_name: str
    active_at_start: int


@dataclass
class ResourceSample:
    timestamp_iso: str
    uvicorn_pid: Optional[int]
    uvicorn_cpu_pct: Optional[float]
    uvicorn_rss_mb: Optional[float]
    host_cpu_pct: float
    host_ram_pct: float
    host_ram_used_mb: float
    host_ram_avail_mb: float
    notes: str = ""


def load_verified_dataset(manifest_path: Path, repo_root: Path) -> List[ImageSample]:
    """Đọc dataset_manifest.csv, chỉ lấy ảnh 'verified_single_face' và kiểm tra tồn tại."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Không tìm thấy dataset manifest: {manifest_path}")

    samples: List[ImageSample] = []
    with open(manifest_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("verification_status") != "verified_single_face":
                continue
            rel = (row.get("relative_path") or "").strip()
            if not rel:
                continue
            img_path = Path(rel) if Path(rel).is_absolute() else (repo_root / rel)
            if not img_path.exists():
                raise FileNotFoundError(f"Ảnh trong manifest không tồn tại trên đĩa: {img_path}")
            ext = img_path.suffix.lower()
            ctype = "image/png" if ext == ".png" else "image/jpeg"
            samples.append(
                ImageSample(
                    name=img_path.name,
                    data=img_path.read_bytes(),
                    content_type=ctype,
                    relative_path=rel,
                )
            )

    if not samples:
        raise RuntimeError(f"Không có ảnh 'verified_single_face' hợp lệ trong {manifest_path}")
    return samples


def validate_embedding_response(
    status: int, raw_text: str, expected_model: str
) -> Tuple[str, Optional[str], Optional[int], str]:
    """Kiểm tra chặt chẽ HTTP status và payload JSON từ /v1/embeddings cho ảnh hợp lệ.

    Lưu ý: Không phân loại HTTP 422 của ảnh hợp lệ thành expected_validation;
    mọi HTTP 4xx đều được ghi nhận là 'http_4xx' (lỗi ứng dụng/request không mong đợi).
    """
    if 400 <= status < 500:
        return "http_4xx", None, None, f"HTTP {status}: {raw_text[:160]}"
    if status >= 500:
        return "http_5xx", None, None, f"HTTP {status}: {raw_text[:160]}"
    if status != 200:
        return "unexpected_response", None, None, f"Unexpected HTTP {status}"

    try:
        payload = json.loads(raw_text)
    except Exception as exc:
        return "invalid_json", None, None, f"JSON parse error: {exc}"

    if not isinstance(payload, dict):
        return "invalid_json", None, None, "JSON payload is not an object"

    model_ret = payload.get("model")
    dim_ret = payload.get("dim")
    emb = payload.get("embedding")

    if model_ret != expected_model:
        return (
            "unexpected_response",
            str(model_ret) if model_ret is not None else None,
            int(dim_ret) if isinstance(dim_ret, int) else None,
            f"Model mismatch: expected '{expected_model}', got '{model_ret}'",
        )

    if dim_ret != 512:
        return (
            "invalid_embedding",
            model_ret,
            int(dim_ret) if isinstance(dim_ret, int) else None,
            f"Invalid dim: expected 512, got {dim_ret}",
        )

    if not isinstance(emb, list) or len(emb) != 512:
        actual_len = len(emb) if isinstance(emb, list) else -1
        return (
            "invalid_embedding",
            model_ret,
            dim_ret,
            f"Invalid embedding length: {actual_len}",
        )

    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in emb):
        return (
            "invalid_embedding",
            model_ret,
            dim_ret,
            "Embedding contains NaN, Inf, or non-numeric values",
        )

    return "success", model_ret, dim_ret, ""


def percentile(sorted_vals: Sequence[float], p: float) -> Optional[float]:
    """Tính phân vị p (0..100) bằng nội suy tuyến tính chuẩn trên mảng đã sắp xếp."""
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return float(sorted_vals[0])
    idx = (n - 1) * (p / 100.0)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = idx - lo
    return float(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac)


def evaluate_safety_stop(
    host_ram_pct: float,
    consecutive_conn_errors: int,
    consecutive_failures: int,
    stop_ram_pct: float = 90.0,
    max_consecutive_conn_errors: int = 5,
    max_consecutive_failures: int = 15,
    host_ram_avail_mb: Optional[float] = None,
    min_avail_ram_mb: float = 0.0,
) -> Optional[str]:
    """Trả về lý do dừng an toàn nếu vượt ngưỡng bảo vệ, ngược lại trả None."""
    if host_ram_pct >= stop_ram_pct:
        return f"safety_stop_host_ram_ge_{stop_ram_pct:.1f}pct (actual={host_ram_pct:.2f}%)"
    if min_avail_ram_mb > 0.0 and host_ram_avail_mb is not None and host_ram_avail_mb < min_avail_ram_mb:
        return f"safety_stop_host_avail_ram_lt_{min_avail_ram_mb:.0f}mb (actual={host_ram_avail_mb:.1f}MB)"
    if consecutive_conn_errors >= max_consecutive_conn_errors:
        return f"safety_stop_consecutive_connection_errors ({consecutive_conn_errors})"
    if consecutive_failures >= max_consecutive_failures:
        return f"safety_stop_consecutive_failures ({consecutive_failures})"
    return None


def check_preflight_ram(max_start_ram_pct: float = 80.0) -> Tuple[bool, float, float]:
    """Kiểm tra RAM toàn máy trước khi chạy; trả về (đạt, ram_pct, available_gb)."""
    vm = psutil.virtual_memory()
    return vm.percent <= max_start_ram_pct, float(vm.percent), float(vm.available / (1024.0 ** 3))


def compute_summary(
    *,
    model: str,
    api_url: str,
    detector: str,
    include_192: bool,
    configured_concurrency: int,
    actual_peak_concurrency: int,
    configured_duration_s: float,
    actual_elapsed_s: float,
    timeout_s: float,
    dataset_count: int,
    records: Sequence[RequestRecord],
    resource_samples: Sequence[ResourceSample],
    stop_reason: str,
    started_at_iso: str,
    ended_at_iso: str,
) -> Dict[str, Any]:
    """Tổng hợp toàn bộ metrics request, latency, throughput, reliability và tài nguyên."""
    total = len(records)
    cat_counts = Counter(r.category for r in records)
    status_dist = Counter(str(r.http_status) for r in records)

    success_count = cat_counts.get("success", 0)
    failed_count = total - success_count
    success_rate = (success_count / total * 100.0) if total > 0 else 0.0
    error_rate = (failed_count / total * 100.0) if total > 0 else 0.0

    latencies = sorted(r.latency_ms for r in records)
    latency_stats: Dict[str, Optional[float]] = {
        "unit": "ms",
        "percentile_method": "linear_interpolation",
        "min": round(latencies[0], 3) if latencies else None,
        "max": round(latencies[-1], 3) if latencies else None,
        "average": round(statistics.mean(latencies), 3) if latencies else None,
        "p50": round(p50, 3) if (p50 := percentile(latencies, 50.0)) is not None else None,
        "p95": round(p95, 3) if (p95 := percentile(latencies, 95.0)) is not None else None,
        "p99": round(p99, 3) if (p99 := percentile(latencies, 99.0)) is not None else None,
    }

    denom_s = actual_elapsed_s if actual_elapsed_s > 0 else 0.0
    throughput = {
        "total_rps": round(total / denom_s, 4) if denom_s > 0 else 0.0,
        "successful_rps": round(success_count / denom_s, 4) if denom_s > 0 else 0.0,
        "completed_requests": total,
        "elapsed_seconds": round(actual_elapsed_s, 3),
    }

    reliability = {
        "timeout_count": cat_counts.get("timeout", 0),
        "connection_error_count": cat_counts.get("connection_error", 0),
        "http_4xx_count": cat_counts.get("http_4xx", 0),
        "http_5xx_count": cat_counts.get("http_5xx", 0),
        "invalid_json_count": cat_counts.get("invalid_json", 0),
        "invalid_embedding_count": cat_counts.get("invalid_embedding", 0),
        "unexpected_response_count": cat_counts.get("unexpected_response", 0),
        "cancelled_count": cat_counts.get("cancelled", 0),
    }

    uv_cpus = [s.uvicorn_cpu_pct for s in resource_samples if s.uvicorn_cpu_pct is not None]
    uv_rss = [s.uvicorn_rss_mb for s in resource_samples if s.uvicorn_rss_mb is not None]
    h_cpus = [s.host_cpu_pct for s in resource_samples]
    h_rams = [s.host_ram_pct for s in resource_samples]
    h_avails = [s.host_ram_avail_mb for s in resource_samples]

    resources_summary = {
        "samples_count": len(resource_samples),
        "uvicorn_pid": resource_samples[0].uvicorn_pid if resource_samples else None,
        "uvicorn_cpu_pct": {
            "avg": round(statistics.mean(uv_cpus), 2) if uv_cpus else None,
            "max": round(max(uv_cpus), 2) if uv_cpus else None,
        },
        "uvicorn_rss_mb": {
            "avg": round(statistics.mean(uv_rss), 2) if uv_rss else None,
            "max": round(max(uv_rss), 2) if uv_rss else None,
        },
        "host_cpu_pct": {
            "avg": round(statistics.mean(h_cpus), 2) if h_cpus else None,
            "max": round(max(h_cpus), 2) if h_cpus else None,
        },
        "host_ram_pct": {
            "avg": round(statistics.mean(h_rams), 2) if h_rams else None,
            "max": round(max(h_rams), 2) if h_rams else None,
        },
        "host_ram_avail_mb_min": round(min(h_avails), 2) if h_avails else None,
    }

    return {
        "tool": "concurrent_api_stress.py",
        "tool_version": TOOL_VERSION,
        "started_at": started_at_iso,
        "ended_at": ended_at_iso,
        "model": model,
        "api_url": api_url,
        "detector": detector,
        "include_192": include_192,
        "configured_concurrency": configured_concurrency,
        "actual_peak_concurrency": actual_peak_concurrency,
        "configured_duration_seconds": configured_duration_s,
        "timeout_seconds": timeout_s,
        "dataset_count": dataset_count,
        "requests": {
            "total": total,
            "successful": success_count,
            "failed": failed_count,
            "success_rate_pct": round(success_rate, 3),
            "error_rate_pct": round(error_rate, 3),
        },
        "http_status_distribution": dict(sorted(status_dist.items())),
        "latency": latency_stats,
        "throughput": throughput,
        "reliability": reliability,
        "resources": resources_summary,
        "stop_reason": stop_reason,
    }


def write_requests_csv(path: Path, records: Sequence[RequestRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "request_id",
            "start_ts_iso",
            "end_ts_iso",
            "latency_ms",
            "http_status",
            "category",
            "model_returned",
            "dim_returned",
            "error_detail",
            "image_name",
            "active_at_start",
        ])
        for r in records:
            w.writerow([
                r.request_id,
                r.start_ts_iso,
                r.end_ts_iso,
                f"{r.latency_ms:.3f}",
                r.http_status,
                r.category,
                r.model_returned or "",
                r.dim_returned if r.dim_returned is not None else "",
                r.error_detail,
                r.image_name,
                r.active_at_start,
            ])


def write_resources_csv(path: Path, samples: Sequence[ResourceSample]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "timestamp_iso",
            "uvicorn_pid",
            "uvicorn_cpu_pct",
            "uvicorn_rss_mb",
            "host_cpu_pct",
            "host_ram_pct",
            "host_ram_used_mb",
            "host_ram_avail_mb",
            "notes",
        ])
        for s in samples:
            w.writerow([
                s.timestamp_iso,
                s.uvicorn_pid if s.uvicorn_pid is not None else "",
                f"{s.uvicorn_cpu_pct:.2f}" if s.uvicorn_cpu_pct is not None else "",
                f"{s.uvicorn_rss_mb:.2f}" if s.uvicorn_rss_mb is not None else "",
                f"{s.host_cpu_pct:.2f}",
                f"{s.host_ram_pct:.2f}",
                f"{s.host_ram_used_mb:.2f}",
                f"{s.host_ram_avail_mb:.2f}",
                s.notes,
            ])


def validate_uvicorn_process_tree(pid: Optional[int]) -> Tuple[psutil.Process, List[psutil.Process], str, List[int]]:
    """Xác minh PID Uvicorn tồn tại, đang chạy, đúng danh tính và thu thập process tree không trùng lặp.

    Trả về: (root_proc, unique_tree_procs, topology_str, monitored_pids).
    """
    if pid is None or pid <= 0:
        raise ValueError("Bắt buộc truyền --uvicorn-pid hợp lệ (> 0) cho benchmark chính thức.")
    if not psutil.pid_exists(pid):
        raise ValueError(f"PID Uvicorn {pid} không tồn tại.")

    try:
        root = psutil.Process(pid)
        if not root.is_running() or root.status() == psutil.STATUS_ZOMBIE:
            raise ValueError(f"PID {pid} không ở trạng thái hoạt động.")
        name = (root.name() or "").lower()
        cmdline = " ".join(root.cmdline() or []).lower()
    except psutil.Error as exc:
        raise ValueError(f"Không thể truy cập thông tin PID {pid}: {exc}") from exc

    if "locust" in cmdline or "concurrent_api_stress" in cmdline:
        raise ValueError(f"PID {pid} là tiến trình benchmark ({cmdline}), không phải Face-service Uvicorn.")
    if "python" not in name or ("uvicorn" not in cmdline and "app.main" not in cmdline):
        raise ValueError(
            f"PID {pid} (name={name}, cmdline='{cmdline[:120]}') không khớp tiến trình Face-service Uvicorn."
        )

    seen_pids = {root.pid}
    tree_procs: List[psutil.Process] = [root]
    try:
        for ch in root.children(recursive=True):
            if ch.pid not in seen_pids and ch.is_running():
                seen_pids.add(ch.pid)
                tree_procs.append(ch)
    except psutil.Error:
        pass

    topology = "single_process" if len(tree_procs) == 1 else f"process_tree_sum_distinct_{len(tree_procs)}_pids"
    return root, tree_procs, topology, [p.pid for p in tree_procs]


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="milliseconds")
