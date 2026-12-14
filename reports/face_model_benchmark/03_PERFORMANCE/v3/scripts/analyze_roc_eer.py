
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.metrics import roc_curve, roc_auc_score

ROOT = Path("reports/face_model_benchmark/03_PERFORMANCE/v3")
RESULTS = ROOT / "results"

RUNS = {
    "LFW_R50": RESULTS / "r50_lfw/r50_lfw_20261213_190509_matching.csv",
    "LFW_MBF": RESULTS / "mbf_lfw/mbf_lfw_20261214_060253_matching.csv",
    "CFP_R50": RESULTS / "r50_cfp/r50_cfp_20261214_081926_matching.csv",
    "CFP_MBF": RESULTS / "mbf_cfp/mbf_cfp_20261214_095855_matching.csv",
}

OUTPUT = ROOT / "roc_eer_analysis"
OUTPUT.mkdir(parents=True, exist_ok=True)

summary = []
roc_tables = []

for run_name, path in RUNS.items():
    if not path.exists():
        print(f"[SKIP] Missing: {path}")
        continue

    df = pd.read_csv(path)

    required = {"label", "similarity", "threshold"}
    if not required.issubset(df.columns):
        raise ValueError(f"{run_name}: Missing columns {required - set(df.columns)}")

    df = df.dropna(subset=["label", "similarity"]).copy()
    y_true = df["label"].astype(int).to_numpy()
    scores = df["similarity"].astype(float).to_numpy()

    if len(np.unique(y_true)) != 2:
        print(f"[SKIP] {run_name}: Dataset must contain both classes")
        continue

    fpr, tpr, thresholds = roc_curve(
        y_true, scores, pos_label=1
    )

    fnr = 1 - tpr
    auc = roc_auc_score(y_true, scores)

    # EER: điểm ROC có |FPR - FNR| nhỏ nhất
    eer_idx = np.nanargmin(np.abs(fpr - fnr))
    eer = (fpr[eer_idx] + fnr[eer_idx]) / 2
    eer_threshold = thresholds[eer_idx]

    # Youden's J: tối đa TPR - FPR
    valid = np.isfinite(thresholds)
    j_scores = tpr[valid] - fpr[valid]
    valid_thresholds = thresholds[valid]
    best_idx = np.argmax(j_scores)

    best_threshold = valid_thresholds[best_idx]
    best_fpr = fpr[valid][best_idx]
    best_tpr = tpr[valid][best_idx]

    # Đánh giá lại tại threshold hiện tại 0.40
    current_threshold = float(df["threshold"].median())
    pred = (scores >= current_threshold).astype(int)

    tp = int(((pred == 1) & (y_true == 1)).sum())
    tn = int(((pred == 0) & (y_true == 0)).sum())
    fp = int(((pred == 1) & (y_true == 0)).sum())
    fn = int(((pred == 0) & (y_true == 1)).sum())

    accuracy = (tp + tn) / len(y_true)
    far = fp / (fp + tn) if fp + tn else 0
    frr = fn / (fn + tp) if fn + tp else 0

    summary.append({
        "run": run_name,
        "samples": len(df),
        "positive_pairs": int((y_true == 1).sum()),
        "negative_pairs": int((y_true == 0).sum()),
        "auc": auc,
        "eer": eer,
        "eer_percent": eer * 100,
        "eer_threshold": eer_threshold,
        "youden_threshold": best_threshold,
        "youden_far": best_fpr,
        "youden_tpr": best_tpr,
        "current_threshold": current_threshold,
        "accuracy_at_current": accuracy,
        "far_at_current": far,
        "frr_at_current": frr,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
    })

    roc_tables.append(pd.DataFrame({
        "run": run_name,
        "threshold": thresholds,
        "fpr": fpr,
        "tpr": tpr,
        "fnr": fnr,
    }))

    print(
        f"{run_name}: AUC={auc:.6f}, "
        f"EER={eer:.4%}, EER threshold={eer_threshold:.6f}, "
        f"Youden threshold={best_threshold:.6f}"
    )

if summary:
    summary_df = pd.DataFrame(summary)
    summary_df.to_csv(
        OUTPUT / "roc_eer_summary.csv",
        index=False,
        encoding="utf-8-sig"
    )

    pd.concat(roc_tables, ignore_index=True).to_csv(
        OUTPUT / "roc_curve_points.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n=== SUMMARY ===")
    print(summary_df.to_string(index=False))
    print(f"\nSaved results to: {OUTPUT.resolve()}")
else:
    print("No valid matching CSV files were analyzed.")
