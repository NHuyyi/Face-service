"""Bộ khung thu thập CPU/RAM cho Phase 2+ Stress & Reliability Benchmark.

Phân tách rạch ròi:
1. Tài nguyên của Face-service target (qua Docker container stats hoặc PID tiến trình Uvicorn).
2. Tài nguyên của máy chạy Locust (benchmark host) để tránh nhầm lẫn tải client với server.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple

import psutil


def _parse_mem_mb(mem_str: str) -> float:
    """Chuyển chuỗi như '412.5MiB' hoặc '1.2GiB' từ docker stats sang MB."""
    token = mem_str.split("/")[0].strip()
    num_chars = "".join(ch for ch in token if ch.isdigit() or ch == ".")
    unit = token[len(num_chars):].strip().lower()
    val = float(num_chars) if num_chars else 0.0
    if unit.startswith("gib") or unit == "gb":
        return val * 1024.0
    if unit.startswith("kib") or unit == "kb":
        return val / 1024.0
    return val


def read_docker_stats(container: str) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Đọc (cpu_pct, mem_mb, mem_pct) của container Docker qua `docker stats --no-stream`."""
    cmd = [
        "docker",
        "stats",
        "--no-stream",
        "--format",
        "{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}",
        container,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    if res.returncode != 0 or not res.stdout.strip():
        return None, None, None
    parts = res.stdout.strip().split("|")
    if len(parts) != 3:
        return None, None, None
    cpu_pct = float(parts[0].strip().rstrip("%"))
    mem_mb = _parse_mem_mb(parts[1])
    mem_pct = float(parts[2].strip().rstrip("%"))
    return cpu_pct, mem_mb, mem_pct


def read_pid_stats(proc: psutil.Process) -> Tuple[float, float, float]:
    """Đọc (cpu_pct, rss_mb, mem_pct) của tiến trình Face-service cục bộ."""
    cpu_pct = proc.cpu_percent(interval=None)
    rss_mb = proc.memory_info().rss / (1024.0 * 1024.0)
    mem_pct = proc.memory_percent()
    return cpu_pct, rss_mb, mem_pct


def monitor(
    out_csv: Path,
    interval: float = 2.0,
    duration: Optional[float] = None,
    docker_container: Optional[str] = None,
    pid: Optional[int] = None,
) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    proc = psutil.Process(pid) if pid else None
    if proc is not None:
        proc.cpu_percent(interval=None)
    psutil.cpu_percent(interval=None)

    mode = "docker" if docker_container else ("pid" if proc else "host_only")
    start = time.monotonic()

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp_iso",
            "target_mode",
            "target_cpu_pct",
            "target_mem_mb",
            "target_mem_pct",
            "benchmark_host_cpu_pct",
            "benchmark_host_mem_mb",
            "benchmark_host_mem_pct",
            "notes",
        ])

        while True:
            ts = dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")
            host_cpu = psutil.cpu_percent(interval=None)
            vm = psutil.virtual_memory()
            host_mem_mb = vm.used / (1024.0 * 1024.0)
            host_mem_pct = vm.percent

            t_cpu = t_mem_mb = t_mem_pct = None
            note = ""
            if docker_container:
                try:
                    t_cpu, t_mem_mb, t_mem_pct = read_docker_stats(docker_container)
                    if t_cpu is None:
                        note = f"docker_stats_unavailable:{docker_container}"
                except Exception as exc:
                    note = f"docker_stats_error:{exc}"
            elif proc is not None:
                try:
                    t_cpu, t_mem_mb, t_mem_pct = read_pid_stats(proc)
                except psutil.Error as exc:
                    note = f"pid_error:{exc}"
            else:
                note = "no_target_specified_host_only"

            writer.writerow([
                ts,
                mode,
                f"{t_cpu:.2f}" if t_cpu is not None else "",
                f"{t_mem_mb:.2f}" if t_mem_mb is not None else "",
                f"{t_mem_pct:.2f}" if t_mem_pct is not None else "",
                f"{host_cpu:.2f}",
                f"{host_mem_mb:.2f}",
                f"{host_mem_pct:.2f}",
                note,
            ])
            f.flush()

            if duration is not None and (time.monotonic() - start) >= duration:
                break
            time.sleep(interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="Resource monitor cho Face-service benchmark")
    parser.add_argument("--out", type=Path, required=True, help="Đường dẫn file CSV đầu ra")
    parser.add_argument("--interval", type=float, default=2.0, help="Chu kỳ lấy mẫu (giây)")
    parser.add_argument("--duration", type=float, default=None, help="Tổng thời gian chạy (giây)")
    parser.add_argument("--docker-container", type=str, default=None, help="Tên Docker container của Face-service")
    parser.add_argument("--pid", type=int, default=None, help="PID tiến trình Uvicorn/Face-service")
    args = parser.parse_args()
    monitor(args.out, args.interval, args.duration, args.docker_container, args.pid)


if __name__ == "__main__":
    main()
