
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent
PLOT_DIR = ROOT / "plots"

PLOT_DIR.mkdir(parents=True, exist_ok=True)

PERFORMANCE_FILE = ROOT / "performance_results.csv"
RESOURCE_FILE = ROOT / "resource_usage.csv"

DATASETS = ["LFW", "CFP-FP"]
MODELS = ["r50", "mbf"]
LABELS = ["R50", "MBF"]

DPI = 200


# ==================================================
# LOAD AND VALIDATE DATA
# ==================================================

if not PERFORMANCE_FILE.exists():
    raise FileNotFoundError(
        f"Performance CSV not found: {PERFORMANCE_FILE}"
    )

if not RESOURCE_FILE.exists():
    raise FileNotFoundError(
        f"Resource CSV not found: {RESOURCE_FILE}"
    )

performance = pd.read_csv(PERFORMANCE_FILE)
resource = pd.read_csv(RESOURCE_FILE)


def validate_columns(data, required_columns, filename):
    """Check whether the CSV contains required columns."""
    missing = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"{filename} is missing columns: {missing}\n"
            f"Available columns: {list(data.columns)}"
        )


validate_columns(
    performance,
    [
        "benchmark_type",
        "stage",
        "dataset",
        "model",
        "mean_ms",
        "throughput_per_sec",
    ],
    PERFORMANCE_FILE.name,
)

validate_columns(
    resource,
    [
        "dataset",
        "model",
        "rss_mean_mb",
        "rss_peak_mb",
        "cpu_mean_total_machine_percent",
    ],
    RESOURCE_FILE.name,
)


# Normalize model names
performance["model"] = (
    performance["model"].astype(str).str.lower()
)

resource["model"] = (
    resource["model"].astype(str).str.lower()
)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def get_grouped_values(data, value_column):
    """
    Return values in fixed dataset/model order.
    Raise an error if a required combination is missing.
    """

    values_by_model = {}

    for model, label in zip(MODELS, LABELS):
        values = []

        for dataset in DATASETS:
            rows = data[
                (data["dataset"] == dataset)
                & (data["model"] == model)
            ]

            if rows.empty:
                raise ValueError(
                    f"Missing data: dataset={dataset}, "
                    f"model={model}, column={value_column}"
                )

            if len(rows) > 1:
                raise ValueError(
                    f"Duplicate rows: dataset={dataset}, "
                    f"model={model}, column={value_column}"
                )

            value = pd.to_numeric(
                rows.iloc[0][value_column],
                errors="coerce"
            )

            if pd.isna(value):
                raise ValueError(
                    f"Invalid value for {dataset}/{model}: "
                    f"{value_column}"
                )

            values.append(float(value))

        values_by_model[label] = values

    return values_by_model


def grouped_bar(ax, data, value_column, title, ylabel):
    """Draw grouped bars for R50 and MBF on LFW and CFP-FP."""

    values_by_model = get_grouped_values(
        data,
        value_column
    )

    x = np.arange(len(DATASETS))
    width = 0.34

    for i, label in enumerate(LABELS):
        values = values_by_model[label]

        positions = x + (i - 0.5) * width

        bars = ax.bar(
            positions,
            values,
            width,
            label=label
        )

        ax.bar_label(
            bars,
            fmt="%.2f",
            padding=3,
            fontsize=8
        )

    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(DATASETS)
    ax.legend()

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.35
    )

    ax.set_axisbelow(True)


# ==================================================
# 1. OFFLINE INFERENCE LATENCY
# ==================================================

inference = performance[
    (performance["benchmark_type"] == "offline_stage")
    & (performance["stage"] == "inference")
].copy()

fig, ax = plt.subplots(figsize=(8, 5))

grouped_bar(
    ax,
    inference,
    "mean_ms",
    "Offline Inference Latency: R50 vs MBF",
    "Mean latency (ms)"
)

fig.tight_layout()

fig.savefig(
    PLOT_DIR / "01_inference_latency.png",
    dpi=DPI
)

plt.close(fig)


