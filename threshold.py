"""Cosine similarity threshold sweep (0.60–0.95) against blind human ground truth.

Evaluates False Positives (FP), False Negatives (FN), Accuracy, Precision, Recall, F1,
and asymmetric error cost across cosine thresholds. Strictly refuses to run on blank
human rating sheets — never fabricates human labels or selects a final threshold before
genuine human evaluations exist.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from agreement import (
    IncompleteHumanRatingsError,
    confusion_metrics,
    load_eval_key,
    load_rater_sheet,
    resolve_consensus,
)


def sweep_thresholds(
    y_true: Sequence[bool],
    cosine_scores: Sequence[float],
    start: float = 0.60,
    end: float = 0.95,
    step: float = 0.01,
    fp_weight: float = 2.0,
    fn_weight: float = 1.0,
) -> list[dict[str, Any]]:
    """Sweep cosine thresholds from `start` to `end` inclusive and compute FP/FN metrics."""
    if len(y_true) != len(cosine_scores) or not y_true:
        raise ValueError("y_true and cosine_scores must be non-empty and equal length.")
    if step <= 0 or start > end:
        raise ValueError(f"Invalid sweep range: start={start}, end={end}, step={step}")

    n_steps = int(round((end - start) / step))
    thresholds = [round(start + i * step, 4) for i in range(n_steps + 1)]
    if thresholds[-1] < end - 1e-9:
        thresholds.append(round(end, 4))

    rows: list[dict[str, Any]] = []
    for thr in thresholds:
        preds = [score >= thr for score in cosine_scores]
        cm = confusion_metrics(y_true, preds)
        n = cm["n"]
        neg_total = cm["fp"] + cm["tn"]
        pos_total = cm["tp"] + cm["fn"]
        fpr = cm["fp"] / neg_total if neg_total > 0 else 0.0
        fnr = cm["fn"] / pos_total if pos_total > 0 else 0.0
        weighted_cost = fp_weight * cm["fp"] + fn_weight * cm["fn"]
        rows.append({
            "threshold": thr,
            "tp": cm["tp"],
            "fp": cm["fp"],
            "fn": cm["fn"],
            "tn": cm["tn"],
            "fpr": round(fpr, 6),
            "fnr": round(fnr, 6),
            "accuracy": cm["accuracy"],
            "precision": cm["precision"],
            "recall": cm["recall"],
            "f1": cm["f1"],
            "weighted_cost": round(weighted_cost, 4),
            "n": n,
        })
    return rows


def select_best_threshold(sweep_rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Select threshold minimizing weighted cost (ties broken by higher F1, then higher threshold)."""
    if not sweep_rows:
        raise ValueError("Empty sweep results.")
    return min(
        sweep_rows,
        key=lambda r: (r["weighted_cost"], -r["f1"], -r["accuracy"], -r["threshold"]),
    )


