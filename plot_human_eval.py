"""Generate publication-quality 300-DPI human evaluation & threshold calibration figures.

Reads ONLY the genuine completed human rating CSVs (`results/human_rater_A.csv`,
`results/human_rater_B.csv`) and `results/human_eval_key.csv` without modifying any inputs.
"""

from __future__ import annotations

import pathlib
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import agreement
import threshold


def _draw_binary_cm(
    ax: plt.Axes,
    mat: np.ndarray,
    cell_labels: list[list[str]],
    x_ticks: list[str],
    y_ticks: list[str],
    title: str,
    cmap: str = "Blues",
) -> None:
    vmax = max(1.0, float(mat.max()))
    im = ax.imshow(mat, cmap=cmap, vmin=0, vmax=vmax)
    for i in range(2):
        for j in range(2):
            val = int(mat[i, j])
            color = "white" if val > vmax * 0.55 else "#111827"
            ax.text(
                j,
                i,
                f"{cell_labels[i][j]}\n{val}",
                ha="center",
                va="center",
                fontsize=11.5,
                fontweight="bold",
                color=color,
            )
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(x_ticks, fontsize=9.5)
    ax.set_yticklabels(y_ticks, fontsize=9.5)
    ax.set_title(title, fontsize=10, fontweight="bold", pad=8)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)


