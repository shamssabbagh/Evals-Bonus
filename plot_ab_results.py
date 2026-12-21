"""Generate high-resolution (300-DPI) figures for Step 17 A/B Experiments.

Reads ONLY genuine verified CSVs and `results/ab_step17_summary.json`.
"""

from __future__ import annotations

import csv
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RESULTS = pathlib.Path("results")

PALETTE = {
    "a": "#2563EB",       # Blue: Version A / Judge Pro
    "b": "#EA580C",       # Orange: Version B / Judge Flash
    "green": "#15803D",
    "red": "#DC2626",
    "slate": "#334155",
    "muted": "#64748B",
    "bg_light": "#F8FAFC",
}


def _configure_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.7,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def plot_ab1_prompt_comparison(summary: dict) -> pathlib.Path:
    with (RESULTS / "A.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        a_rows = list(csv.DictReader(fh))
    with (RESULTS / "B.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        b_rows = list(csv.DictReader(fh))

    a_map = {(r["text"], r["noise"], f"{float(r['level']):.4f}", str(r["seed"])): r for r in a_rows}
    b_map = {(r["text"], r["noise"], f"{float(r['level']):.4f}", str(r["seed"])): r for r in b_rows}

    fig, axes = plt.subplots(2, 2, figsize=(14.5, 10.2), dpi=300)
    fig.suptitle(
        "A/B Test 1: Translator Prompt Comparison — Version A (Basic) vs. Version B (Structured)\n"
        "Extended Sample (N = 66 paired runs, seed = 42) & Nested Classroom Subset (N = 20)",
        fontsize=13.5,
        fontweight="bold",
        y=0.985,
        color="#0F172A",
    )

    # Panel A: Judge Score across all 11 noise conditions
    ax = axes[0, 0]
    levels_c = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
    a_char = [np.mean([float(a_map[(t, "none" if lv == 0 else "char", f"{lv:.4f}", "42")]["judge_score"]) for t in ("t1", "t2", "t3", "t4", "t5", "t6")]) for lv in levels_c]
    b_char = [np.mean([float(b_map[(t, "none" if lv == 0 else "char", f"{lv:.4f}", "42")]["judge_score"]) for t in ("t1", "t2", "t3", "t4", "t5", "t6")]) for lv in levels_c]
    a_word = [np.mean([float(a_map[(t, "none" if lv == 0 else "word", f"{lv:.4f}", "42")]["judge_score"]) for t in ("t1", "t2", "t3", "t4", "t5", "t6")]) for lv in levels_c]
    b_word = [np.mean([float(b_map[(t, "none" if lv == 0 else "word", f"{lv:.4f}", "42")]["judge_score"]) for t in ("t1", "t2", "t3", "t4", "t5", "t6")]) for lv in levels_c]

    x_pct = [int(lv * 100) for lv in levels_c]
    ax.plot(x_pct, a_char, "-o", color=PALETTE["a"], lw=2.2, ms=6.5, label="Version A — Char Noise")
    ax.plot(x_pct, b_char, "-s", color=PALETTE["b"], lw=2.2, ms=6.5, label="Version B — Char Noise")
    ax.plot(x_pct, a_word, "--^", color="#60A5FA", lw=1.9, ms=6, label="Version A — Word Noise")
    ax.plot(x_pct, b_word, ":v", color="#FB923C", lw=1.9, ms=6, label="Version B — Word Noise")
    ax.set_title("A. Mean Judge Score (1–5) by Noise Type & Level")
    ax.set_xlabel("Input Noise Level (%)")
    ax.set_ylabel("Mean Pro Judge Score (1–5)")
    ax.set_xticks(x_pct)
    ax.set_ylim(0.8, 4.7)
    ax.grid(True, alpha=0.65)
    ax.legend(loc="upper right", fontsize=8.3, frameon=True, framealpha=0.92)
    ax.annotate(
        "Word-noise floor:\nboth A & B = 1.07",
        xy=(30, 1.05),
        xytext=(24, 1.85),
        arrowprops={"arrowstyle": "->", "color": PALETTE["muted"], "lw": 1.1},
        fontsize=8.3,
        color=PALETTE["slate"],
        bbox={"boxstyle": "round,pad=0.3", "fc": "#F1F5F9", "ec": "#CBD5E1"},
    )

    # Panel B: Paired Effect Sizes (Cohen's d_z) and 95% CI on mean(B - A) scaled/annotated
    ax = axes[0, 1]
    m66 = summary["ab1_n66"]["report"]["metrics"]
    m20 = summary["ab1_classroom_n20_nested"]["metrics"]
    metric_order = ["judge_score", "cosine_sim", "levenshtein_sim", "meaning_preserved"]
    labels = ["Judge Score\n(Primary)", "Cosine\nSimilarity", "Levenshtein\nSimilarity", "Meaning\nPreserved"]
    y = np.arange(len(metric_order))
    h = 0.34
    dz_66 = [m66[m]["effect_size_dz"] for m in metric_order]
    dz_20 = [m20[m]["effect_size_dz"] for m in metric_order]
    p_66 = [m66[m]["p_value"] for m in metric_order]
    p_20 = [m20[m]["p_value"] for m in metric_order]

    bars1 = ax.barh(y - h / 2, dz_66, height=h, color=PALETTE["a"], alpha=0.88, label="Extended N = 66")
    bars2 = ax.barh(y + h / 2, dz_20, height=h, color=PALETTE["b"], alpha=0.85, label="Classroom Nested N = 20")
    ax.axvline(0.0, color="#0F172A", lw=1.2)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(-0.35, 0.88)
    ax.set_xlabel("Paired Effect Size (Cohen's $d_z$, B − A)")
    ax.set_title("B. Paired Effect Sizes & One-Sided Permutation p-Values")
    ax.grid(True, axis="x", alpha=0.65)
    ax.legend(loc="center right", bbox_to_anchor=(0.98, 0.36), fontsize=8.5, frameon=True)
    for bar, val, pv in zip(bars1, dz_66, p_66):
        xpos = max(val, 0) + 0.02
        ax.text(xpos, bar.get_y() + bar.get_height() / 2, f"d={val:+.2f} (p={pv:.3f})", va="center", fontsize=8.0, color=PALETTE["a"])
    for bar, val, pv in zip(bars2, dz_20, p_20):
        xpos = max(val, 0) + 0.02
        ax.text(xpos, bar.get_y() + bar.get_height() / 2, f"d={val:+.2f} (p={pv:.3f})", va="center", fontsize=8.0, color="#C2410C")
    ax.text(
        0.98, 0.04,
        "All p >= 0.05: improvement not proven",
        transform=ax.transAxes, ha="right", va="bottom",
        fontsize=8.3, fontweight="bold", color=PALETTE["red"],
        bbox={"boxstyle": "round,pad=0.28", "fc": "#FEF2F2", "ec": "#FECACA"},
    )

    # Panel C: Per-Text Mean Judge Score (t1-t6)
    ax = axes[1, 0]
    texts = ["t1", "t2", "t3", "t4", "t5", "t6"]
    bt = summary["ab1_n66"]["by_text"]
    x_t = np.arange(len(texts))
    w = 0.36
    va_t = [bt[t]["a_judge_mean"] for t in texts]
    vb_t = [bt[t]["b_judge_mean"] for t in texts]
    ax.bar(x_t - w / 2, va_t, width=w, color=PALETTE["a"], alpha=0.9, label="Version A (Basic)")
    ax.bar(x_t + w / 2, vb_t, width=w, color=PALETTE["b"], alpha=0.9, label="Version B (Structured)")
    for i, (a_v, b_v) in enumerate(zip(va_t, vb_t)):
        ax.text(i - w / 2, a_v + 0.05, f"{a_v:.2f}", ha="center", va="bottom", fontsize=8.0, color=PALETTE["a"])
        ax.text(i + w / 2, b_v + 0.05, f"{b_v:.2f}", ha="center", va="bottom", fontsize=8.0, color="#C2410C")
    ax.set_xticks(x_t)
    ax.set_xticklabels(["t1\n(EN)", "t2*\n(EN)", "t3\n(EN)", "t4\n(EN)", "t5\n(EN)", "t6*\n(HE)"])
    ax.set_ylim(0, 3.45)
    ax.set_ylabel("Mean Judge Score (11 conditions)")
    ax.set_title("C. Mean Judge Score by Source Text (t1–t6)")
    ax.grid(True, axis="y", alpha=0.65)
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax.text(
        0.02, 0.96,
        "*t2 & t6 char 50%: Version B refused to invent\n (faithful refusal lowered t2 cosine to 0.14)",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=8.0, color=PALETTE["slate"],
        bbox={"boxstyle": "round,pad=0.28", "fc": "#FFF7ED", "ec": "#FED7AA"},
    )

    # Panel D: Rubric Sub-Check Rates & Compute Trade-off
    ax = axes[1, 1]
    rub = summary["ab1_n66"]["rubric_subchecks"]
    r_keys = ["meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented"]
    r_labels = ["Meaning\nPreserved", "Names\nOK", "Numbers\nOK", "Negation\nOK", "Invented\n(Lower Better)"]
    xr = np.arange(len(r_keys))
    ra_pct = [rub[k]["a_rate"] * 100.0 for k in r_keys]
    rb_pct = [rub[k]["b_rate"] * 100.0 for k in r_keys]
    ax.bar(xr - w / 2, ra_pct, width=w, color=PALETTE["a"], alpha=0.9, label="Version A (Basic)")
    ax.bar(xr + w / 2, rb_pct, width=w, color=PALETTE["b"], alpha=0.9, label="Version B (Structured)")
    for i, (av, bv) in enumerate(zip(ra_pct, rb_pct)):
        ax.text(i - w / 2, av + 1.2, f"{av:.1f}%", ha="center", va="bottom", fontsize=7.8, color=PALETTE["a"])
        ax.text(i + w / 2, bv + 1.2, f"{bv:.1f}%", ha="center", va="bottom", fontsize=7.8, color="#C2410C")
    ax.set_xticks(xr)
    ax.set_xticklabels(r_labels, fontsize=8.8)
    ax.set_ylim(0, 114)
    ax.set_ylabel("Rate Across N = 66 Paired Runs (%)")
    ax.set_title("D. Judge Rubric Sub-Checks & Compute Cost")
    ax.grid(True, axis="y", alpha=0.65)
    ax.legend(loc="upper right", fontsize=8.3, frameon=True)
    ax.text(
        0.02, 0.97,
        "Compute trade-off (N = 66): Version B used +36.8% output\ntokens (1.31M vs 0.96M) & +33.2% time for no proven gain",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=7.9, color=PALETTE["slate"],
        bbox={"boxstyle": "round,pad=0.3", "fc": "#F8FAFC", "ec": "#CBD5E1"},
    )

    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    out_path = RESULTS / "ab1_prompt_comparison.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_ab2_judge_comparison(summary: dict) -> pathlib.Path:
    ab2 = summary["ab2_n48"]
    tel = summary["telemetry_and_quota"]

    fig, axes = plt.subplots(2, 2, figsize=(14.5, 10.2), dpi=300)
    fig.suptitle(
        "A/B Test 2: Judge Model Comparison — Judge Pro vs. Judge Flash on Identical Human-Rated Pairs (N = 48)\n"
        "Statistically Significant Unidirectional Upward Bias in Judge Flash (mean diff = +0.3125, p = 0.0002, Holm p = 0.0006)",
        fontsize=13.0,
        fontweight="bold",
        y=0.985,
        color="#0F172A",
    )

    def _draw_cm(ax, cm: dict, title: str, accent: str) -> None:
        mat = np.array([[cm["tp"], cm["fn"]], [cm["fp"], cm["tn"]]], dtype=float)
        ax.imshow(mat, cmap="Blues", vmin=0, vmax=32, aspect="auto")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Judge: Preserved\n(True)", "Judge: Not Preserved\n(False)"])
        ax.set_yticklabels(["Human: Yes\n(N = 13)", "Human: No\n(N = 35)"])
        labels_cell = [
            [f"TP = {cm['tp']}\n({cm['tp']/48*100:.1f}%)", f"FN = {cm['fn']}\n({cm['fn']/48*100:.1f}%)"],
            [f"FP = {cm['fp']}\n({cm['fp']/48*100:.1f}%)", f"TN = {cm['tn']}\n({cm['tn']/48*100:.1f}%)"],
        ]
        for r in range(2):
            for c in range(2):
                val = mat[r, c]
                txt_color = "white" if val > 18 else "#0F172A"
                if r == 1 and c == 0:
                    txt_color = "#B91C1C" if val <= 18 else "#FEE2E2"
                ax.text(c, r, labels_cell[r][c], ha="center", va="center", fontsize=11.5, fontweight="bold", color=txt_color)
        ax.set_title(title, color=accent)
        ax.set_xlabel(
            f"Acc = {cm['accuracy']*100:.1f}% | Prec = {cm['precision']*100:.1f}% | "
            f"Spec = {cm['specificity']*100:.1f}% | F1 = {cm['f1']:.3f} | κ = {cm['cohens_kappa']:.3f}",
            fontsize=8.8, fontweight="bold", color=PALETTE["slate"],
        )

    _draw_cm(axes[0, 0], ab2["pro_vs_human"], "A. Judge Pro vs. Human Ratings (FP = 6)", "#1D4ED8")
    _draw_cm(axes[0, 1], ab2["flash_vs_human"], "B. Judge Flash vs. Human Ratings (FP = 12, 2× Pro)", "#C2410C")

    # Panel C: 5x5 Inter-Judge Score Shift Heatmap
    ax = axes[1, 0]
    smat = np.array(ab2["score_matrix_pro_rows_flash_cols"], dtype=float)
    im = ax.imshow(smat, cmap="YlOrRd", vmin=0, vmax=16, aspect="auto")
    ax.set_xticks(range(5))
    ax.set_yticks(range(5))
    ax.set_xticklabels(["1", "2", "3", "4", "5"])
    ax.set_yticklabels(["1", "2", "3", "4", "5"])
    ax.set_xlabel("Judge Flash Score (1–5)")
    ax.set_ylabel("Judge Pro Score (1–5)")
    ax.set_title("C. Inter-Judge Score Shift Matrix (15 Higher, 33 Tied, 0 Lower)")
    for r in range(5):
        for c in range(5):
            v = int(smat[r, c])
            if v > 0:
                tc = "white" if v >= 10 else "#0F172A"
                ax.text(c, r, str(v), ha="center", va="center", fontsize=11.5, fontweight="bold", color=tc)
            else:
                ax.text(c, r, "·", ha="center", va="center", fontsize=11, color="#94A3B8")
    # Subtle diagonal reference behind cell labels
    ax.plot([-0.5, 4.5], [-0.5, 4.5], ls="--", color="#0F172A", lw=1.0, alpha=0.32, zorder=2)
    ax.text(
        0.03, 0.05,
        "Zero entries below diagonal:\nFlash NEVER scored lower than Pro!",
        transform=ax.transAxes, ha="left", va="bottom",
        fontsize=8.4, fontweight="bold", color="#991B1B",
        bbox={"boxstyle": "round,pad=0.3", "fc": "#FEF2F2", "ec": "#FECACA"},
    )
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Pair Count")

    # Panel D: Judge Pro vs Judge Flash Human-Alignment Metrics & Efficiency
    ax = axes[1, 1]
    p_cm = ab2["pro_vs_human"]
    f_cm = ab2["flash_vs_human"]
    m_names = ["Accuracy", "Precision", "Specificity", "F1 Score", "Cohen's κ"]
    p_vals = [p_cm["accuracy"], p_cm["precision"], p_cm["specificity"], p_cm["f1"], p_cm["cohens_kappa"]]
    f_vals = [f_cm["accuracy"], f_cm["precision"], f_cm["specificity"], f_cm["f1"], f_cm["cohens_kappa"]]
    xm = np.arange(len(m_names))
    w = 0.36
    ax.bar(xm - w / 2, p_vals, width=w, color=PALETTE["a"], alpha=0.9, label="Judge Pro (gemini-helium-tiered-xhigh)")
    ax.bar(xm + w / 2, f_vals, width=w, color=PALETTE["b"], alpha=0.9, label="Judge Flash (gemini-4-hydrogen-tiered-high)")
    for i, (pv, fv) in enumerate(zip(p_vals, f_vals)):
        ax.text(i - w / 2, pv + 0.015, f"{pv:.3f}", ha="center", va="bottom", fontsize=8.0, color=PALETTE["a"])
        ax.text(i + w / 2, fv + 0.015, f"{fv:.3f}", ha="center", va="bottom", fontsize=8.0, color="#C2410C")
    ax.set_xticks(xm)
    ax.set_xticklabels(m_names)
    ax.set_ylim(0, 1.28)
    ax.set_ylabel("Agreement with Human Ratings (0–1)")
    ax.set_title("D. Human Alignment vs. Speed/Token Trade-Off")
    ax.grid(True, axis="y", alpha=0.65)
    ax.legend(loc="upper right", fontsize=8.0, frameon=True)
    ax.text(
        0.02, 0.97,
        f"Flash saved -52.1% output tokens ({tel['ab2_flash_48']['output_tokens']:,} vs {tel['ab2_pro_48']['output_tokens']:,})\n"
        f"& -37.6% latency ({tel['ab2_flash_48']['mean_seconds_per_pair']:.1f}s vs {tel['ab2_pro_48']['mean_seconds_per_pair']:.1f}s/pair),\n"
        f"but doubled False Positives (6 -> 12).",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=7.6, color=PALETTE["slate"],
        bbox={"boxstyle": "round,pad=0.3", "fc": "#FFFBEB", "ec": "#FDE68A"},
    )

    fig.tight_layout(rect=[0, 0.01, 1, 0.935])
    out_path = RESULTS / "ab2_judge_comparison.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def main() -> int:
    _configure_style()
    summary = json.loads((RESULTS / "ab_step17_summary.json").read_text(encoding="utf-8"))
    p1 = plot_ab1_prompt_comparison(summary)
    p2 = plot_ab2_judge_comparison(summary)
    print(f"Generated: {p1} ({p1.stat().st_size:,} bytes)")
    print(f"Generated: {p2} ({p2.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
