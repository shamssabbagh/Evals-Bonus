"""Publication-quality visualization suite for Evals-Bonus Version A (Classroom & Bonus).

Generates high-resolution (300 DPI) Matplotlib PNG figures in `results/figures/` plus
the canonical `results/noise-A.png` sensitivity plot from verified CSV/JSONL outputs.
Zero LLM inference calls; purely deterministic offline analysis.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Colorblind-safe Okabe-Ito publication palette
PALETTE = {
    "cosine": "#0072B2",      # Deep blue
    "lev": "#E69F00",         # Orange
    "judge": "#009E73",       # Bluish green
    "kept": "#009E73",        # Green (meaning preserved)
    "broken": "#D55E00",      # Vermilion (meaning lost)
    "refusal": "#CC79A7",     # Reddish purple (translation refusal)
    "char": "#0072B2",        # Blue
    "word": "#D55E00",        # Vermilion
    "none": "#4D4D4D",        # Charcoal
    "en": "#0072B2",          # English
    "he": "#D55E00",          # Hebrew
    "he_noref": "#CC79A7",    # Hebrew excluding refusals
    "input_tok": "#56B4E9",   # Sky blue
    "output_tok": "#0072B2",  # Deep blue
    "names": "#0072B2",
    "numbers": "#009E73",
    "negation": "#E69F00",
    "no_inv": "#CC79A7",
}

REFUSAL_PATTERNS = (
    "cannot provide an accurate translation",
    "cannot translate",
    "cannot be reliably translated",
    "translation impossible",
    "unable to translate",
)


def configure_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.size": 10,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
        "legend.frameon": True,
        "legend.framealpha": 0.92,
        "legend.fontsize": 9,
    })


def detect_refusal_run_ids(jsonl_path: pathlib.Path) -> set[str]:
    """Identify completed runs where Step 1 refused to translate corrupted input."""
    refusals: set[str] = set()
    if not jsonl_path.is_file():
        return refusals
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("status") != "completed":
            continue
        steps = rec.get("intermediate_translations") or []
        if steps:
            s1 = str(steps[0].get("output", "")).lower()
            if any(p in s1 for p in REFUSAL_PATTERNS):
                refusals.add(str(rec["run_id"]))
    return refusals


def load_dataset(csv_path: pathlib.Path, jsonl_path: pathlib.Path | None = None) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    for col in ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented"):
        df[col] = df[col].astype(str).str.lower() == "true"
    df["level_pct"] = (df["level"].astype(float) * 100).round().astype(int)
    df["judge_norm"] = df["judge_score"].astype(float) / 5.0
    df["total_tokens"] = df["input_tokens"].astype(float) + df["output_tokens"].astype(float)
    df["cond_label"] = df.apply(
        lambda r: "none 0%" if r["noise"] == "none" else f"{r['noise']} {r['level_pct']}%", axis=1
    )
    refusals = detect_refusal_run_ids(jsonl_path) if jsonl_path else set()
    df["is_refusal"] = df["run_id"].isin(refusals)
    return df


def _series_by_level(df: pd.DataFrame, noise_type: str, levels: Iterable[int], col: str):
    means, sds, ns = [], [], []
    for lvl in levels:
        sub = df[df["noise"] == "none"] if lvl == 0 else df[(df["noise"] == noise_type) & (df["level_pct"] == lvl)]
        vals = sub[col].astype(float)
        means.append(float(vals.mean()) if len(vals) else np.nan)
        sds.append(float(vals.std(ddof=1)) if len(vals) > 1 else 0.0)
        ns.append(len(vals))
    return np.array(means), np.array(sds), ns


def plot_fig01_noise_sensitivity(df: pd.DataFrame, out_path: pathlib.Path, title_prefix: str, levels: list[int]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0), sharey=True)
    n_per_pt = len(df[df["noise"] == "none"])
    for ax, ntype, panel_title in zip(axes, ("char", "word"), ("Character Noise", "Word Noise")):
        for col, label, color, marker in (
            ("cosine_sim", "Cosine similarity", PALETTE["cosine"], "o"),
            ("levenshtein_sim", "Levenshtein similarity", PALETTE["lev"], "s"),
            ("judge_norm", "Judge score / 5", PALETTE["judge"], "^"),
        ):
            m, sd, _ = _series_by_level(df, ntype, levels, col)
            ax.errorbar(
                levels, m, yerr=sd, label=label, color=color, marker=marker,
                linewidth=2.1, markersize=6, capsize=4, capthick=1.2, alpha=0.92,
            )
        if ntype == "char" and df["is_refusal"].any() and 50 in levels:
            m_nr, _, _ = _series_by_level(df[~df["is_refusal"]], "char", levels, "cosine_sim")
            ax.plot(
                levels, m_nr, linestyle=":", color=PALETTE["refusal"], marker="D",
                markersize=5, linewidth=1.8, label="Cosine (excl. 3 HE refusals)",
            )
        ax.set_title(f"{panel_title} (n={n_per_pt}/level)")
        ax.set_xlabel("Noise Level (%)")
        ax.set_xticks(levels)
        ax.set_ylim(-0.05, 1.08)
        ax.legend(loc="lower left")
    axes[0].set_ylabel("Score (0–1 scale, Mean ± SD)")
    fig.suptitle(f"{title_prefix} — Translation Loop Sensitivity by Noise Type & Level (N={len(df)})", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig02_four_panel_metrics(df: pd.DataFrame, out_path: pathlib.Path) -> None:
    levels = [0, 10, 20, 30, 40, 50]
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.6), sharex=True)
    panels = [
        (axes[0, 0], "cosine_sim", "Mean Cosine Similarity (± SD)", "Cosine Similarity", (-0.05, 1.08), False),
        (axes[0, 1], "levenshtein_sim", "Mean Levenshtein Similarity (± SD)", "Levenshtein Similarity", (0.0, 1.05), False),
        (axes[1, 0], "judge_score", "Mean LLM Judge Score (1–5, ± SD)", "Judge Score (1–5)", (0.5, 5.2), False),
        (axes[1, 1], "meaning_preserved", "Meaning Preservation Rate (%)", "Meaning Preserved (%)", (-4, 108), True),
    ]
    for ax, col, title, ylabel, ylim, is_pct in panels:
        for ntype, label, color, marker in (
            ("char", "Character noise (n=18/lvl)", PALETTE["char"], "o"),
            ("word", "Word noise (n=18/lvl)", PALETTE["word"], "s"),
        ):
            m, sd, _ = _series_by_level(df, ntype, levels, col)
            if is_pct:
                ax.plot(levels, m * 100.0, label=label, color=color, marker=marker, linewidth=2.2, markersize=6.5)
                for x, y in zip(levels, m * 100.0):
                    offset = 4.0 if ntype == "char" else -7.5
                    if x == 0 and ntype == "word":
                        continue
                    ax.annotate(f"{y:.0f}%", (x, y), xytext=(0, offset), textcoords="offset points", ha="center", fontsize=8, color=color)
            else:
                ax.errorbar(levels, m, yerr=sd, label=label, color=color, marker=marker, linewidth=2.1, markersize=6, capsize=4)
        if col == "cosine_sim":
            m_nr, sd_nr, _ = _series_by_level(df[~df["is_refusal"]], "char", levels, col)
            ax.plot(levels, m_nr, linestyle=":", color=PALETTE["refusal"], marker="D", markersize=5, linewidth=1.8, label="Char noise (excl. 3 HE refusals, n=15 at 50%)")
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.set_ylim(*ylim)
        ax.set_xticks(levels)
        ax.legend(loc="best")
    axes[1, 0].set_xlabel("Noise Level (%)")
    axes[1, 1].set_xlabel("Noise Level (%)")
    fig.suptitle("Version A Bonus Grid (N=198; 6 Texts × 11 Conditions × 3 Seeds): Core Evaluation Metrics", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig03_classroom_vs_bonus(df_bonus: pd.DataFrame, df_class: pd.DataFrame, out_path: pathlib.Path) -> None:
    conds = ["none 0%", "char 20%", "char 40%", "word 20%", "word 40%"]
    x = np.arange(len(conds))
    w = 0.36
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.0))
    for ax, col, ylabel, ylim, title in (
        (axes[0], "cosine_sim", "Mean Cosine Similarity (± SD)", (0, 1.12), "Cosine Similarity: Classroom (n=4/cond) vs. Bonus (n=18/cond)"),
        (axes[1], "judge_score", "Mean Judge Score (1–5, ± SD)", (0, 5.3), "Judge Score: Classroom (n=4/cond) vs. Bonus (n=18/cond)"),
    ):
        c_m = [df_class[df_class["cond_label"] == c][col].mean() for c in conds]
        c_sd = [df_class[df_class["cond_label"] == c][col].std(ddof=1) for c in conds]
        b_m = [df_bonus[df_bonus["cond_label"] == c][col].mean() for c in conds]
        b_sd = [df_bonus[df_bonus["cond_label"] == c][col].std(ddof=1) for c in conds]
        ax.bar(x - w / 2, c_m, w, yerr=c_sd, capsize=4, label="Classroom (N=20, t1–t4, s42)", color=PALETTE["input_tok"], edgecolor="#222", linewidth=0.6)
        ax.bar(x + w / 2, b_m, w, yerr=b_sd, capsize=4, label="Bonus (N=198, t1–t6, s42–44)", color=PALETTE["cosine"], edgecolor="#222", linewidth=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels(conds)
        ax.set_ylabel(ylabel)
        ax.set_ylim(*ylim)
        ax.set_title(title)
        ax.legend(loc="upper right")
    fig.suptitle("Classroom Baseline vs. Full Bonus Grid on Shared Conditions (Version A)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig04_tokens_and_time(df: pd.DataFrame, out_path: pathlib.Path) -> None:
    order = ["none 0%"] + [f"char {l}%" for l in (10, 20, 30, 40, 50)] + [f"word {l}%" for l in (10, 20, 30, 40, 50)]
    x = np.arange(len(order))
    colors = [PALETTE["none"]] + [PALETTE["char"]] * 5 + [PALETTE["word"]] * 5

    tok_m = [df[df["cond_label"] == c]["total_tokens"].mean() / 1000.0 for c in order]
    tok_sd = [df[df["cond_label"] == c]["total_tokens"].std(ddof=1) / 1000.0 for c in order]
    sec_m = [df[df["cond_label"] == c]["seconds"].mean() for c in order]
    sec_sd = [df[df["cond_label"] == c]["seconds"].std(ddof=1) for c in order]

    fig, axes = plt.subplots(2, 1, figsize=(12.2, 7.6), sharex=True)
    axes[0].bar(x, tok_m, yerr=tok_sd, capsize=3.5, color=colors, alpha=0.88, edgecolor="#222", linewidth=0.5)
    axes[0].set_ylabel("Total Tokens / Loop (Thousands, Mean ± SD)")
    axes[0].set_title("Token Consumption by Noise Condition (n=18/condition; 4 isolated calls/loop)")
    for xi, ym, ys in zip(x, tok_m, tok_sd):
        axes[0].text(xi, ym + ys + 0.8, f"{ym:.1f}k", ha="center", va="bottom", fontsize=8)
    axes[0].set_ylim(0, max(m + s for m, s in zip(tok_m, tok_sd)) + 6.0)

    axes[1].bar(x, sec_m, yerr=sec_sd, capsize=3.5, color=colors, alpha=0.88, edgecolor="#222", linewidth=0.5)
    axes[1].set_ylabel("Loop Wall Time (Seconds, Mean ± SD)")
    axes[1].set_title("Per-Loop Execution Time by Noise Condition (n=18/condition)")
    for xi, ym, ys in zip(x, sec_m, sec_sd):
        axes[1].text(xi, ym + ys + 2.5, f"{ym:.1f}s", ha="center", va="bottom", fontsize=8)
    axes[1].set_ylim(0, max(m + s for m, s in zip(sec_m, sec_sd)) + 16.0)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(order, rotation=25, ha="right")
    axes[1].set_xlabel("Noise Condition")

    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor=PALETTE["none"], label="Baseline (none 0%)"),
        Patch(facecolor=PALETTE["char"], label="Character noise (10%–50%)"),
        Patch(facecolor=PALETTE["word"], label="Word noise (10%–50%)"),
    ]
    axes[0].legend(handles=legend_handles, loc="upper right")
    fig.suptitle("Version A Operational Telemetry Across All 11 Conditions (N=198; Total 5,990,909 Tokens)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig05_cosine_vs_judge(df: pd.DataFrame, out_path: pathlib.Path) -> None:
    rng = np.random.default_rng(42)
    jitter = rng.uniform(-0.16, 0.16, size=len(df))

    kept = df[df["meaning_preserved"]]
    broken = df[(~df["meaning_preserved"]) & (~df["is_refusal"])]
    refusals = df[df["is_refusal"]]
    high_cos_fp = broken[broken["cosine_sim"] >= 0.85]

    fig, ax = plt.subplots(figsize=(10.4, 5.8))
    ax.axhspan(0.85, 1.05, xmin=0.0, xmax=1.0, color="#FFF3CD", alpha=0.35, zorder=0)
    ax.axhline(0.85, color="#333333", linestyle="--", linewidth=1.4, label="Cosine threshold = 0.85")

    ax.scatter(
        kept["judge_score"] + jitter[kept.index], kept["cosine_sim"],
        color=PALETTE["kept"], marker="o", s=48, alpha=0.82, edgecolors="#111", linewidths=0.4,
        label=f"Meaning preserved = True (n={len(kept)})",
    )
    ax.scatter(
        broken["judge_score"] + jitter[broken.index], broken["cosine_sim"],
        color=PALETTE["broken"], marker="X", s=56, alpha=0.82, edgecolors="#111", linewidths=0.4,
        label=f"Meaning preserved = False (n={len(broken)}; {len(high_cos_fp)} with cos ≥ 0.85)",
    )
    ax.scatter(
        refusals["judge_score"] + jitter[refusals.index], refusals["cosine_sim"],
        color=PALETTE["refusal"], marker="D", s=78, alpha=0.95, edgecolors="#111", linewidths=0.7,
        label=f"Translation refusal (t6 char 50%, n={len(refusals)})",
    )

    ax.annotate(
        f"27 high-cosine failures\n(cosine ≥ 0.85, judge=False)\nNames/negations/facts broken",
        xy=(2.0, 0.92), xytext=(0.65, 0.94),
        fontsize=8.8, fontweight="bold", color="#8A2C00",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFF8E1", edgecolor=PALETTE["broken"], alpha=0.95),
        arrowprops=dict(arrowstyle="->", color=PALETTE["broken"], lw=1.2),
    )
    ax.annotate(
        "3 Hebrew char 50% refusals\n(cos = -0.002 to 0.127)",
        xy=(1.05, 0.06), xytext=(1.75, 0.09),
        fontsize=8.6, fontweight="bold", color="#6A1B4D",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FCE4EC", edgecolor=PALETTE["refusal"], alpha=0.95),
        arrowprops=dict(arrowstyle="->", color=PALETTE["refusal"], lw=1.2),
    )

    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xlim(0.45, 5.45)
    ax.set_ylim(-0.08, 1.06)
    ax.set_xlabel("Independent LLM Judge Score (1–5; horizontal jitter for visibility)")
    ax.set_ylabel("Multilingual Cosine Similarity")
    ax.set_title("Metric Divergence: Cosine Similarity vs. Independent Judge Decisions (N=198)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig06_results_by_text(df: pd.DataFrame, out_path: pathlib.Path) -> None:
    texts = ["t1", "t2", "t3", "t4", "t5", "t6"]
    labels = [
        "t1\nAbstract\n(EN)",
        "t2\nNews\n(EN)",
        "t3\nIdioms\n(EN)",
        "t4\nFactual\n(EN)",
        "t5\nClinical\n(EN)",
        "t6\nEmotion\n(HE)",
    ]
    x = np.arange(len(texts))
    w = 0.21

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    for offset, col, label, color in (
        (-1.5 * w, "cosine_sim", "Cosine sim", PALETTE["cosine"]),
        (-0.5 * w, "levenshtein_sim", "Levenshtein sim", PALETTE["lev"]),
        (0.5 * w, "judge_norm", "Judge / 5", PALETTE["judge"]),
        (1.5 * w, "meaning_preserved", "Meaning kept rate", PALETTE["refusal"]),
    ):
        means = [df[df["text"] == t][col].astype(float).mean() for t in texts]
        sds = [df[df["text"] == t][col].astype(float).std(ddof=1) if col != "meaning_preserved" else 0.0 for t in texts]
        yerr = sds if col != "meaning_preserved" else None
        axes[0].bar(x + offset, means, w, yerr=yerr, capsize=2.5, label=label, color=color, alpha=0.88, edgecolor="#222", linewidth=0.4)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_ylim(0, 1.15)
    axes[0].set_ylabel("Score / Proportion (0–1)")
    axes[0].set_title("Mean Metrics by Text (n=33/text across all 11 conditions)")
    axes[0].legend(loc="upper right", ncol=2)

    for offset, col, label, color in (
        (-w, "names_ok", "Names OK", PALETTE["names"]),
        (0.0, "numbers_ok", "Numbers/Dates OK", PALETTE["numbers"]),
        (w, "negation_ok", "Negations OK", PALETTE["negation"]),
    ):
        pcts = [df[df["text"] == t][col].mean() * 100.0 for t in texts]
        axes[1].bar(x + offset, pcts, w, label=label, color=color, alpha=0.88, edgecolor="#222", linewidth=0.4)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_ylim(0, 112)
    axes[1].set_ylabel("Preservation Rate (%)")
    axes[1].set_title("Judge Rubric Fact Preservation by Text (n=33/text)")
    axes[1].legend(loc="upper right")

    fig.suptitle("Version A Performance Breakdown by Individual Psychology Text (N=198)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig07_english_vs_hebrew(df: pd.DataFrame, out_path: pathlib.Path) -> None:
    levels = [0, 10, 20, 30, 40, 50]
    df_en = df[df["language"] == "English"]
    df_he = df[df["language"] == "Hebrew"]
    df_he_nr = df_he[~df_he["is_refusal"]]

    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.2), sharey=True)
    for ax, ntype, title in zip(axes, ("char", "word"), ("Character Noise", "Word Noise")):
        en_m, en_sd, _ = _series_by_level(df_en, ntype, levels, "cosine_sim")
        he_m, he_sd, _ = _series_by_level(df_he, ntype, levels, "cosine_sim")
        ax.errorbar(levels, en_m, yerr=en_sd, color=PALETTE["en"], marker="o", linewidth=2.1, capsize=4, label="English t1–t5 (EN→FR→HE→EN, n=15/lvl)")
        ax.errorbar(levels, he_m, yerr=he_sd, color=PALETTE["he"], marker="s", linewidth=2.1, capsize=4, label="Hebrew t6 (HE→EN→FR→HE, n=3/lvl)")
        if ntype == "char":
            he_nr_lvls = [0, 10, 20, 30, 40]
            he_nr_m, _, _ = _series_by_level(df_he_nr, "char", he_nr_lvls, "cosine_sim")
            ax.plot(he_nr_lvls, he_nr_m, linestyle=":", color=PALETTE["he_noref"], marker="D", markersize=5, label="Hebrew t6 non-refusal trend (0–40%)")
            ax.annotate(
                "3/3 refusals at 50%\n(cos = 0.060)",
                xy=(50, he_m[-1]), xytext=(26, 0.16),
                fontsize=8.5, fontweight="bold", color=PALETTE["he"],
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFF3E0", edgecolor=PALETTE["he"]),
                arrowprops=dict(arrowstyle="->", color=PALETTE["he"], lw=1.2),
            )
        ax.set_title(title)
        ax.set_xlabel("Noise Level (%)")
        ax.set_xticks(levels)
        ax.set_ylim(-0.08, 1.08)
        ax.legend(loc="lower left", fontsize=8.5)
    axes[0].set_ylabel("Mean Cosine Similarity (± SD)")
    fig.suptitle(
        "Descriptive Comparison: English Texts (t1–t5, N=165) vs. Single Hebrew Text (t6, N=33)\n"
        "Note: Descriptive only — single Hebrew text cannot be generalized to language-level claims.",
        fontsize=11.5, fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig08_rubric_flags(df: pd.DataFrame, out_path: pathlib.Path) -> None:
    order = ["none 0%"] + [f"char {l}%" for l in (10, 20, 30, 40, 50)] + [f"word {l}%" for l in (10, 20, 30, 40, 50)]
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(12.2, 5.2))
    df_tmp = df.copy()
    df_tmp["no_invented"] = ~df_tmp["invented"]
    for col, label, color, marker in (
        ("names_ok", "Names preserved", PALETTE["names"], "o"),
        ("numbers_ok", "Numbers & dates preserved", PALETTE["numbers"], "s"),
        ("negation_ok", "Negations preserved", PALETTE["negation"], "^"),
        ("no_invented", "No invented claims", PALETTE["no_inv"], "D"),
    ):
        vals = [df_tmp[df_tmp["cond_label"] == c][col].mean() * 100.0 for c in order]
        ax.plot(x, vals, label=label, color=color, marker=marker, linewidth=2.0, markersize=6)
    ax.axvline(5.5, color="#555", linestyle="--", linewidth=1.1, alpha=0.7)
    ax.text(2.8, 104, "← Baseline & Character Noise", ha="center", fontsize=9, color="#333")
    ax.text(8.0, 104, "Word Noise →", ha="center", fontsize=9, color="#333")
    ax.set_xticks(x)
    ax.set_xticklabels(order, rotation=25, ha="right")
    ax.set_ylim(-4, 112)
    ax.set_ylabel("Rubric Check Pass Rate (%, n=18/condition)")
    ax.set_xlabel("Noise Condition")
    ax.set_title("Judge Rubric Sub-Check Preservation Across All 11 Noise Conditions (N=198)")
    ax.legend(loc="lower left", ncol=2)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def generate_all_figures(
    bonus_csv: pathlib.Path,
    classroom_csv: pathlib.Path,
    jsonl_path: pathlib.Path,
    figures_dir: pathlib.Path,
    canonical_noise_png: pathlib.Path | None = None,
) -> list[pathlib.Path]:
    configure_style()
    figures_dir.mkdir(parents=True, exist_ok=True)
    df_bonus = load_dataset(bonus_csv, jsonl_path)
    df_class = load_dataset(classroom_csv, jsonl_path)

    outputs: list[pathlib.Path] = []
    f01 = figures_dir / "fig01_noise_sensitivity_bonus.png"
    plot_fig01_noise_sensitivity(df_bonus, f01, "Version A Bonus Grid", [0, 10, 20, 30, 40, 50])
    outputs.append(f01)
    if canonical_noise_png is not None:
        canonical_noise_png.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f01, canonical_noise_png)

    f01_cls = figures_dir / "fig01b_noise_sensitivity_classroom.png"
    plot_fig01_noise_sensitivity(df_class, f01_cls, "Version A Classroom Grid", [0, 20, 40])
    outputs.append(f01_cls)

    f02 = figures_dir / "fig02_metrics_by_noise_condition.png"
    plot_fig02_four_panel_metrics(df_bonus, f02)
    outputs.append(f02)

    f03 = figures_dir / "fig03_classroom_vs_bonus_summary.png"
    plot_fig03_classroom_vs_bonus(df_bonus, df_class, f03)
    outputs.append(f03)

    f04 = figures_dir / "fig04_tokens_and_time_by_condition.png"
    plot_fig04_tokens_and_time(df_bonus, f04)
    outputs.append(f04)

    f05 = figures_dir / "fig05_cosine_vs_judge_divergence.png"
    plot_fig05_cosine_vs_judge(df_bonus, f05)
    outputs.append(f05)

    f06 = figures_dir / "fig06_results_by_text.png"
    plot_fig06_results_by_text(df_bonus, f06)
    outputs.append(f06)

    f07 = figures_dir / "fig07_english_vs_hebrew_descriptive.png"
    plot_fig07_english_vs_hebrew(df_bonus, f07)
    outputs.append(f07)

    f08 = figures_dir / "fig08_rubric_error_breakdown.png"
    plot_fig08_rubric_flags(df_bonus, f08)
    outputs.append(f08)

    return outputs


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Version A sensitivity & analysis figures.")
    parser.add_argument("--bonus-csv", type=pathlib.Path, default=pathlib.Path("results/A.csv"))
    parser.add_argument("--classroom-csv", type=pathlib.Path, default=pathlib.Path("results/classroom-A.csv"))
    parser.add_argument("--log-file", type=pathlib.Path, default=pathlib.Path("runs/log-A.jsonl"))
    parser.add_argument("--figures-dir", type=pathlib.Path, default=pathlib.Path("results/figures"))
    parser.add_argument("--canonical-png", type=pathlib.Path, default=pathlib.Path("results/noise-A.png"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    outputs = generate_all_figures(
        bonus_csv=args.bonus_csv,
        classroom_csv=args.classroom_csv,
        jsonl_path=args.log_file,
        figures_dir=args.figures_dir,
        canonical_noise_png=args.canonical_png,
    )
    print(json.dumps({"generated_figures": [str(p).replace("\\", "/") for p in outputs], "canonical": str(args.canonical_png).replace("\\", "/")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
