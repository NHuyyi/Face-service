"""Công cụ Asyncio + aiohttp Stress Test độc lập cho Face-service (R50 vs MBF).

Không sử dụng Locust. Không thay đổi logic Face-service.
Thiết kế an toàn cho máy 8 GB RAM với giới hạn concurrency rõ ràng, kiểm soát
connection pool, giám sát tài nguyên theo PID Uvicorn và cơ chế safety stop.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiohttp
import psutil

from async_benchmark_utils import (
    TOOL_VERSION,
    VALID_MODELS,
    ImageSample,
    RequestRecord,
    ResourceSample,
    check_preflight_ram,
    compute_summary,
    evaluate_safety_stop,
    load_verified_dataset,
    now_iso,
    validate_embedding_response,
    validate_uvicorn_process_tree,
    write_requests_csv,
    write_resources_csv,
)

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[3]
DEFAULT_MANIFEST = BASE_DIR / "dataset_manifest.csv"
DEFAULT_OUTPUT_DIR = BASE_DIR.parent / "results" / "async"


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Asyncio + aiohttp Stress Test cho Face-service (/v1/embeddings)"
    )
    p.add_argument("--config", type=Path, default=None, help="File JSON cấu hình (tùy chọn)")
    p.add_argument("--model", choices=VALID_MODELS, default=None, help="r50 hoặc mbf")
    p.add_argument("--concurrency", type=int, default=None, help="Số request đồng thời tối đa (mặc định an toàn: 2)")
    p.add_argument("--duration", type=float, default=None, help="Thời lượng chạy tối đa (giây, mặc định: 60)")
    p.add_argument("--spawn-rate", type=float, default=None, help="Tốc độ tăng worker (users/giây, 0 = mở ngay)")
    p.add_argument("--timeout", type=float, default=None, help="Timeout mỗi request (giây, mặc định: 30)")
    p.add_argument("--max-requests", type=int, default=None, help="Giới hạn tổng số request (tùy chọn)")
    p.add_argument("--base-url", type=str, default=None, help="URL Face-service (mặc định: http://127.0.0.1:8000)")
    p.add_argument("--api-key", type=str, default=None, help="API key (hoặc dùng biến môi trường FACE_SERVICE_API_KEY)")
    p.add_argument("--detector", type=str, default=None, help="Detector (mặc định: retinaface)")
    p.add_argument("--include-192", type=str, default=None, help="true/false (mặc định: false)")
    p.add_argument("--manifest", type=Path, default=None, help="Đường dẫn dataset_manifest.csv")
    p.add_argument("--output-dir", type=Path, default=None, help="Thư mục gốc lưu kết quả")
    p.add_argument("--uvicorn-pid", type=int, default=None, help="PID tiến trình Uvicorn cần giám sát")
    p.add_argument("--monitor-interval", type=float, default=None, help="Chu kỳ lấy mẫu CPU/RAM (giây, mặc định: 2.0)")
    p.add_argument("--max-start-ram", type=float, default=None, help="Ngưỡng RAM tối đa cho phép bắt đầu (%%, mặc định: 80)")
    p.add_argument("--stop-ram", type=float, default=None, help="Ngưỡng RAM dừng khẩn cấp (%%, mặc định: 90)")
    p.add_argument("--min-avail-ram-mb", type=float, default=None, help="Ngưỡng RAM khả dụng tối thiểu (MB, mặc định: 0 = tắt)")
    p.add_argument("--order", choices=("sequential", "random"), default=None, help="Thứ tự chọn ảnh")
    p.add_argument("--seed", type=int, default=None, help="Seed cố định khi --order random")
    return p


def resolve_config(args: argparse.Namespace) -> Dict[str, Any]:
    cfg: Dict[str, Any] = {
        "model": "r50",
        "concurrency": 2,
        "duration": 60.0,
        "spawn_rate": 1.0,
        "timeout": 30.0,
        "max_requests": None,
        "base_url": "http://127.0.0.1:8000",
        "detector": "retinaface",
        "include_192": False,
        "manifest": DEFAULT_MANIFEST,
        "output_dir": DEFAULT_OUTPUT_DIR,
        "uvicorn_pid": None,
        "monitor_interval": 2.0,
        "max_start_ram": 80.0,
        "stop_ram": 90.0,
        "min_avail_ram_mb": 0.0,
        "order": "sequential",
        "seed": 42,
    }
    if args.config is not None:
        with open(args.config, "r", encoding="utf-8") as f:
            file_cfg = json.load(f)
        if not isinstance(file_cfg, dict):
            raise ValueError("File JSON config phải là một object")
        if "include_192" in file_cfg:
            raw_inc = file_cfg["include_192"]
            if not isinstance(raw_inc, bool):
                raise ValueError(
                    f"Trường 'include_192' trong JSON config phải là boolean (true/false), nhận: {type(raw_inc).__name__} ({raw_inc!r})"
                )
            cfg["include_192"] = raw_inc
        for k, v in file_cfg.items():
            if k == "include_192":
                continue
            if k in cfg and v is not None:
                cfg[k] = Path(v) if k in ("manifest", "output_dir") else v

    overrides = {
        "model": args.model,
        "concurrency": args.concurrency,
        "duration": args.duration,
        "spawn_rate": args.spawn_rate,
        "timeout": args.timeout,
        "max_requests": args.max_requests,
        "base_url": args.base_url,
        "detector": args.detector,
        "manifest": args.manifest,
        "output_dir": args.output_dir,
        "uvicorn_pid": args.uvicorn_pid,
        "monitor_interval": args.monitor_interval,
        "max_start_ram": args.max_start_ram,
        "stop_ram": args.stop_ram,
        "min_avail_ram_mb": args.min_avail_ram_mb,
        "order": args.order,
        "seed": args.seed,
    }
    for k, v in overrides.items():
        if v is not None:
            cfg[k] = v

    if args.include_192 is not None:
        val = args.include_192.strip().lower()
        if val not in ("true", "false"):
            raise ValueError(f"--include-192 không hợp lệ: '{args.include_192}'")
        cfg["include_192"] = val == "true"

    if not isinstance(cfg["include_192"], bool):
        raise ValueError(f"include_192 phải là boolean, nhận: {type(cfg['include_192']).__name__}")
    if cfg["concurrency"] < 1:
        raise ValueError("--concurrency phải >= 1")
    if cfg["duration"] <= 0:
        raise ValueError("--duration phải > 0")
    if cfg["timeout"] <= 0:
        raise ValueError("--timeout phải > 0")
    if cfg["spawn_rate"] < 0:
        raise ValueError("--spawn-rate phải >= 0")
    if cfg["monitor_interval"] <= 0:
        raise ValueError("--monitor-interval phải > 0")
    if cfg["max_requests"] is not None and cfg["max_requests"] < 1:
        raise ValueError("--max-requests phải > 0")
    if not (0 < cfg["max_start_ram"] < cfg["stop_ram"] <= 100.0):
        raise ValueError("--max-start-ram và --stop-ram phải thỏa 0 < max_start_ram < stop_ram <= 100")
    if cfg["min_avail_ram_mb"] < 0:
        raise ValueError("--min-avail-ram-mb phải >= 0")
    if cfg["model"] not in VALID_MODELS:
        raise ValueError(f"Model không hợp lệ: {cfg['model']}")

    cfg["api_key"] = (args.api_key if args.api_key is not None else os.environ.get("FACE_SERVICE_API_KEY", "")).strip()
    return cfg


async def resource_monitor_loop(
    *,
    root_proc: Optional[psutil.Process],
    tree_procs: List[psutil.Process],
    topology: str,
    interval: float,
    stop_ram_pct: float,
    min_avail_ram_mb: float,
    stop_event: asyncio.Event,
    samples: List[ResourceSample],
    state: Dict[str, Any],
    log: logging.Logger,
) -> None:
    try:
        proc_map: Dict[int, psutil.Process] = {p.pid: p for p in tree_procs}
        for p in proc_map.values():
            try:
                p.cpu_percent(interval=None)
            except psutil.Error:
                pass
        psutil.cpu_percent(interval=None)

        while not stop_event.is_set():
            ts = now_iso()
            host_cpu = float(psutil.cpu_percent(interval=None))
            vm = psutil.virtual_memory()
            host_ram_pct = float(vm.percent)
            host_used_mb = float(vm.used / (1024.0 ** 2))
            host_avail_mb = float(vm.available / (1024.0 ** 2))

            uv_cpu: Optional[float] = None
            uv_rss: Optional[float] = None
            note_parts = [f"topology={topology}"]

            if root_proc is not None:
                # Cập nhật child mới nếu có, luôn deduplicate theo PID để không cộng trùng
                try:
                    for ch in root_proc.children(recursive=True):
                        if ch.pid not in proc_map and ch.is_running():
                            ch.cpu_percent(interval=None)
                            proc_map[ch.pid] = ch
                except psutil.Error:
                    pass

                total_cpu = 0.0
                total_rss = 0.0
                live_pids: List[int] = []
                for pid, p in list(proc_map.items()):
                    try:
                        total_cpu += float(p.cpu_percent(interval=None))
                        total_rss += float(p.memory_info().rss / (1024.0 ** 2))
                        live_pids.append(pid)
                    except psutil.Error:
                        proc_map.pop(pid, None)

                if live_pids:
                    uv_cpu = total_cpu
                    uv_rss = total_rss
                    note_parts.append(f"pids={live_pids}")
                else:
                    note_parts.append("uvicorn_process_lost")
                    if not stop_event.is_set():
                        state["stop_reason"] = "safety_stop_uvicorn_process_lost"
                        log.warning("Safety stop triggered: Uvicorn process lost")
                        stop_event.set()
                        break

            samples.append(
                ResourceSample(
                    timestamp_iso=ts,
                    uvicorn_pid=root_proc.pid if root_proc is not None else None,
                    uvicorn_cpu_pct=uv_cpu,
                    uvicorn_rss_mb=uv_rss,
                    host_cpu_pct=host_cpu,
                    host_ram_pct=host_ram_pct,
                    host_ram_used_mb=host_used_mb,
                    host_ram_avail_mb=host_avail_mb,
                    notes="; ".join(note_parts),
                )
            )

            reason = evaluate_safety_stop(
                host_ram_pct=host_ram_pct,
                consecutive_conn_errors=state["consecutive_conn_errors"],
                consecutive_failures=state["consecutive_failures"],
                stop_ram_pct=stop_ram_pct,
                host_ram_avail_mb=host_avail_mb,
                min_avail_ram_mb=min_avail_ram_mb,
            )
            if reason is not None and not stop_event.is_set():
                state["stop_reason"] = reason
                log.warning("Safety stop triggered: %s", reason)
                stop_event.set()
                break

            try:
                await asyncio.wait_for(stop_event.wait(), timeout=interval)
            except asyncio.TimeoutError:
                pass
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        log.exception("Resource monitor loop failed unexpectedly: %s", exc)
        if not stop_event.is_set():
            state["stop_reason"] = "safety_stop_resource_monitor_failed"
        stop_event.set()
        raise


async def run_stress(
    cfg: Dict[str, Any],
    run_dir: Path,
    log: logging.Logger,
    root_proc: Optional[psutil.Process] = None,
    tree_procs: Optional[List[psutil.Process]] = None,
    topology: str = "single_process",
) -> Dict[str, Any]:
    samples = load_verified_dataset(Path(cfg["manifest"]), REPO_ROOT)
    concurrency: int = int(cfg["concurrency"])
    duration: float = float(cfg["duration"])
    timeout_s: float = float(cfg["timeout"])
    spawn_rate: float = float(cfg["spawn_rate"])
    max_requests: Optional[int] = cfg["max_requests"]
    include_192_str = "true" if cfg["include_192"] else "false"

    endpoint = f"/v1/embeddings?model={cfg['model']}&detector={cfg['detector']}&include_192={include_192_str}"
    base_url = str(cfg["base_url"]).rstrip("/")
    full_url = f"{base_url}{endpoint}"
    headers = {"X-API-Key": cfg["api_key"]} if cfg["api_key"] else {}

    rng = random.Random(int(cfg["seed"]))
    records: List[RequestRecord] = []
    resource_samples: List[ResourceSample] = []

    stop_event = asyncio.Event()
    sem = asyncio.Semaphore(concurrency)
    state: Dict[str, Any] = {
        "req_seq": 0,
        "active": 0,
        "peak_active": 0,
        "consecutive_conn_errors": 0,
        "consecutive_failures": 0,
        "stop_reason": "completed_duration",
    }

    connector = aiohttp.TCPConnector(limit=concurrency, limit_per_host=concurrency)
    client_timeout = aiohttp.ClientTimeout(total=timeout_s)

    started_at_iso = now_iso()
    t_start = time.monotonic()
    deadline = t_start + duration

    log.info(
        "Starting async stress: tool=%s, model=%s, concurrency=%d, duration=%.1fs, timeout=%.1fs, dataset=%d, topology=%s, url=%s",
        TOOL_VERSION, cfg["model"], concurrency, duration, timeout_s, len(samples), topology, full_url,
    )

    monitor_task = asyncio.create_task(
        resource_monitor_loop(
            root_proc=root_proc,
            tree_procs=tree_procs or [],
            topology=topology,
            interval=float(cfg["monitor_interval"]),
            stop_ram_pct=float(cfg["stop_ram"]),
            min_avail_ram_mb=float(cfg["min_avail_ram_mb"]),
            stop_event=stop_event,
            samples=resource_samples,
            state=state,
            log=log,
        )
    )

    def _on_monitor_done(task: asyncio.Task[None]) -> None:
        if task.cancelled():
            return
        exc = task.exception()
        if exc is not None:
            log.error("Resource monitor task failed unexpectedly: %s", exc)
            if not stop_event.is_set():
                state["stop_reason"] = "safety_stop_resource_monitor_failed"
            stop_event.set()

    monitor_task.add_done_callback(_on_monitor_done)

    async def worker_loop(worker_id: int, session: aiohttp.ClientSession) -> None:
        if spawn_rate > 0 and worker_id > 0:
            delay = worker_id / spawn_rate
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=delay)
                return
            except asyncio.TimeoutError:
                pass

        while not stop_event.is_set() and time.monotonic() < deadline:
            if max_requests is not None and state["req_seq"] >= max_requests:
                state["stop_reason"] = "reached_max_requests"
                stop_event.set()
                break

            async with sem:
                if stop_event.is_set() or time.monotonic() >= deadline:
                    break
                if max_requests is not None and state["req_seq"] >= max_requests:
                    state["stop_reason"] = "reached_max_requests"
                    stop_event.set()
                    break

                state["req_seq"] += 1
                req_id = state["req_seq"]
                img: ImageSample = (
                    rng.choice(samples)
                    if cfg["order"] == "random"
                    else samples[(req_id - 1) % len(samples)]
                )

                req_start_iso = now_iso()
                req_t0 = time.perf_counter()
                http_status = 0
                category = "unexpected_response"
                model_ret: Optional[str] = None
                dim_ret: Optional[int] = None
                err_detail = ""
                recorded = False

                state["active"] += 1
                if state["active"] > state["peak_active"]:
                    state["peak_active"] = state["active"]
                active_now = state["active"]

                try:
                    form = aiohttp.FormData()
                    form.add_field("file", img.data, filename=img.name, content_type=img.content_type)
                    async with session.post(full_url, data=form, headers=headers) as resp:
                        http_status = resp.status
                        raw_text = await resp.text()
                        category, model_ret, dim_ret, err_detail = validate_embedding_response(
                            http_status, raw_text, cfg["model"]
                        )
                except asyncio.TimeoutError:
                    category = "timeout"
                    err_detail = f"Request timeout after {timeout_s}s"
                except aiohttp.ClientError as exc:
                    category = "connection_error"
                    err_detail = f"{type(exc).__name__}: {exc}"
                except asyncio.CancelledError:
                    records.append(
                        RequestRecord(
                            request_id=req_id,
                            start_ts_iso=req_start_iso,
                            end_ts_iso=now_iso(),
                            latency_ms=(time.perf_counter() - req_t0) * 1000.0,
                            http_status=http_status,
                            category="cancelled",
                            model_returned=model_ret,
                            dim_returned=dim_ret,
                            error_detail="Request cancelled/interrupted",
                            image_name=img.name,
                            active_at_start=active_now,
                        )
                    )
                    recorded = True
                    raise
                except Exception as exc:
                    category = "unexpected_response"
                    err_detail = f"{type(exc).__name__}: {exc}"
                finally:
                    # Giảm đúng 1 lần duy nhất cho mỗi lần tăng, không bao giờ âm
                    state["active"] = max(0, state["active"] - 1)

                if not recorded:
                    latency_ms = (time.perf_counter() - req_t0) * 1000.0
                    req_end_iso = now_iso()

                    if category == "success":
                        state["consecutive_conn_errors"] = 0
                        state["consecutive_failures"] = 0
                    else:
                        state["consecutive_failures"] += 1
                        if category == "connection_error":
                            state["consecutive_conn_errors"] += 1
                        else:
                            state["consecutive_conn_errors"] = 0

                    records.append(
                        RequestRecord(
                            request_id=req_id,
                            start_ts_iso=req_start_iso,
                            end_ts_iso=req_end_iso,
                            latency_ms=latency_ms,
                            http_status=http_status,
                            category=category,
                            model_returned=model_ret,
                            dim_returned=dim_ret,
                            error_detail=err_detail,
                            image_name=img.name,
                            active_at_start=active_now,
                        )
                    )

                    reason = evaluate_safety_stop(
                        host_ram_pct=resource_samples[-1].host_ram_pct if resource_samples else 0.0,
                        consecutive_conn_errors=state["consecutive_conn_errors"],
                        consecutive_failures=state["consecutive_failures"],
                        stop_ram_pct=float(cfg["stop_ram"]),
                        host_ram_avail_mb=resource_samples[-1].host_ram_avail_mb if resource_samples else None,
                        min_avail_ram_mb=float(cfg["min_avail_ram_mb"]),
                    )
                    if reason is not None and not stop_event.is_set():
                        state["stop_reason"] = reason
                        log.warning("Safety stop triggered: %s", reason)
                        stop_event.set()
                        break

    try:
        async with aiohttp.ClientSession(connector=connector, timeout=client_timeout) as session:
            workers = [asyncio.create_task(worker_loop(i, session)) for i in range(concurrency)]
            try:
                await asyncio.gather(*workers)
            except (asyncio.CancelledError, KeyboardInterrupt):
                state["stop_reason"] = "cancelled"
                stop_event.set()
                for w in workers:
                    if not w.done():
                        w.cancel()
                await asyncio.gather(*workers, return_exceptions=True)
    except KeyboardInterrupt:
        state["stop_reason"] = "keyboard_interrupt"
        stop_event.set()
    finally:
        stop_event.set()
        monitor_cancelled_by_cleanup = False
        if not monitor_task.done():
            try:
                await asyncio.wait_for(monitor_task, timeout=5.0)
            except asyncio.TimeoutError:
                monitor_cancelled_by_cleanup = True
                monitor_task.cancel()
                await asyncio.gather(monitor_task, return_exceptions=True)
        if monitor_task.cancelled():
            if not monitor_cancelled_by_cleanup:
                log.warning("Resource monitor task was cancelled unexpectedly outside cleanup")
        elif monitor_task.done():
            mon_exc = monitor_task.exception()
            if mon_exc is not None:
                log.error("Resource monitor task terminated with exception: %s", mon_exc)
                if state["stop_reason"] == "completed_duration":
                    state["stop_reason"] = "safety_stop_resource_monitor_failed"

    actual_elapsed_s = time.monotonic() - t_start
    ended_at_iso = now_iso()

    summary = compute_summary(
        model=cfg["model"],
        api_url=full_url,
        detector=cfg["detector"],
        include_192=cfg["include_192"],
        configured_concurrency=concurrency,
        actual_peak_concurrency=state["peak_active"],
        configured_duration_s=duration,
        actual_elapsed_s=actual_elapsed_s,
        timeout_s=timeout_s,
        dataset_count=len(samples),
        records=records,
        resource_samples=resource_samples,
        stop_reason=state["stop_reason"],
        started_at_iso=started_at_iso,
        ended_at_iso=ended_at_iso,
    )

    write_requests_csv(run_dir / "requests.csv", records)
    write_resources_csv(run_dir / "resources.csv", resource_samples)
    with open(run_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    log.info(
        "Completed run: total=%d, success=%d, failed=%d, total_rps=%.3f, stop_reason=%s",
        summary["requests"]["total"],
        summary["requests"]["successful"],
        summary["requests"]["failed"],
        summary["throughput"]["total_rps"],
        summary["stop_reason"],
    )
    return summary


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    cfg = resolve_config(args)

    try:
        root_proc, tree_procs, topology, monitored_pids = validate_uvicorn_process_tree(cfg["uvicorn_pid"])
    except ValueError as exc:
        raise SystemExit(f"[BLOCKED] Uvicorn PID Preflight thất bại: {exc}")

    ok_ram, ram_pct, avail_gb = check_preflight_ram(float(cfg["max_start_ram"]))
    if not ok_ram:
        raise SystemExit(
            f"[BLOCKED] Host RAM hiện tại {ram_pct:.2f}% (avail={avail_gb:.2f} GB) "
            f"vượt ngưỡng bắt đầu <= {cfg['max_start_ram']:.1f}%."
        )
    if float(cfg["min_avail_ram_mb"]) > 0.0 and (avail_gb * 1024.0) < float(cfg["min_avail_ram_mb"]):
        raise SystemExit(
            f"[BLOCKED] Host RAM khả dụng {avail_gb * 1024.0:.1f} MB "
            f"nhỏ hơn ngưỡng tối thiểu {cfg['min_avail_ram_mb']:.0f} MB."
        )

    ts_tag = time.strftime("%Y%m%d_%H%M%S")
    run_dir = Path(cfg["output_dir"]) / f"{cfg['model']}_c{cfg['concurrency']}_{ts_tag}"
    run_dir.mkdir(parents=True, exist_ok=True)

    log = logging.getLogger("async-stress")
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(run_dir / "execution.log", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    log.addHandler(fh)
    log.addHandler(sh)
    log.info("Preflight PID OK: topology=%s, monitored_pids=%s", topology, monitored_pids)

    try:
        asyncio.run(run_stress(cfg, run_dir, log, root_proc=root_proc, tree_procs=tree_procs, topology=topology))
    except KeyboardInterrupt:
        log.warning("Đã nhận KeyboardInterrupt; kết thúc an toàn.")


if __name__ == "__main__":
    main()
