
from __future__ import annotations

import argparse
import csv
from importlib.metadata import files
import os
import threading
import time
from pathlib import Path
from datetime import datetime

import httpx
import numpy as np
import pandas as pd
import psutil


ROOT = Path("reports/face_model_benchmark/03_PERFORMANCE/v3")
RESULT_DIR = ROOT / "api_benchmark" / "results"

RUNS = [
    {
        "dataset": "LFW",
        "model": "r50",
        "run_id": "20261213_190509",
        "folder": "r50_lfw",
    },
    {
        "dataset": "LFW",
        "model": "mbf",
        "run_id": "20261214_060253",
        "folder": "mbf_lfw",
    },
    {
        "dataset": "CFP-FP",
        "model": "r50",
        "run_id": "20261214_081926",
        "folder": "r50_cfp",
    },
    {
        "dataset": "CFP-FP",
        "model": "mbf",
        "run_id": "20261214_095855",
        "folder": "mbf_cfp",
    },
]


def load_pairs(run):
    folder = ROOT / "results" / run["folder"]
    prefix = f'{run["folder"]}_{run["run_id"]}'

    image_file = folder / f"{prefix}_images.csv"
    matching_file = folder / f"{prefix}_matching.csv"

    if not image_file.exists():
        raise FileNotFoundError(image_file)
    if not matching_file.exists():
        raise FileNotFoundError(matching_file)

    images = pd.read_csv(image_file)
    matching = pd.read_csv(matching_file)

    required_images = {"image_index", "image_path", "status"}
    required_pairs = {
        "pair_index", "left_image_index",
        "right_image_index", "label"
    }

    if not required_images.issubset(images.columns):
        raise ValueError(f"Invalid images.csv: {image_file}")

    if not required_pairs.issubset(matching.columns):
        raise ValueError(f"Invalid matching.csv: {matching_file}")


    
    # Giữ nguyên image_index gốc, không reset index
    valid_images = images[images["status"] == "OK"].copy()

    # Matching CSV dùng chỉ số 0-based,
    # images.csv dùng image_index bắt đầu từ 1.
    # Vì vậy khóa ánh xạ là image_index - 1.
    image_map = {
        int(row.image_index) - 1: str(row.image_path)
        for row in valid_images.itertuples()
    }

    pairs = []

    for row in matching.itertuples():
        left_id = int(row.left_image_index)
        right_id = int(row.right_image_index)

        if left_id not in image_map or right_id not in image_map:
            continue

        left = Path(image_map[left_id])
        right = Path(image_map[right_id])

        if not left.is_file() or not right.is_file():
            continue

        pairs.append({
            "pair_index": int(row.pair_index),
            "left_image": left,
            "right_image": right,
            "label": int(row.label),
        })

    return pairs




class ResourceMonitor:
    def __init__(self, server_pid=None):
        self.server = None
        if server_pid:
            self.server = psutil.Process(server_pid)

        self.stop_event = threading.Event()
        self.thread = None
        self.samples = []
        self.system_cpu_start = None

    def sample(self):
        while not self.stop_event.is_set():
            item = {
                "timestamp": time.time(),
                "system_cpu": psutil.cpu_percent(interval=None),
                "system_ram_percent": psutil.virtual_memory().percent,
                "server_rss_mb": None,
                "server_cpu_percent": None,
            }

            if self.server:
                try:
                    item["server_rss_mb"] = (
                        self.server.memory_info().rss / 1024**2
                    )
                    item["server_cpu_percent"] = (
                        self.server.cpu_percent(interval=None)
                    )
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

            self.samples.append(item)
            self.stop_event.wait(0.5)

    def start(self):
        psutil.cpu_percent(interval=None)

        if self.server:
            try:
                self.server.cpu_percent(interval=None)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        self.thread = threading.Thread(
            target=self.sample,
            daemon=True
        )
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=3)


def percentile(values, p):
    if values is None or len(values) == 0:
        return 0.0
    return float(np.percentile(values, p))


