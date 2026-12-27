"""
Face-service benchmark report generator tailored to MEMBER_3_PERFORMANCE_BENCHMARK/results.

Run from:
  reports/face_model_benchmark/03_PERFORMANCE/MEMBER_3_PERFORMANCE_BENCHMARK
Command:
  python scripts/generate_benchmark_report.py

Requires:
  pip install pandas matplotlib tabulate

Reads existing CSV/JSON only. Does not rerun benchmarks or alter source results.
Generates charts/ and PERFORMANCE_RESOURCE_BENCHMARK_REPORT.md.
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
CHARTS = ROOT / "charts"
REPORT = ROOT / "PERFORMANCE_RESOURCE_BENCHMARK_REPORT.md"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print(f"[WARN] JSON read failed: {path}: {exc}")
        return None


def md_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_Không có dữ liệu phù hợp._"
    return df.to_markdown(index=False)


def save_grouped_chart(df, category, model, value, title, ylabel, filename):
    if df.empty or not {category, model, value}.issubset(df.columns):
        return None
    pivot = df.pivot_table(index=category, columns=model, values=value, aggfunc="mean")
    if pivot.empty:
        return None
    ax = pivot.plot(kind="bar", figsize=(10, 5))
    ax.set_title(title)
    ax.set_xlabel(category)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=.25)
    plt.xticks(rotation=0)
    plt.tight_layout()
    path = CHARTS / filename
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def save_line_chart(csv_path: Path, time_col: str, value_col: str, title: str, ylabel: str, out_name: str):
    df = pd.read_csv(csv_path)
    if time_col not in df or value_col not in df:
        return None
    times = pd.to_datetime(df[time_col], errors="coerce")
    values = pd.to_numeric(df[value_col], errors="coerce")
    valid = times.notna() & values.notna()
    if not valid.any():
        return None
    plt.figure(figsize=(10, 4.5))
    plt.plot(times[valid], values[valid])
    plt.title(title)
    plt.xlabel("Timestamp")
    plt.ylabel(ylabel)
    plt.grid(alpha=.25)
    plt.tight_layout()
    out = CHARTS / out_name
    plt.savefig(out, dpi=160)
    plt.close()
    return out


def main():
    if not RESULTS.exists():
        raise SystemExit(f"Không tìm thấy thư mục results: {RESULTS}")
    CHARTS.mkdir(parents=True, exist_ok=True)
    sections = [
        "# BÁO CÁO ĐÁNH GIÁ HIỆU NĂNG VÀ TÀI NGUYÊN FACE-SERVICE",
        "",
        f"**Thư mục dữ liệu nguồn:** `{RESULTS.relative_to(ROOT)}`",
        "**Tạo tự động:** Script đọc các tệp CSV/JSON đã có, không chạy lại phép benchmark.",
        "",
        "## 1. Môi trường thử nghiệm",
        "",
        "Các tệp JSON tổng hợp ghi nhận Python 3.11.9, ONNX Runtime 1.32.0, CPUExecutionProvider, CPU 12 lõi logic và RAM hệ thống 15,712 GB. Benchmark API, toàn pipeline và inference có phạm vi đo khác nhau; không so sánh trực tiếp độ trễ giữa các loại.",
        "",
    ]

    # Model loading summaries
    load_rows = []
    for p in sorted((RESULTS / "model_loading").rglob("summary.json")):
        obj = read_json(p)
        if not obj:
            continue
        model = "MBF" if "mbf" in str(obj.get("model", p.parent.name)).lower() else "R50"
        load_rows.append({
            "Model": model,
            "Model size MB": obj.get("model_size_mb"),
            "Trials": len(obj.get("trials_ms", [])),
            "Load mean ms": obj.get("mean_ms"),
            "Load min ms": obj.get("min_ms"),
            "Load max ms": obj.get("max_ms"),
            "Provider": obj.get("provider_requested"),
            "Run": p.parent.name,
        })
    load_df = pd.DataFrame(load_rows)
    sections += ["## 2. Đánh giá thời gian tải mô hình", "", md_table(load_df), ""]

    # Inference resource summaries; use resource benchmark results, not older plain inference runs.
    infer_rows = []
    for p in sorted((RESULTS / "inference_resource").glob("*/summary.json")):
        obj = read_json(p)
        if not obj:
            continue
        lat = obj.get("latency", {})
        model = "MBF" if "mbf" in str(obj.get("model", p.parent.name)).lower() else "R50"
        infer_rows.append({
            "Model": model,
            "Iterations": obj.get("benchmark_iterations"),
            "Mean ms": lat.get("mean_ms"),
            "P50 ms": lat.get("p50_ms"),
            "P95 ms": lat.get("p95_ms"),
            "P99 ms": lat.get("p99_ms"),
            "Throughput inference/s": lat.get("throughput_inferences_per_second_from_total_latency"),
            "CPU mean %": obj.get("process_cpu_percent_mean_sampled"),
            "CPU peak %": obj.get("process_cpu_percent_max_sampled"),
            "RSS mean MB": obj.get("process_rss_mb_mean_sampled"),
            "RSS peak MB": obj.get("process_rss_mb_peak_sampled"),
            "Load time ms": obj.get("session_load_time_ms"),
            "Run": p.parent.name,
        })
    infer_df = pd.DataFrame(infer_rows)
    sections += ["## 3. Đánh giá suy luận và tài nguyên", "", md_table(infer_df), ""]
    if not infer_df.empty:
        chart_df = infer_df.copy()
        chart_df["Label"] = chart_df["Model"] + " / " + chart_df["Iterations"].astype(str) + " iter"
        for col, title, fname in [
            ("Mean ms", "Độ trễ suy luận trung bình", "inference_mean_latency.png"),
            ("P95 ms", "Độ trễ suy luận P95", "inference_p95_latency.png"),
            ("RSS mean MB", "RSS trung bình của tiến trình suy luận", "inference_rss_mean.png"),
        ]:
            pivot = chart_df.set_index("Label")[col]
            plt.figure(figsize=(9, 5))
            pivot.plot(kind="bar")
            plt.title(title); plt.ylabel(col); plt.grid(axis="y", alpha=.25)
            plt.xticks(rotation=20); plt.tight_layout()
            out = CHARTS / fname; plt.savefig(out, dpi=160); plt.close()
            sections += [f"![{title}](charts/{out.name})", ""]

    # Full pipeline official full-run summary, excluding pilot.
    pipeline_csv = RESULTS / "full_pipeline_full" / "summary.csv"
    if pipeline_csv.exists():
        pipe = pd.read_csv(pipeline_csv)
        pipe = pipe.rename(columns={
            "Model": "Model", "Dataset": "Dataset", "TotalImages": "Images",
            "SuccessCount": "Success", "NoFaceCount": "NoFace",
            "MultipleFacesCount": "Multiple faces", "ErrorCount": "Other errors",
            "SuccessRatePercent": "Success rate %",
            "DecodeMeanMs": "Decode mean ms", "ExtractMeanMs": "Extract mean ms",
            "ExtractP50Ms": "Extract P50 ms", "ExtractP95Ms": "Extract P95 ms",
            "ExtractP99Ms": "Extract P99 ms", "TotalMeanMs": "Total mean ms",
            "TotalP50Ms": "Total P50 ms", "TotalP95Ms": "Total P95 ms",
            "TotalP99Ms": "Total P99 ms",
        })
        sections += ["## 4. Đánh giá toàn bộ quy trình xử lý (lượt chạy chính, không gồm thử nghiệm pilot)", "", md_table(pipe), ""]
        for col, title, fname in [
            ("ExtractMeanMs", "Thời gian trích xuất trung bình theo bộ dữ liệu và mô hình", "pipeline_extract_mean.png"),
            ("TotalMeanMs", "Thời gian toàn pipeline trung bình theo bộ dữ liệu và mô hình", "pipeline_total_mean.png"),
            ("SuccessRatePercent", "Tỷ lệ xử lý thành công theo bộ dữ liệu và mô hình", "pipeline_success_rate.png"),
        ]:
            raw = pd.read_csv(pipeline_csv)
            if col in raw:
                cdf = raw.rename(columns={col: "value", "Model": "model", "Dataset": "dataset"})
                out = save_grouped_chart(cdf, "dataset", "model", "value", title,
                                         "%" if "Rate" in col else "Milliseconds", fname)
                if out:
                    sections += [f"![{title}](charts/{out.name})", ""]

    # API summaries from JSON are authoritative and include concurrency/percentiles.
    api_rows = []
    api_jsons = sorted((RESULTS / "api_performance").glob("api_summary_*.json"))
    for p in api_jsons:
        obj = read_json(p)
        if not obj:
            continue
        concurrency = obj.get("concurrency")
        timestamp = obj.get("timestamp", p.stem.replace("api_summary_", ""))
        for r in obj.get("results", []):
            api_rows.append({
                "Run timestamp": timestamp,
                "Concurrency": concurrency,
                "Model": "MBF" if "mbf" in r.get("model", "").lower() else "R50",
                "Requests": r.get("requests"),
                "Success": r.get("success_count"),
                "Errors": r.get("error_count"),
                "Success rate %": r.get("success_rate_percent"),
                "Mean ms": r.get("latency_mean_ms"),
                "P50 ms": r.get("latency_p50_ms"),
                "P95 ms": r.get("latency_p95_ms"),
                "P99 ms": r.get("latency_p99_ms"),
                "Concurrency run": p.name,
            })
    api_df = pd.DataFrame(api_rows)
    sections += ["## 5. Đánh giá hiệu năng API HTTP", "", md_table(api_df), ""]
    if not api_df.empty:
        chart_df = api_df.copy()
        chart_df["Concurrency label"] = "C" + chart_df["Concurrency"].astype(str) + " / " + chart_df["Run timestamp"].astype(str)
        for col, title, fname in [
            ("Mean ms", "Độ trễ API trung bình theo mức đồng thời và lần chạy", "api_mean_latency.png"),
            ("P95 ms", "Độ trễ API P95 theo mức đồng thời và lần chạy", "api_p95_latency.png"),
            ("P99 ms", "Độ trễ API P99 theo mức đồng thời và lần chạy", "api_p99_latency.png"),
            ("Success rate %", "Tỷ lệ request API thành công", "api_success_rate.png"),
        ]:
            out = save_grouped_chart(chart_df.rename(columns={"Concurrency label": "run", "Model": "model", col: "value"}),
                                    "run", "model", "value", title,
                                    "%" if "%" in col else "Milliseconds", fname)
            if out:
                sections += [f"![{title}](charts/{out.name})", ""]

    # API server monitor summaries and time-series plots, all monitor CSVs listed distinctly.
    monitor_rows = []
    api_dir = RESULTS / "api_performance"
    for p in sorted(api_dir.glob("*resources*.csv")) + sorted(api_dir.glob("server_resource_monitor.csv")):
        try:
            df = pd.read_csv(p)
        except Exception as exc:
            print(f"[WARN] Skipping monitor {p}: {exc}")
            continue
        if not {"cpu_percent", "working_set_mb", "private_memory_mb"}.issubset(df.columns):
            continue
        row = {"Monitor file": p.name, "Samples": len(df)}
        for c, label in [("cpu_percent", "CPU"), ("working_set_mb", "Working Set MB"), ("private_memory_mb", "Private Memory MB")]:
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            row[f"{label} avg"] = round(vals.mean(), 2) if not vals.empty else None
            row[f"{label} peak"] = round(vals.max(), 2) if not vals.empty else None
        if "timestamp" in df and not df.empty:
            row["Start"] = str(df["timestamp"].iloc[0])
            row["End"] = str(df["timestamp"].iloc[-1])
        monitor_rows.append(row)
        for c, label, fname in [
            ("cpu_percent", "Theo dõi CPU của Face-service", "api_server_cpu.png"),
            ("working_set_mb", "Working Set của Face-service", "api_server_working_set.png"),
            ("private_memory_mb", "Bộ nhớ riêng của Face-service", "api_server_private_memory.png"),
        ]:
            out = save_line_chart(p, "timestamp", c, f"{label} — {p.name}", label, f"{p.stem}_{fname}")
            if out:
                sections += [f"![{label} — {p.name}](charts/{out.name})", ""]
    monitor_df = pd.DataFrame(monitor_rows)
    sections += ["## 6. Giám sát tài nguyên máy chủ API", "", md_table(monitor_df), "",
                 "Các tệp giám sát được trình bày riêng theo từng lần chạy. Cần kiểm tra thời gian ghi nhận có trùng với lượt benchmark API hay không trước khi xem đó là tài nguyên khi có tải. Không dùng kết quả giám sát lúc nhàn rỗi để đại diện cho tài nguyên khi benchmark.", ""]

    # Dataset validation
    val_json = RESULTS / "dataset_validation" / "validation_summary.json"
    if val_json.exists():
        val = read_json(val_json)
        sections += ["## 7. Kiểm tra bộ dữ liệu", "",
                     md_table(pd.DataFrame([{
                         "Total images": val.get("total_images"),
                         "Valid images": val.get("valid_images"),
                         "Missing": val.get("missing_images"),
                         "Unreadable": val.get("unreadable_images"),
                         "Valid %": val.get("valid_percent"),
                         "CALFW": val.get("dataset_counts", {}).get("CALFW"),
                         "CPLFW": val.get("dataset_counts", {}).get("CPLFW"),
                     }])), ""]

    sections += [
        "## 8. Nhận xét và giới hạn đánh giá",
        "",
        "- Độ trễ API là thời gian xử lý request đầu-cuối; độ trễ inference chỉ đo phần suy luận mô hình; độ trễ full pipeline gồm giải mã ảnh và trích xuất khuôn mặt. Đây là các phạm vi đo khác nhau.",
        "- RPS API không được lấy trực tiếp từ JSON tổng hợp hiện có, vì vậy báo cáo không tự suy diễn thông lượng. Chỉ bổ sung RPS khi kết quả benchmark ghi rõ hoặc có thể tính hợp lệ từ tổng thời gian chạy.",
        "- JSON tổng hợp API có thể chứa thống kê tài nguyên phía client; CSV giám sát tài nguyên server là dữ liệu riêng. Không nhầm lẫn hai loại số liệu.",
        "- Báo cáo đọc kết quả pipeline chính từ `full_pipeline_full`; dữ liệu pilot được loại khỏi kết quả chính.",
        "- Kết quả giám sát tài nguyên API được liệt kê theo từng tệp và cần đối chiếu thời gian với lượt benchmark tương ứng.",
        "- Tỷ lệ request hoặc pipeline xử lý thành công không phải độ chính xác xác minh khuôn mặt.",
        "- Biểu đồ và bảng được tạo từ các tệp kết quả nguồn. Cần kiểm tra báo cáo và cấu hình từng lượt chạy trước khi nộp.",
        "",
        "## 9. Các tệp kết quả nguồn",
        "",
        "- `results/model_loading/*/summary.json`",
        "- `results/inference_resource/*/summary.json` and `latency.csv`",
        "- `results/full_pipeline_full/summary.csv` and `summary.json`",
        "- `results/api_performance/api_summary_*.json` and `api_requests_*.csv`",
        "- `results/api_performance/face_service_resources_*.csv`",
        "- `results/dataset_validation/validation_summary.json`",
    ]
    REPORT.write_text("\n".join(sections) + "\n", encoding="utf-8")
    print(f"Report generated: {REPORT}")
    print(f"Charts generated in: {CHARTS}")
    print(f"API summaries processed: {len(api_jsons)}")
    print(f"Pipeline full-run rows: {len(pd.read_csv(pipeline_csv)) if pipeline_csv.exists() else 0}")
    print("Source results were not modified.")


if __name__ == "__main__":
    main()