def plot_human_inter_rater(
    report: dict[str, Any],
    ratings_a: dict[str, bool],
    key_map: dict[str, dict[str, Any]],
    out_png: pathlib.Path,
) -> None:
    """Plot Rater A vs. Rater B confusion matrix and language/label breakdown."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    hr = report["human_inter_rater"]

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.7))

    mat = np.array(
        [[hr["both_yes"], hr["a_yes_b_no"]], [hr["a_no_b_yes"], hr["both_no"]]],
        dtype=float,
    )
    _draw_binary_cm(
        axes[0],
        mat,
        [["Both Yes", "A Yes / B No"], ["A No / B Yes", "Both No"]],
        ["Rater B: Yes", "Rater B: No"],
        ["Rater A: Yes", "Rater A: No"],
        (
            f"Human Inter-Rater Confusion Matrix (N={hr['n']})\n"
            f"Agreement={hr['percent_agreement']:.1f}% | p_e={hr['p_e']:.3f} | "
            f"Cohen's κ={hr['cohens_kappa']:.4f}"
        ),
        cmap="Greens",
    )

    # Panel B: Breakdown by language (Human vs Judge vs Cosine>=0.85 vs Cosine>=0.95)
    langs = ["English", "Hebrew"]
    human_yes_pct = []
    judge_match_pct = []
    cos85_match_pct = []
    cos95_match_pct = []
    counts = []
    for lang in langs:
        pids = [p for p, k in key_map.items() if k["language"] == lang]
        n = len(pids)
        counts.append(n)
        human_yes_pct.append(100.0 * sum(ratings_a[p] for p in pids) / n)
        judge_match_pct.append(100.0 * sum(ratings_a[p] == key_map[p]["meaning_preserved"] for p in pids) / n)
        cos85_match_pct.append(100.0 * sum(ratings_a[p] == (key_map[p]["cosine_sim"] >= 0.85) for p in pids) / n)
        cos95_match_pct.append(100.0 * sum(ratings_a[p] == (key_map[p]["cosine_sim"] >= 0.95) for p in pids) / n)

    x = np.arange(len(langs))
    w = 0.23
    b1 = axes[1].bar(x - w, judge_match_pct, width=w, color="#0072B2", label="LLM Judge Match (%)")
    b2 = axes[1].bar(x, cos85_match_pct, width=w, color="#D55E00", label="Cosine ≥ 0.85 Match (%)")
    b3 = axes[1].bar(x + w, cos95_match_pct, width=w, color="#009E73", label="Cosine ≥ 0.95 Match (%)")
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            axes[1].text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.5)

    axes[1].set_xticks(x)
    axes[1].set_xticklabels([f"{l}\n(n={c}, {hy:.0f}% Human Yes)" for l, c, hy in zip(langs, counts, human_yes_pct)])
    axes[1].set_ylim(0, 114)
    axes[1].set_ylabel("Exact Match with Agreed Human Labels (%)")
    axes[1].set_title("Automated Agreement by Language Subset", fontsize=10, fontweight="bold", pad=8)
    axes[1].grid(axis="y", linestyle="--", alpha=0.3)
    axes[1].legend(loc="lower right", fontsize=8.5)

    fig.suptitle("Blind Dual-Rater Human Evaluation — Inter-Rater Reliability & Language Breakdown", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_human_vs_ai_grid(
    report: dict[str, Any],
    cos95_cm: dict[str, Any],
    out_png: pathlib.Path,
) -> None:
    """Plot 2x2 grid of Human vs. AI Judge (Rater A, Rater B, Agreed) and Calibrated Cosine."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(11.2, 8.8))

    specs = [
        (axes[0, 0], report["rater_a_vs_judge"], "Rater A vs. Independent LLM Judge", "Blues"),
        (axes[0, 1], report["rater_b_vs_judge"], "Rater B vs. Independent LLM Judge", "Blues"),
        (axes[1, 0], report["consensus_vs_judge"], "Agreed Human Labels vs. Independent LLM Judge", "Purples"),
        (axes[1, 1], cos95_cm, "Agreed Human Labels vs. Calibrated Cosine ≥ 0.95", "Teals" if False else "YlGn"),
    ]
    for ax, cm, title, cmap in specs:
        mat = np.array([[cm["tp"], cm["fn"]], [cm["fp"], cm["tn"]]], dtype=float)
        _draw_binary_cm(
            ax,
            mat,
            [["TP", "FN"], ["FP", "TN"]],
            ["Pred: Kept", "Pred: Lost"],
            ["Human: Kept", "Human: Lost"],
            (
                f"{title}\n"
                f"Acc={cm['accuracy']*100:.1f}% | Prec={cm['precision']*100:.1f}% | "
                f"Rec={cm['recall']*100:.1f}% | F1={cm['f1']*100:.1f}% | κ={cm['cohens_kappa']:.3f}"
            ),
            cmap=cmap,
        )

    fig.suptitle(
        f"Human vs. Automated Evaluator Confusion Matrices (N={report['n_pairs']}; 0 Rater Disagreements)",
        fontsize=12.5,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_threshold_sensitivity_and_distribution(
    pids: list[str],
    y_human: list[bool],
    key_map: dict[str, dict[str, Any]],
    out_png: pathlib.Path,
) -> None:
    """Plot error-cost sensitivity across FP:FN ratios and cosine distributions by human label."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cos_scores = [key_map[p]["cosine_sim"] for p in pids]

    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.9))

    # Panel A: Weighted Cost Curves across multiple Psychology FP:FN cost assumptions
    cost_specs = [
        ("1:1 (Equal Cost)", 1.0, 1.0, "#64748b", ":"),
        ("2:1 (Default Psychology)", 2.0, 1.0, "#0072B2", "-"),
        ("3:1 (High Clinical Safety)", 3.0, 1.0, "#D55E00", "--"),
        ("5:1 (Strict Clinical Safety)", 5.0, 1.0, "#b91c1c", "-."),
    ]
    for label, fpw, fnw, color, ls in cost_specs:
        sw = threshold.sweep_thresholds(y_human, cos_scores, 0.60, 0.95, 0.01, fp_weight=fpw, fn_weight=fnw)
        best = threshold.select_best_threshold(sw)
        thrs = [r["threshold"] for r in sw]
        # Normalize cost by (fpw + fnw) so all curves are readable on the same axis
        norm_cost = [r["weighted_cost"] / (fpw + fnw) for r in sw]
        axes[0].plot(thrs, norm_cost, color=color, linestyle=ls, linewidth=2.1, label=f"{label} → opt={best['threshold']:.2f}")

    axes[0].axvline(0.85, color="#94a3b8", linestyle=":", linewidth=1.4, label="Classroom baseline (0.85)")
    axes[0].axvline(0.95, color="#009E73", linestyle="--", linewidth=1.8, label="Calibrated optimum (0.95)")
    axes[0].set_xlabel("Cosine Similarity Threshold")
    axes[0].set_ylabel("Normalized Weighted Error Cost\n(w_FP·FP + w_FN·FN) / (w_FP + w_FN)")
    axes[0].set_title("Error-Cost Sensitivity Across FP:FN Weightings (N=48)", fontsize=10, fontweight="bold")
    axes[0].grid(True, linestyle="--", alpha=0.3)
    axes[0].legend(loc="upper right", fontsize=8.2)

    # Panel B: Strip / dot distribution of Cosine scores for Human=Yes vs Human=No
    rng = np.random.default_rng(42)
    yes_pts = [(p, key_map[p]["cosine_sim"], key_map[p]["text"]) for p, h in zip(pids, y_human) if h]
    no_pts = [(p, key_map[p]["cosine_sim"], key_map[p]["text"]) for p, h in zip(pids, y_human) if not h]

    y_yes = 1.0 + rng.uniform(-0.14, 0.14, size=len(yes_pts))
    y_no = 0.0 + rng.uniform(-0.14, 0.14, size=len(no_pts))

    axes[1].scatter([c for _, c, _ in no_pts], y_no, color="#D55E00", alpha=0.82, s=48, edgecolors="#7c2d12", linewidths=0.6, label=f"Human: No / Lost (n={len(no_pts)})")
    axes[1].scatter([c for _, c, _ in yes_pts], y_yes, color="#009E73", alpha=0.88, s=52, edgecolors="#064e3b", linewidths=0.6, label=f"Human: Yes / Kept (n={len(yes_pts)})")

    axes[1].axvline(0.85, color="#64748b", linestyle=":", linewidth=1.5, label="Baseline τ = 0.85 (15 FP, 0 FN)")
    axes[1].axvline(0.95, color="#0072B2", linestyle="--", linewidth=1.8, label="Calibrated τ = 0.95 (3 FP, 3 FN)")

    # Annotate key boundary failures (3 FPs >= 0.95 and 3 t3 FNs < 0.95)
    axes[1].annotate("P43 (0.992)\nnegation flip", xy=(0.9919, 0.0), xytext=(0.74, 0.34),
                     arrowprops=dict(arrowstyle="->", color="#991b1b", lw=1.0), fontsize=8, color="#991b1b", fontweight="bold")
    axes[1].annotate("P18 (0.977, HE)\nP37 (0.959, name)", xy=(0.968, -0.05), xytext=(0.56, -0.35),
                     arrowprops=dict(arrowstyle="->", color="#991b1b", lw=1.0), fontsize=8, color="#991b1b")
    axes[1].annotate("3 t3 idiom FNs\n(0.887–0.921)", xy=(0.90, 1.0), xytext=(0.54, 1.22),
                     arrowprops=dict(arrowstyle="->", color="#065f46", lw=1.0), fontsize=8, color="#065f46")

    axes[1].set_yticks([0, 1])
    axes[1].set_yticklabels(["Human:\nLost (No)", "Human:\nKept (Yes)"], fontsize=9.5)
    axes[1].set_ylim(-0.52, 1.52)
    axes[1].set_xlim(0.0, 1.04)
    axes[1].set_xlabel("Multilingual Cosine Similarity (MiniLM-L12-v2)")
    axes[1].set_title("Cosine Separation & Residual Clinical Boundary Errors", fontsize=10, fontweight="bold")
    axes[1].grid(axis="x", linestyle="--", alpha=0.3)
    axes[1].legend(loc="center left", bbox_to_anchor=(0.01, 0.52), fontsize=8.0, framealpha=0.95)

    fig.suptitle("Cosine Threshold Calibration — Error-Cost Sensitivity & Class Overlap (In-Sample, N=48)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    root = pathlib.Path(".")
    ra_path = root / "results/human_rater_A.csv"
    rb_path = root / "results/human_rater_B.csv"
    key_path = root / "results/human_eval_key.csv"

    ratings_a = agreement.load_rater_sheet(ra_path, "Rater A")
    ratings_b = agreement.load_rater_sheet(rb_path, "Rater B")
    key_map = agreement.load_eval_key(key_path)
    pids, y_human = agreement.resolve_consensus(ratings_a, ratings_b, mode="agreed_only")

    report = agreement.evaluate_agreement(ra_path, rb_path, key_path, cosine_threshold=0.85, consensus_mode="agreed_only")
    cos95_preds = [key_map[p]["cosine_sim"] >= 0.95 for p in pids]
    cos95_cm = agreement.confusion_metrics(y_human, cos95_preds)

    plot_human_inter_rater(report, ratings_a, key_map, root / "results/human_inter_rater_confusion.png")
    plot_human_vs_ai_grid(report, cos95_cm, root / "results/human_vs_ai_confusion.png")
    plot_threshold_sensitivity_and_distribution(pids, y_human, key_map, root / "results/threshold_sensitivity.png")
    print("Generated results/human_inter_rater_confusion.png, results/human_vs_ai_confusion.png, results/threshold_sensitivity.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
