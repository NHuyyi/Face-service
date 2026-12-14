
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Benchmark v3.2: balanced pair selection, per-stage timing, matching and resources.
Run from the face-service project root.
Does not modify production source or v2 outputs.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
import time
import threading
import hashlib
import os
import platform
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import psutil

# v3/scripts/benchmark_stages.py -> project root
ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import Settings
from app.engine.align import align_face
from app.engine.arcface import ArcFaceRecognizer
from app.engine.mbf import MbfRecognizer
from app.engine.retinaface import RetinaFaceDetector
from app.matching import l2_normalize

V2_SCRIPT = (
    ROOT / "reports/face_model_benchmark/03_PERFORMANCE/"
    "performance_benchmark.py"
)
OUT = Path(__file__).resolve().parents[1]
RAW = OUT / "raw"

WARMUP_CALLS = 20
DEFAULT_REPEATS = 3
EQUIVALENCE_TOLERANCE = 1e-5


class ResourceMonitor:
    """Sample process CPU and RSS memory while the benchmark is running."""
    def __init__(self, interval=0.25):
        self.interval = interval
        self.process = psutil.Process(os.getpid())
        self.samples = []
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.cpu_count = psutil.cpu_count(logical=True) or 1
        self.baseline_rss_mb = None

    def _run(self):
        self.process.cpu_percent(interval=None)
        while not self.stop_event.wait(self.interval):
            try:
                self.samples.append(self._sample())
            except (psutil.Error, OSError):
                continue

    def _sample(self):
        rss_mb = self.process.memory_info().rss / (1024 * 1024)
        cpu_one_core = self.process.cpu_percent(interval=None)
        return {
            "sample_type": "sample",
            "timestamp": datetime.now().isoformat(timespec="milliseconds"),
            "elapsed_sec": time.perf_counter() - self.started,
            "cpu_percent_one_core": cpu_one_core,
            "cpu_percent_total_machine": cpu_one_core / self.cpu_count,
            "logical_cpu_count": self.cpu_count,
            "rss_mb": rss_mb,
        }

    def start(self):
        self.started = time.perf_counter()
        self.process.cpu_percent(interval=None)
        self.baseline_rss_mb = self.process.memory_info().rss / (1024 * 1024)
        self.samples.append({
            "sample_type": "baseline",
            "timestamp": datetime.now().isoformat(timespec="milliseconds"),
            "elapsed_sec": 0.0,
            "cpu_percent_one_core": 0.0,
            "cpu_percent_total_machine": 0.0,
            "logical_cpu_count": self.cpu_count,
            "rss_mb": self.baseline_rss_mb,
        })
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join()
        try:
            self.samples.append(self._sample())
        except (psutil.Error, OSError):
            pass
        rss_values = [row["rss_mb"] for row in self.samples if "rss_mb" in row]
        cpu_values = [
            row["cpu_percent_one_core"] for row in self.samples
            if row.get("sample_type") == "sample"
        ]
        final_rss = rss_values[-1] if rss_values else self.baseline_rss_mb
        summary = {
            "sample_type": "summary",
            "timestamp": datetime.now().isoformat(timespec="milliseconds"),
            "elapsed_sec": time.perf_counter() - self.started,
            "logical_cpu_count": self.cpu_count,
            "rss_baseline_mb": self.baseline_rss_mb,
            "rss_peak_mb": max(rss_values) if rss_values else self.baseline_rss_mb,
            "rss_final_mb": final_rss,
            "rss_delta_final_mb": final_rss - self.baseline_rss_mb,
            "rss_delta_peak_mb": (
                max(rss_values) - self.baseline_rss_mb
                if rss_values else 0.0
            ),
            "cpu_mean_one_core_percent": float(np.mean(cpu_values)) if cpu_values else 0.0,
            "cpu_max_one_core_percent": float(np.max(cpu_values)) if cpu_values else 0.0,
            "cpu_mean_total_machine_percent": (
                float(np.mean(cpu_values)) / self.cpu_count if cpu_values else 0.0
            ),
            "cpu_max_total_machine_percent": (
                float(np.max(cpu_values)) / self.cpu_count if cpu_values else 0.0
            ),
        }
        self.samples.append(summary)
        return self.samples


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_v2_helpers():
    """Reuse only the v2 dataset protocol readers; do not run v2 main()."""
    spec = importlib.util.spec_from_file_location("benchmark_v2_helpers", V2_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load dataset helpers: {V2_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        print(f"No rows to write: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(values):
    a = np.asarray(values, dtype=np.float64)
    a = a[np.isfinite(a)]
    if not len(a):
        return {}
    mean = float(a.mean())
    return {
        "count": int(len(a)),
        "mean_ms": mean,
        "std_ms": float(a.std(ddof=1)) if len(a) > 1 else 0.0,
        "p50_ms": float(np.percentile(a, 50)),
        "p95_ms": float(np.percentile(a, 95)),
        "p99_ms": float(np.percentile(a, 99)),
        "min_ms": float(a.min()),
        "max_ms": float(a.max()),
        "throughput_per_sec": 1000.0 / mean if mean > 0 else 0.0,
    }


def detect_and_align(img, detector, min_face_size):
    """Mirror the production rotation, face-size, and alignment behavior."""
    rotations = [
        (0, None),
        (90, cv2.ROTATE_90_CLOCKWISE),
        (180, cv2.ROTATE_180),
        (270, cv2.ROTATE_90_COUNTERCLOCKWISE),
    ]
    detection_ms = 0.0

    for angle, code in rotations:
        candidate = img if code is None else cv2.rotate(img, code)

        start = time.perf_counter()
        faces = [
            face for face in detector.detect(candidate)
            if face.size >= min_face_size
        ]
        detection_ms += (time.perf_counter() - start) * 1000

        if faces:
            if len(faces) != 1:
                raise RuntimeError(f"MultipleFaces:{len(faces)}")

            start = time.perf_counter()
            aligned = align_face(candidate, faces[0].kps, 112)
            alignment_ms = (time.perf_counter() - start) * 1000
            return aligned, detection_ms, alignment_ms

    raise RuntimeError("NoFace")


def preprocess(aligned_bgr):
    """Same preprocessing operation used by both production recognizers."""
    if aligned_bgr.shape[:2] != (112, 112):
        aligned_bgr = cv2.resize(aligned_bgr, (112, 112))

    return cv2.dnn.blobFromImage(
        aligned_bgr,
        1.0 / 127.5,
        (112, 112),
        (127.5, 127.5, 127.5),
        swapRB=True,
    )


def get_session(recognizer):
    """Access the existing ONNX Runtime session without creating another one."""
    session = getattr(recognizer, "sess", None)
    input_name = getattr(recognizer, "input_name", None)

    if session is None or input_name is None:
        raise RuntimeError(
            "Recognizer session attributes not found. "
            "Expected recognizer.sess and recognizer.input_name."
        )
    return session, input_name


def run_decomposed(recognizer, aligned):
    """Measure preprocessing, inference and normalization separately."""
    session, input_name = get_session(recognizer)

    start = time.perf_counter()
    blob = preprocess(aligned)
    preprocess_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    output = session.run(None, {input_name: blob})[0]
    inference_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    raw_vector = np.asarray(output, dtype=np.float32).ravel()

    if raw_vector.shape != (512,):
        raise ValueError(f"Expected 512D embedding, got {raw_vector.shape}")

    normalized = l2_normalize(raw_vector)
    if not np.all(np.isfinite(normalized)):
        raise ValueError("Embedding contains NaN or Inf")

    normalization_ms = (time.perf_counter() - start) * 1000

    return normalized, {
        "preprocessing_ms": preprocess_ms,
        "inference_ms": inference_ms,
        "normalization_ms": normalization_ms,
        "recognizer_pipeline_ms": (
            preprocess_ms + inference_ms + normalization_ms
        ),
    }


def make_recognizer(model_name, model_path, providers):
    if model_name == "r50":
        return ArcFaceRecognizer(str(model_path), providers)
    if model_name == "mbf":
        return MbfRecognizer(str(model_path), providers)
    raise ValueError(model_name)



def select_balanced_pairs(paths, pairs, max_images):
    """
    Select protocol pairs with both labels while respecting an image cap.
    Pair indices refer to the original full dataset path list (zero-based).
    Returns selected image indices and selected pairs.
    """
    if max_images <= 0:
        return set(range(len(paths))), list(pairs)

    by_label = {
        1: [pair for pair in pairs if int(pair[2]) == 1],
        0: [pair for pair in pairs if int(pair[2]) == 0],
    }
    if not by_label[1] or not by_label[0]:
        raise RuntimeError(
            "Dataset protocol does not contain both positive and negative pairs."
        )

    selected_indices = set()
    selected_pairs = []
    positions = {1: 0, 0: 0}
    labels_order = [1, 0]
    turn = 0

    # Alternate positive/negative candidates; skip pairs that exceed image cap.
    while True:
        progressed = False
        for _ in range(2):
            label = labels_order[turn % 2]
            turn += 1
            candidates = by_label[label]
            while positions[label] < len(candidates):
                pair = candidates[positions[label]]
                positions[label] += 1
                left_idx, right_idx = int(pair[0]), int(pair[1])
                new_indices = selected_indices | {left_idx, right_idx}
                if max(new_indices, default=-1) >= len(paths):
                    continue
                if len(new_indices) <= max_images:
                    selected_indices = new_indices
                    selected_pairs.append(pair)
                    progressed = True
                    break
            if len(selected_indices) >= max_images:
                break
        if len(selected_indices) >= max_images:
            break
        if not progressed:
            break

    labels = {int(pair[2]) for pair in selected_pairs}
    if labels != {0, 1}:
        raise RuntimeError(
            f"Could not select both pair classes within --max-images={max_images}. "
            f"Selected labels: {sorted(labels)}. Increase --max-images."
        )

    return selected_indices, selected_pairs

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset", choices=["lfw", "cfp", "all"], default="lfw"
    )
    parser.add_argument(
        "--model", choices=["r50", "mbf", "both"], default="r50"
    )
    parser.add_argument(
        "--max-images", type=int, default=20,
        help="Smoke test limit. Use 0 for all images."
    )
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    parser.add_argument("--threshold", type=float, default=0.40)
    args = parser.parse_args()

    if args.repeats < 1:
        raise ValueError("--repeats must be >= 1")

    RAW.mkdir(parents=True, exist_ok=True)
    settings = Settings()
    model_dir = Path(settings.models_dir)

    detector_path = model_dir / settings.retinaface_model
    model_paths = {
        "r50": model_dir / settings.arcface_model,
        "mbf": model_dir / settings.arcface_mbf_model,
    }

    for path in [detector_path, *model_paths.values()]:
        if not path.exists():
            raise FileNotFoundError(path)

    providers = [
        item.strip() for item in settings.providers.split(",") if item.strip()
    ]

    helpers = load_v2_helpers()
    datasets = []

    if args.dataset in ("lfw", "all"):
        datasets.append(("LFW", *helpers.lfw_data()))
    if args.dataset in ("cfp", "all"):
        datasets.append(("CFP-FP", *helpers.cfp_data()))

    selected_models = (
        ["r50", "mbf"] if args.model == "both" else [args.model]
    )

    print("BENCHMARK V3.2.1 - BALANCED PAIRS + STAGES + RESOURCES")
    print("Project:", ROOT)
    print("OpenCV:", cv2.__version__)
    print("NumPy:", np.__version__)
    print("ONNX Runtime:", ort.__version__)
    print("Providers:", providers)
    print("Models:", selected_models)
    print("Warm-up calls:", WARMUP_CALLS)
    print("Repeats:", args.repeats)

    all_stage_rows = []
    all_image_rows = []
    all_validation_rows = []
    all_resource_rows = []
    all_matching_rows = []
    all_model_rows = []
    monitor = ResourceMonitor(interval=0.25)
    monitor.start()

    for model_name in selected_models:
        print(f"\n========== MODEL: {model_name.upper()} ==========")

        # Initialize only the selected recognizer in this process.
        init_start = time.perf_counter()
        recognizer = make_recognizer(
            model_name, model_paths[model_name], providers
        )
        recognizer_init_ms = (time.perf_counter() - init_start) * 1000

        detector_start = time.perf_counter()
        detector = RetinaFaceDetector(
            str(detector_path),
            providers,
            settings.det_score_threshold,
            settings.det_nms_threshold,
            settings.det_input_size,
        )
        detector_init_ms = (time.perf_counter() - detector_start) * 1000

        model_path = model_paths[model_name]
        session, session_input_name = get_session(recognizer)
        input_meta = session.get_inputs()[0]
        output_meta = session.get_outputs()[0]
        all_model_rows.append({
            "model": model_name,
            "model_path": str(model_path),
            "model_size_mb": model_path.stat().st_size / (1024 * 1024),
            "model_sha256": sha256_file(model_path),
            "recognizer_init_ms": recognizer_init_ms,
            "detector_init_ms": detector_init_ms,
            "input_name": input_meta.name,
            "input_shape": str(input_meta.shape),
            "input_type": input_meta.type,
            "output_name": output_meta.name,
            "output_shape": str(output_meta.shape),
            "output_type": output_meta.type,
            "providers": str(session.get_providers()),
            "onnxruntime_version": ort.__version__,
            "opencv_version": cv2.__version__,
            "numpy_version": np.__version__,
            "python_version": platform.python_version(),
        })

        # Use a real aligned face for warm-up and equivalence validation.
        first_aligned = None
        for dataset_name, paths, pairs in datasets:
            for path in paths:
                image = cv2.imread(path)
                if image is None:
                    continue
                try:
                    first_aligned, _, _ = detect_and_align(
                        image, detector, settings.min_face_size
                    )
                    break
                except Exception:
                    continue
            if first_aligned is not None:
                break

        if first_aligned is None:
            raise RuntimeError("Could not find a valid face for warm-up.")

        for _ in range(WARMUP_CALLS):
            recognizer.embed(first_aligned)
            run_decomposed(recognizer, first_aligned)

        # Validate decomposed path against the production embed() result.
        production_embedding = recognizer.embed(first_aligned)
        decomposed_embedding, _ = run_decomposed(
            recognizer, first_aligned
        )

        max_abs_diff = float(
            np.max(np.abs(
                np.asarray(production_embedding, dtype=np.float32)
                - decomposed_embedding
            ))
        )
        cosine = float(np.dot(
            production_embedding, decomposed_embedding
        ))

        passed = max_abs_diff <= EQUIVALENCE_TOLERANCE and cosine >= 0.99999

        validation = {
            "model": model_name,
            "max_abs_difference": max_abs_diff,
            "cosine_similarity": cosine,
            "tolerance": EQUIVALENCE_TOLERANCE,
            "passed": passed,
        }
        all_validation_rows.append(validation)

        print(
            f"Equivalence: max_abs_diff={max_abs_diff:.10g}, "
            f"cosine={cosine:.10f}, passed={passed}"
        )

        if not passed:
            raise RuntimeError(
                f"{model_name}: decomposed embedding differs from production. "
                "Benchmark stopped; inspect preprocessing before proceeding."
            )

        for dataset_name, paths, pairs in datasets:
            # Pair indices refer to the original, complete paths list.
            # Keep paths untruncated and select a balanced pair subset first.
            selected_indices, selected_pairs = select_balanced_pairs(
                paths, pairs, args.max_images
            )
            selected_indices = sorted(selected_indices)

            positive_selected = sum(int(pair[2]) == 1 for pair in selected_pairs)
            negative_selected = sum(int(pair[2]) == 0 for pair in selected_pairs)

            print(
                f"\\n{dataset_name}/{model_name}: "
                f"processing {len(selected_indices)} image(s); "
                f"{len(selected_pairs)} selected pairs "
                f"({positive_selected} positive, {negative_selected} negative)"
            )

            embedding_by_index = {}
            valid_by_index = {}
            stage_samples = {
                "detection": [],
                "alignment": [],
                "preprocessing": [],
                "inference": [],
                "normalization": [],
                "recognizer_pipeline": [],
            }

            for progress_index, original_index in enumerate(selected_indices, start=1):
                path = paths[original_index]
                image_index = original_index + 1
                image_start = time.perf_counter()

                try:
                    image = cv2.imread(path)
                    if image is None:
                        raise RuntimeError("ImageReadFailed")

                    aligned, detection_ms, alignment_ms = detect_and_align(
                        image, detector, settings.min_face_size
                    )

                    repeated_measurements = []
                    for _ in range(args.repeats):
                        vector, timings = run_decomposed(
                            recognizer, aligned
                        )
                        repeated_measurements.append(timings)

                    # Record the median repeat for this image.
                    measured = {
                        key: float(np.median([
                            item[key] for item in repeated_measurements
                        ]))
                        for key in repeated_measurements[0]
                    }

                    embedding_by_index[original_index] = vector
                    valid_by_index[original_index] = True
                    stage_samples["detection"].append(detection_ms)
                    stage_samples["alignment"].append(alignment_ms)

                    for key in (
                        "preprocessing", "inference",
                        "normalization", "recognizer_pipeline"
                    ):
                        stage_samples[key].append(measured[f"{key}_ms"])

                    total_ms = (time.perf_counter() - image_start) * 1000

                    all_image_rows.append({
                        "dataset": dataset_name,
                        "model": model_name,
                        "image_index": image_index,
                        "image_path": str(path),
                        "status": "OK",
                        "detection_ms": detection_ms,
                        "alignment_ms": alignment_ms,
                        **measured,
                        "image_pipeline_ms": total_ms,
                    })

                except Exception as exc:
                    valid_by_index[original_index] = False
                    all_image_rows.append({
                        "dataset": dataset_name,
                        "model": model_name,
                        "image_index": image_index,
                        "image_path": str(path),
                        "status": f"ERROR:{type(exc).__name__}:{exc}",
                    })

                if progress_index % 50 == 0 or progress_index == len(selected_indices):
                    print(f"  {progress_index}/{len(selected_indices)} images")

            for stage, values in stage_samples.items():
                all_stage_rows.append({
                    "dataset": dataset_name,
                    "model": model_name,
                    "stage": stage,
                    **summarize(values),
                })

            # Score only protocol pairs whose two images produced embeddings.
            pair_times = []
            pair_count = 0
            correct_count = 0
            positive_count = 0
            negative_count = 0
            for pair_index, (left_idx, right_idx, label, fold) in enumerate(selected_pairs):
                if left_idx not in embedding_by_index or right_idx not in embedding_by_index:
                    continue
                pair_start = time.perf_counter()
                similarity = float(np.dot(
                    embedding_by_index[left_idx], embedding_by_index[right_idx]
                ))
                predicted = int(similarity >= args.threshold)
                pair_ms = (time.perf_counter() - pair_start) * 1000
                pair_times.append(pair_ms)
                pair_count += 1
                positive_count += int(int(label) == 1)
                negative_count += int(int(label) == 0)
                correct_count += int(predicted == int(label))
                all_matching_rows.append({
                    "dataset": dataset_name,
                    "model": model_name,
                    "pair_index": pair_index,
                    "left_image_index": left_idx,
                    "right_image_index": right_idx,
                    "label": int(label),
                    "similarity": similarity,
                    "threshold": args.threshold,
                    "predicted_match": predicted,
                    "correct": int(predicted == int(label)),
                    "matching_ms": pair_ms,
                    "fold": fold,
                })

            all_stage_rows.append({
                "dataset": dataset_name,
                "model": model_name,
                "stage": "matching",
                **summarize(pair_times),
            })
            all_stage_rows.append({
                "dataset": dataset_name,
                "model": model_name,
                "stage": "pair_accuracy_fixed_threshold",
                "count": pair_count,
                "positive_pairs": positive_count,
                "negative_pairs": negative_count,
                "correct": correct_count,
                "accuracy": (correct_count / pair_count) if pair_count else "",
                "threshold": args.threshold,
                "accuracy_note": "balanced smoke-test subset; not a full protocol accuracy estimate",
            })

    resource_samples = monitor.stop()
    for sample in resource_samples:
        all_resource_rows.append(sample)

    # V3.2.1: isolated outputs plus balanced matching and resource measurements.
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_root = OUT / "results"
    results_root.mkdir(parents=True, exist_ok=True)

    for dataset_name, _, _ in datasets:
        dataset_key = "cfp" if dataset_name.upper().startswith("CFP") else "lfw"
        for model_name in selected_models:
            run_dir = results_root / f"{model_name}_{dataset_key}"
            run_dir.mkdir(parents=True, exist_ok=True)
            suffix = f"{model_name}_{dataset_key}_{run_id}"

            image_rows = [
                row for row in all_image_rows
                if row["model"] == model_name and row["dataset"] == dataset_name
            ]
            stage_rows = [
                row for row in all_stage_rows
                if row["model"] == model_name and row["dataset"] == dataset_name
            ]
            validation_rows = [
                row for row in all_validation_rows
                if row["model"] == model_name
            ]

            write_csv(run_dir / f"{suffix}_images.csv", image_rows)
            write_csv(run_dir / f"{suffix}_performance.csv", stage_rows)
            write_csv(run_dir / f"{suffix}_equivalence.csv", validation_rows)
            matching_rows = [
                row for row in all_matching_rows
                if row["model"] == model_name and row["dataset"] == dataset_name
            ]
            write_csv(run_dir / f"{suffix}_matching.csv", matching_rows)
            write_csv(run_dir / f"{suffix}_resources.csv", all_resource_rows)
            write_csv(run_dir / f"{suffix}_model_specs.csv", [
                row for row in all_model_rows if row["model"] == model_name
            ])

    print("\\nBenchmark V3.2.1 completed.")
    print("Output directory:", results_root)
    print("Run ID:", run_id)
    print("Previous V3 smoke-test CSV files were not modified.")


if __name__ == "__main__":
    main()
