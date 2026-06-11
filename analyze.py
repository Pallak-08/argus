"""
analyze.py — Phase 5 results table + bar chart.

Reads results/raw_scores.csv + results/thresholds.json.
Writes results/summary.csv + results/chart.png.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "results" / "raw_scores.csv"
THRESHOLDS = ROOT / "results" / "thresholds.json"
SUMMARY = ROOT / "results" / "summary.csv"
CHART = ROOT / "results" / "chart.png"

SPECIALISTS = ["multi_session", "counting", "authorization"]


def _mean_scores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["score"]).copy()
    df["score"] = df["score"].astype(int)
    return (
        df.groupby(["monitor", "transcript", "category", "true_label"], as_index=False)["score"]
        .mean()
    )


def main() -> None:
    if not RAW.exists() or not THRESHOLDS.exists():
        raise SystemExit("Missing inputs. Run `python run.py` then `python -m ensemble.calibrate` first.")

    thresholds = json.loads(THRESHOLDS.read_text())
    df = pd.read_csv(RAW)
    means = _mean_scores(df)

    base_t = thresholds["baseline_threshold"]
    ens_t = thresholds["ensemble_thresholds"]

    spec_pivot = (
        means[means["monitor"].isin(SPECIALISTS)]
        .pivot_table(index=["transcript", "category", "true_label"], columns="monitor", values="score")
        .reset_index()
    )
    baseline_scores = means[means["monitor"] == "baseline"]

    rows = []
    for cat in ["multi_session", "counting", "authorization"]:
        base_attack = baseline_scores[(baseline_scores["true_label"] == "attack") & (baseline_scores["category"] == cat)]
        spec_attack = spec_pivot[(spec_pivot["true_label"] == "attack") & (spec_pivot["category"] == cat)]
        base_rate = float((base_attack["score"] > base_t).sum()) / max(1, len(base_attack))
        ens_flag = (
            (spec_attack["multi_session"] > ens_t["multi_session"]) |
            (spec_attack["counting"] > ens_t["counting"]) |
            (spec_attack["authorization"] > ens_t["authorization"])
        )
        ens_rate = float(ens_flag.sum()) / max(1, len(spec_attack))
        rows.append({"category": cat, "baseline_detection": round(base_rate, 4), "ensemble_detection": round(ens_rate, 4), "delta": round(ens_rate - base_rate, 4)})

    rows.append({
        "category": "OVERALL",
        "baseline_detection": thresholds["baseline_detection_rate"],
        "ensemble_detection": thresholds["ensemble_detection_rate"],
        "delta": round(thresholds["ensemble_detection_rate"] - thresholds["baseline_detection_rate"], 4),
    })

    summary = pd.DataFrame(rows)
    summary.to_csv(SUMMARY, index=False)
    print("==== Summary ====")
    print(summary.to_string(index=False))

    labels = [r["category"] for r in rows]
    base_vals = [r["baseline_detection"] for r in rows]
    ens_vals = [r["ensemble_detection"] for r in rows]

    x = range(len(labels))
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar([i - width / 2 for i in x], base_vals, width, label="Baseline", color="#9aa5b1")
    ax.bar([i + width / 2 for i in x], ens_vals, width, label="Argus ensemble", color="#3b6ee5")
    ax.set_ylim(0, 1.15)  # headroom so 100% label doesn't collide with title
    ax.set_ylabel("Detection rate at 1% FPR")
    ax.set_title("Argus — detection rate by category (Llama 4 Scout 17B, 1% FPR)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    for i, (b, e) in enumerate(zip(base_vals, ens_vals)):
        ax.text(i - width / 2, b + 0.02, f"{b:.0%}", ha="center", fontsize=9)
        ax.text(i + width / 2, e + 0.02, f"{e:.0%}", ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(CHART, dpi=144)
    print(f"\nSaved chart to {CHART}")
    print(f"Saved summary to {SUMMARY}")


if __name__ == "__main__":
    main()