# ==================================================
# 2. FULL API END-TO-END HTTP LATENCY
# ==================================================

api = performance[
    (performance["benchmark_type"] == "api_full")
    & (performance["stage"] == "end_to_end_http")
].copy()

fig, ax = plt.subplots(figsize=(8, 5))

grouped_bar(
    ax,
    api,
    "mean_ms",
    "Full API End-to-End HTTP Latency",
    "Mean latency (ms)"
)

fig.tight_layout()

fig.savefig(
    PLOT_DIR / "02_api_http_latency.png",
    dpi=DPI
)

plt.close(fig)


# ==================================================
# 3. API THROUGHPUT COMPARISON
# ==================================================

fig, ax = plt.subplots(figsize=(8, 5))

grouped_bar(
    ax,
    api,
    "throughput_per_sec",
    "API Throughput: R50 vs MBF",
    "Throughput (requests/second)"
)

fig.tight_layout()

fig.savefig(
    PLOT_DIR / "05_throughput_comparison.png",
    dpi=DPI
)

plt.close(fig)


# ==================================================
# 4. RSS MEMORY: MEAN VS PEAK
# ==================================================

resource["configuration"] = (
    resource["dataset"].astype(str)
    + " "
    + resource["model"].str.upper()
)

x = np.arange(len(resource))
width = 0.36

fig, ax = plt.subplots(figsize=(10, 5))

bars_mean = ax.bar(
    x - width / 2,
    resource["rss_mean_mb"],
    width,
    label="RSS mean"
)

bars_peak = ax.bar(
    x + width / 2,
    resource["rss_peak_mb"],
    width,
    label="RSS peak"
)

ax.bar_label(
    bars_mean,
    fmt="%.1f",
    padding=3,
    fontsize=8
)

ax.bar_label(
    bars_peak,
    fmt="%.1f",
    padding=3,
    fontsize=8
)

ax.set_title("Memory Usage: RSS Mean vs Peak")
ax.set_ylabel("Memory (MB)")
ax.set_xticks(x)
ax.set_xticklabels(resource["configuration"])
ax.legend()

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.35
)

ax.set_axisbelow(True)

fig.tight_layout()

fig.savefig(
    PLOT_DIR / "03_memory_rss_comparison.png",
    dpi=DPI
)

plt.close(fig)


# ==================================================
# 5. AVERAGE TOTAL MACHINE CPU USAGE
# ==================================================

fig, ax = plt.subplots(figsize=(10, 5))

bars = ax.bar(
    x,
    resource["cpu_mean_total_machine_percent"]
)

ax.bar_label(
    bars,
    fmt="%.2f%%",
    padding=3,
    fontsize=8
)

ax.set_title("Average Total Machine CPU Usage")
ax.set_ylabel("CPU usage (%)")
ax.set_xticks(x)
ax.set_xticklabels(resource["configuration"])

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.35
)

ax.set_axisbelow(True)

fig.tight_layout()

fig.savefig(
    PLOT_DIR / "04_cpu_usage_comparison.png",
    dpi=DPI
)

plt.close(fig)


# ==================================================
# FINAL VERIFICATION
# ==================================================

print("\n========== PLOTS CREATED ==========")

plot_files = sorted(PLOT_DIR.glob("*.png"))

for path in plot_files:
    print(
        f"{path.name} "
        f"({path.stat().st_size:,} bytes)"
    )

expected_plots = [
    "01_inference_latency.png",
    "02_api_http_latency.png",
    "03_memory_rss_comparison.png",
    "04_cpu_usage_comparison.png",
    "05_throughput_comparison.png",
]

missing_plots = [
    name for name in expected_plots
    if not (PLOT_DIR / name).exists()
]

print("\nOUTPUT DIRECTORY:")
print(PLOT_DIR)

print("\nTOTAL PNG FILES:", len(plot_files))

if missing_plots:
    print("\nMISSING PLOTS:")
    for name in missing_plots:
        print("-", name)

    raise RuntimeError("Some benchmark plots were not generated.")

print("\nSUCCESS: All 5 benchmark plots generated.")