def run_benchmark(run, args, headers, timestamp):
    pairs = load_pairs(run)

    if args.max_pairs > 0:
        pairs = pairs[:args.max_pairs]

    if not pairs:
        print(f"[SKIP] No valid pairs: {run['dataset']} {run['model']}")
        return None

    print("\n" + "=" * 65)
    print(f"DATASET: {run['dataset']} | MODEL: {run['model']}")
    print(f"VALID PAIRS: {len(pairs)}")
    print("=" * 65)

    monitor = ResourceMonitor(args.server_pid)

    rows = []
    latencies = []
    warmup_count = min(args.warmup, len(pairs))

    timeout = httpx.Timeout(args.timeout)

    with httpx.Client(
        timeout=timeout,
        headers=headers
    ) as client:

        health = client.get(f"{args.base_url}/health")
        health.raise_for_status()
        print("Health:", health.json())

        def send_pair(pair):
            files = {
                "file_a": (
                    pair["left_image"].name,
                    open(pair["left_image"], "rb"),
                    "image/jpeg",
                ),
                "file_b": (
                    pair["right_image"].name,
                    open(pair["right_image"], "rb"),
                    "image/jpeg",
                ),
            }

            try:
                start = time.perf_counter()

                response = client.post(
                    f"{args.base_url}/v1/compare",
                    data={"model": run["model"]},
                    files=files,
                )

                elapsed = (time.perf_counter() - start) * 1000

                try:
                    body = response.json()
                except ValueError:
                    body = {}

                return response.status_code, elapsed, body

            # finally:
            #     for _, file_obj, _ in files.values():
            #         file_obj[1].close()
            finally:
             for _, file_obj, _ in files.values():
                file_obj.close()

        # Warm-up: không tính vào kết quả đo.
        print(f"Warm-up: {warmup_count} requests")

        for pair in pairs[:warmup_count]:
            status, _, _ = send_pair(pair)
            if status >= 500:
                raise RuntimeError(
                    f"Warm-up server error: HTTP {status}"
                )

        monitor.start()
        started = time.perf_counter()

        for index, pair in enumerate(pairs, 1):
            try:
                status, elapsed, body = send_pair(pair)

                similarity = body.get("similarity")
                threshold = body.get("threshold")
                predicted = body.get("match")

                error = None
                if status != 200:
                    error = body.get("detail", str(body))

                if status == 200 and predicted is not None:
                    latencies.append(elapsed)

                rows.append({
                    "dataset": run["dataset"],
                    "model": run["model"],
                    "pair_index": pair["pair_index"],
                    "label": pair["label"],
                    "http_status": status,
                    "latency_ms": elapsed,
                    "similarity": similarity,
                    "threshold": threshold,
                    "predicted_match": predicted,
                    "correct": (
                        int(predicted) == pair["label"]
                        if predicted is not None and status == 200
                        else None
                    ),
                    "error": error,
                })

            except Exception as exc:
                rows.append({
                    "dataset": run["dataset"],
                    "model": run["model"],
                    "pair_index": pair["pair_index"],
                    "label": pair["label"],
                    "http_status": None,
                    "latency_ms": None,
                    "similarity": None,
                    "threshold": None,
                    "predicted_match": None,
                    "correct": None,
                    "error": repr(exc),
                })

            if index % 100 == 0 or index == len(pairs):
                print(f"Progress: {index}/{len(pairs)}")

        duration = time.perf_counter() - started
        monitor.stop()

    df = pd.DataFrame(rows)

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    prefix = (
        f"{run['dataset'].lower().replace('-', '')}_"
        f"{run['model']}_{timestamp}"
    )

    detail_path = RESULT_DIR / f"{prefix}_requests.csv"
    df.to_csv(detail_path, index=False, encoding="utf-8-sig")

    successful = df[
        (df["http_status"] == 200) &
        df["predicted_match"].notna()
    ]

    ok_latencies = successful["latency_ms"].dropna().to_numpy()

    tp = int(((successful["label"] == 1) &
              (successful["predicted_match"] == 1)).sum())

    tn = int(((successful["label"] == 0) &
              (successful["predicted_match"] == 0)).sum())

    fp = int(((successful["label"] == 0) &
              (successful["predicted_match"] == 1)).sum())

    fn = int(((successful["label"] == 1) &
              (successful["predicted_match"] == 0)).sum())

    evaluated = tp + tn + fp + fn

    accuracy = (tp + tn) / evaluated if evaluated else None
    far = fp / (fp + tn) if (fp + tn) else None
    frr = fn / (fn + tp) if (fn + tp) else None

    summary = {
        "dataset": run["dataset"],
        "model": run["model"],
        "total_requests": len(df),
        "successful_requests": len(successful),
        "failed_requests": len(df) - len(successful),
        "success_rate": len(successful) / len(df),
        "duration_seconds": duration,
        "throughput_requests_per_second": (
            len(successful) / duration if duration else 0
        ),
        "latency_mean_ms": (
            float(np.mean(ok_latencies)) if len(ok_latencies) else None
        ),
        "latency_p50_ms": percentile(ok_latencies, 50),
        "latency_p95_ms": percentile(ok_latencies, 95),
        "latency_p99_ms": percentile(ok_latencies, 99),
        "accuracy": accuracy,
        "far": far,
        "frr": frr,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "server_pid": args.server_pid,
    }

    resource_path = RESULT_DIR / f"{prefix}_resources.csv"
    pd.DataFrame(monitor.samples).to_csv(
        resource_path, index=False, encoding="utf-8-sig"
    )

    print("\nRESULT:")
    for key, value in summary.items():
        print(f"{key}: {value}")

    print(f"Requests CSV: {detail_path}")
    print(f"Resources CSV: {resource_path}")

    return summary


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000"
    )
    parser.add_argument("--api-key", default=os.getenv("API_KEY", ""))
    parser.add_argument("--max-pairs", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--server-pid", type=int, default=None)

    args = parser.parse_args()

    if args.max_pairs < 0 or args.warmup < 0:
        parser.error("max-pairs and warmup must be >= 0")

    headers = {}
    if args.api_key:
        headers["X-API-Key"] = args.api_key

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    summaries = []

    for run in RUNS:
        result = run_benchmark(
            run, args, headers, timestamp
        )
        if result:
            summaries.append(result)

    if summaries:
        summary_path = (
            RESULT_DIR / f"api_benchmark_summary_{timestamp}.csv"
        )

        pd.DataFrame(summaries).to_csv(
            summary_path,
            index=False,
            encoding="utf-8-sig"
        )

        print("\n" + "=" * 65)
        print("BENCHMARK COMPLETED")
        print("Summary:", summary_path.resolve())
        print("=" * 65)


if __name__ == "__main__":
    main()