def plot_threshold_sweep(
    sweep_rows: Sequence[dict[str, Any]],
    out_png: pathlib.Path,
    best_row: dict[str, Any] | None = None,
    fp_weight: float = 2.0,
    fn_weight: float = 1.0,
) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    thrs = [r["threshold"] for r in sweep_rows]
    fps = [r["fp"] for r in sweep_rows]
    fns = [r["fn"] for r in sweep_rows]
    accs = [r["accuracy"] * 100.0 for r in sweep_rows]
    precs = [r["precision"] * 100.0 for r in sweep_rows]
    recs = [r["recall"] * 100.0 for r in sweep_rows]
    f1s = [r["f1"] * 100.0 for r in sweep_rows]

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8))

    axes[0].plot(thrs, fps, color="#D55E00", marker="o", markersize=3.5, linewidth=2.1, label="False Positives (FP: broken approved)")
    axes[0].plot(thrs, fns, color="#0072B2", marker="s", markersize=3.5, linewidth=2.1, label="False Negatives (FN: kept rejected)")
    if best_row is not None:
        axes[0].axvline(
            best_row["threshold"], color="#009E73", linestyle="--", linewidth=1.6,
            label=f"Min weighted cost ({fp_weight:.0f}×FP+{fn_weight:.0f}×FN): {best_row['threshold']:.2f}",
        )
    axes[0].set_xlabel("Cosine Similarity Threshold")
    axes[0].set_ylabel("Error Count")
    axes[0].set_title(f"FP vs. FN Across Cosine Thresholds (N={sweep_rows[0]['n']})")
    axes[0].grid(True, linestyle="--", alpha=0.3)
    axes[0].legend(loc="best", fontsize=8.5)

    axes[1].plot(thrs, accs, color="#333333", linewidth=2.0, linestyle=":", label="Accuracy (%)")
    axes[1].plot(thrs, precs, color="#009E73", linewidth=2.0, label="Precision (%)")
    axes[1].plot(thrs, recs, color="#0072B2", linewidth=2.0, label="Recall (%)")
    axes[1].plot(thrs, f1s, color="#CC79A7", linewidth=2.0, linestyle="-.", label="F1 Score (%)")
    if best_row is not None:
        axes[1].axvline(best_row["threshold"], color="#009E73", linestyle="--", linewidth=1.6)
    axes[1].set_xlabel("Cosine Similarity Threshold")
    axes[1].set_ylabel("Score (%)")
    axes[1].set_ylim(-3, 105)
    axes[1].set_title("Accuracy, Precision, Recall & F1 vs. Cosine Threshold")
    axes[1].grid(True, linestyle="--", alpha=0.3)
    axes[1].legend(loc="best", fontsize=8.5)

    fig.suptitle("Cosine Similarity Threshold Sweep (0.60–0.95) Against Blind Human Ground Truth", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def format_markdown(
    sweep_rows: Sequence[dict[str, Any]],
    best_row: dict[str, Any],
    fp_weight: float,
    fn_weight: float,
    consensus_mode: str,
) -> str:
    lines = [
        "# Cosine Similarity Threshold Sweep (0.60–0.95)",
        "",
        f"- **Human Ground Truth:** `{consensus_mode}` consensus (`N = {sweep_rows[0]['n']}`)",
        f"- **Psychology Error-Cost Weighting:** `FP weight = {fp_weight:.1f}` (approving a corrupted clinical/research claim), `FN weight = {fn_weight:.1f}` (flagging a valid translation for review)",
        f"- **Selected Threshold:** **`{best_row['threshold']:.2f}`** (`TP={best_row['tp']}, FP={best_row['fp']}, FN={best_row['fn']}, TN={best_row['tn']}`, Accuracy `{best_row['accuracy']*100:.1f}%`, Precision `{best_row['precision']*100:.1f}%`, Recall `{best_row['recall']*100:.1f}%`, F1 `{best_row['f1']*100:.1f}%`)",
        "",
        "| Threshold | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | Weighted Cost |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in sweep_rows:
        lines.append(
            f"| `{r['threshold']:.2f}` | {r['tp']} | {r['fp']} | {r['fn']} | {r['tn']} | "
            f"{r['accuracy']*100:.1f}% | {r['precision']*100:.1f}% | {r['recall']*100:.1f}% | "
            f"{r['f1']*100:.1f}% | {r['weighted_cost']:.1f} |"
        )
    return "\n".join(lines) + "\n"


def run_threshold_analysis(
    rater_a_path: pathlib.Path,
    rater_b_path: pathlib.Path,
    key_path: pathlib.Path,
    start: float = 0.60,
    end: float = 0.95,
    step: float = 0.01,
    fp_weight: float = 2.0,
    fn_weight: float = 1.0,
    consensus_mode: str = "strict_and",
) -> dict[str, Any]:
    ratings_a = load_rater_sheet(rater_a_path, "Rater A")
    ratings_b = load_rater_sheet(rater_b_path, "Rater B")
    key_map = load_eval_key(key_path)
    pids, y_true = resolve_consensus(ratings_a, ratings_b, mode=consensus_mode)
    cos_scores = [key_map[p]["cosine_sim"] for p in pids]
    rows = sweep_thresholds(
        y_true=y_true,
        cosine_scores=cos_scores,
        start=start,
        end=end,
        step=step,
        fp_weight=fp_weight,
        fn_weight=fn_weight,
    )
    best = select_best_threshold(rows)
    return {
        "n": len(pids),
        "consensus_mode": consensus_mode,
        "fp_weight": fp_weight,
        "fn_weight": fn_weight,
        "recommended_threshold": best,
        "sweep": rows,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sweep cosine similarity thresholds (0.60–0.95) vs. human ratings.")
    parser.add_argument("--rater-a", type=pathlib.Path, default=pathlib.Path("results/human_rater_A.csv"))
    parser.add_argument("--rater-b", type=pathlib.Path, default=pathlib.Path("results/human_rater_B.csv"))
    parser.add_argument("--key", type=pathlib.Path, default=pathlib.Path("results/human_eval_key.csv"))
    parser.add_argument("--start", type=float, default=0.60)
    parser.add_argument("--end", type=float, default=0.95)
    parser.add_argument("--step", type=float, default=0.01)
    parser.add_argument("--fp-weight", type=float, default=2.0)
    parser.add_argument("--fn-weight", type=float, default=1.0)
    parser.add_argument("--consensus-mode", choices=("strict_and", "agreed_only"), default="strict_and")
    parser.add_argument("--out-md", type=pathlib.Path, default=None)
    parser.add_argument("--out-png", type=pathlib.Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = run_threshold_analysis(
            rater_a_path=args.rater_a,
            rater_b_path=args.rater_b,
            key_path=args.key,
            start=args.start,
            end=args.end,
            step=args.step,
            fp_weight=args.fp_weight,
            fn_weight=args.fn_weight,
            consensus_mode=args.consensus_mode,
        )
    except (IncompleteHumanRatingsError, FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(
            format_markdown(
                result["sweep"],
                result["recommended_threshold"],
                args.fp_weight,
                args.fn_weight,
                args.consensus_mode,
            ),
            encoding="utf-8",
        )
    if args.out_png is not None:
        plot_threshold_sweep(
            result["sweep"],
            args.out_png,
            best_row=result["recommended_threshold"],
            fp_weight=args.fp_weight,
            fn_weight=args.fn_weight,
        )

    print(json.dumps({k: v for k, v in result.items() if k != "sweep"} | {"sweep_points": len(result["sweep"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
