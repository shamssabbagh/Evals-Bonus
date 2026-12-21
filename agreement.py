"""Inter-rater reliability (Cohen's kappa) and Human-vs-AI confusion matrix analysis.

Strictly refuses to run on blank or incomplete human rating sheets — never fabricates
human labels. Designed for Evals-Bonus blind dual-rater evaluation (`human_rater_A.csv`
and `human_rater_B.csv` joined with `human_eval_key.csv`).
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
from typing import Any, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


class IncompleteHumanRatingsError(ValueError):
    """Raised when human rating sheets contain missing or invalid labels."""


def parse_yes_no(value: str | None, pair_id: str, rater_name: str) -> bool:
    raw = (value or "").strip().lower()
    if raw == "yes":
        return True
    if raw == "no":
        return False
    if raw == "":
        raise IncompleteHumanRatingsError(
            f"Missing human rating for {pair_id} in {rater_name}. "
            "Collect genuine human yes/no ratings before running agreement.py."
        )
    raise IncompleteHumanRatingsError(
        f"Invalid rating {value!r} for {pair_id} in {rater_name}; expected 'yes' or 'no'."
    )


def load_rater_sheet(csv_path: pathlib.Path, rater_name: str) -> dict[str, bool]:
    if not csv_path.is_file():
        raise FileNotFoundError(f"Rater sheet not found: {csv_path}")
    ratings: dict[str, bool] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "pair_id" not in reader.fieldnames or "human_kept" not in reader.fieldnames:
            raise ValueError(f"Missing required columns (pair_id, human_kept) in {csv_path}")
        for row in reader:
            pid = (row.get("pair_id") or "").strip()
            if not pid:
                continue
            if pid in ratings:
                raise ValueError(f"Duplicate pair_id {pid} in {csv_path}")
            ratings[pid] = parse_yes_no(row.get("human_kept"), pid, rater_name)
    if not ratings:
        raise IncompleteHumanRatingsError(f"No rows found in {csv_path}")
    return ratings


def load_eval_key(key_path: pathlib.Path) -> dict[str, dict[str, Any]]:
    if not key_path.is_file():
        raise FileNotFoundError(f"Evaluation key not found: {key_path}")
    mapping: dict[str, dict[str, Any]] = {}
    with key_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            pid = (row.get("pair_id") or "").strip()
            if not pid:
                continue
            mapping[pid] = {
                "pair_id": pid,
                "run_id": row["run_id"],
                "text": row["text"],
                "language": row["language"],
                "noise": row["noise"],
                "level": float(row["level"]),
                "seed": int(row["seed"]),
                "cosine_sim": float(row["cosine_sim"]),
                "levenshtein_sim": float(row["levenshtein_sim"]),
                "judge_score": int(row["judge_score"]),
                "meaning_preserved": str(row["meaning_preserved"]).strip().lower() == "true",
            }
    return mapping


def cohens_kappa(labels_a: Sequence[bool], labels_b: Sequence[bool]) -> dict[str, Any]:
    """Compute raw % agreement, expected chance agreement, and Cohen's kappa."""
    if len(labels_a) != len(labels_b) or not labels_a:
        raise ValueError("Label sequences must be non-empty and equal length.")
    n = len(labels_a)
    both_yes = sum(1 for a, b in zip(labels_a, labels_b) if a and b)
    a_yes_b_no = sum(1 for a, b in zip(labels_a, labels_b) if a and not b)
    a_no_b_yes = sum(1 for a, b in zip(labels_a, labels_b) if not a and b)
    both_no = sum(1 for a, b in zip(labels_a, labels_b) if not a and not b)

    p_o = (both_yes + both_no) / n
    p_a_yes = (both_yes + a_yes_b_no) / n
    p_b_yes = (both_yes + a_no_b_yes) / n
    p_e = (p_a_yes * p_b_yes) + ((1.0 - p_a_yes) * (1.0 - p_b_yes))

    if abs(1.0 - p_e) < 1e-12:
        kappa = 1.0 if abs(1.0 - p_o) < 1e-12 else 0.0
    else:
        kappa = (p_o - p_e) / (1.0 - p_e)

    return {
        "n": n,
        "both_yes": both_yes,
        "a_yes_b_no": a_yes_b_no,
        "a_no_b_yes": a_no_b_yes,
        "both_no": both_no,
        "percent_agreement": round(p_o * 100.0, 2),
        "p_o": round(p_o, 6),
        "p_e": round(p_e, 6),
        "cohens_kappa": round(kappa, 6),
        "interpretation": interpret_kappa(kappa),
    }


def interpret_kappa(kappa: float) -> str:
    if kappa < 0.0:
        return "Poor (<0.00)"
    if kappa <= 0.20:
        return "Slight (0.00–0.20)"
    if kappa <= 0.40:
        return "Fair (0.21–0.40)"
    if kappa <= 0.60:
        return "Moderate (0.41–0.60)"
    if kappa <= 0.80:
        return "Substantial (0.61–0.80)"
    return "Almost Perfect (0.81–1.00)"


def confusion_metrics(y_true: Sequence[bool], y_pred: Sequence[bool]) -> dict[str, Any]:
    """Compute binary confusion matrix (Positive = meaning preserved) and summary metrics."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("Truth and prediction sequences must be non-empty and equal length.")
    n = len(y_true)
    tp = sum(1 for t, p in zip(y_true, y_pred) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred) if not t and p)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t and not p)
    tn = sum(1 for t, p in zip(y_true, y_pred) if not t and not p)

    acc = (tp + tn) / n
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    kappa_info = cohens_kappa(y_true, y_pred)

    return {
        "n": n,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "accuracy": round(acc, 6),
        "precision": round(prec, 6),
        "recall": round(rec, 6),
        "specificity": round(spec, 6),
        "f1": round(f1, 6),
        "percent_agreement": kappa_info["percent_agreement"],
        "cohens_kappa": kappa_info["cohens_kappa"],
    }


def resolve_consensus(
    ratings_a: dict[str, bool],
    ratings_b: dict[str, bool],
    mode: str = "strict_and",
) -> tuple[list[str], list[bool]]:
    """Combine dual human ratings into ground truth ('strict_and' or 'agreed_only')."""
    pids = sorted(ratings_a.keys())
    if set(pids) != set(ratings_b.keys()):
        raise ValueError("Rater A and Rater B pair_id sets do not match.")
    if mode == "strict_and":
        return pids, [ratings_a[p] and ratings_b[p] for p in pids]
    if mode == "agreed_only":
        agreed = [p for p in pids if ratings_a[p] == ratings_b[p]]
        if not agreed:
            raise ValueError("No agreed pairs between Rater A and Rater B.")
        return agreed, [ratings_a[p] for p in agreed]
    raise ValueError(f"Unsupported consensus mode: {mode}")


def evaluate_agreement(
    rater_a_path: pathlib.Path,
    rater_b_path: pathlib.Path,
    key_path: pathlib.Path,
    cosine_threshold: float = 0.85,
    consensus_mode: str = "strict_and",
) -> dict[str, Any]:
    ratings_a = load_rater_sheet(rater_a_path, "Rater A")
    ratings_b = load_rater_sheet(rater_b_path, "Rater B")
    key_map = load_eval_key(key_path)

    pids = sorted(ratings_a.keys())
    if set(pids) != set(ratings_b.keys()):
        raise ValueError("Rater A and Rater B pair_id sets do not match.")
    missing_keys = set(pids) - set(key_map.keys())
    if missing_keys:
        raise ValueError(f"pair_id(s) missing from key file: {sorted(missing_keys)}")

    a_vec = [ratings_a[p] for p in pids]
    b_vec = [ratings_b[p] for p in pids]
    judge_vec = [key_map[p]["meaning_preserved"] for p in pids]
    cos_vec = [key_map[p]["cosine_sim"] >= cosine_threshold for p in pids]

    cons_pids, cons_vec = resolve_consensus(ratings_a, ratings_b, mode=consensus_mode)
    cons_judge = [key_map[p]["meaning_preserved"] for p in cons_pids]
    cons_cos = [key_map[p]["cosine_sim"] >= cosine_threshold for p in cons_pids]

    return {
        "n_pairs": len(pids),
        "consensus_mode": consensus_mode,
        "consensus_n": len(cons_pids),
        "cosine_threshold": cosine_threshold,
        "human_inter_rater": cohens_kappa(a_vec, b_vec),
        "rater_a_vs_judge": confusion_metrics(a_vec, judge_vec),
        "rater_b_vs_judge": confusion_metrics(b_vec, judge_vec),
        "consensus_vs_judge": confusion_metrics(cons_vec, cons_judge),
        "consensus_vs_cosine": confusion_metrics(cons_vec, cons_cos),
    }


def plot_confusion_matrices(report: dict[str, Any], out_png: pathlib.Path) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    specs = [
        (axes[0], report["consensus_vs_judge"], "Independent LLM Judge vs. Human Consensus"),
        (axes[1], report["consensus_vs_cosine"], f"Cosine ≥ {report['cosine_threshold']:.2f} vs. Human Consensus"),
    ]
    for ax, cm, title in specs:
        mat = np.array([[cm["tp"], cm["fn"]], [cm["fp"], cm["tn"]]], dtype=float)
        im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=max(1.0, mat.max()))
        labels = [["TP", "FN"], ["FP", "TN"]]
        for i in range(2):
            for j in range(2):
                val = int(mat[i, j])
                color = "white" if val > mat.max() * 0.55 else "#111111"
                ax.text(j, i, f"{labels[i][j]}\n{val}", ha="center", va="center", fontsize=12, fontweight="bold", color=color)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred: Kept", "Pred: Lost"])
        ax.set_yticklabels(["Human: Kept", "Human: Lost"])
        ax.set_title(f"{title}\nAcc={cm['accuracy']*100:.1f}%, Prec={cm['precision']*100:.1f}%, Rec={cm['recall']*100:.1f}%, κ={cm['cohens_kappa']:.3f}", fontsize=10)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle(f"Confusion Matrices vs. Blind Human Consensus (N={report['consensus_n']}, mode={report['consensus_mode']})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def format_markdown(report: dict[str, Any]) -> str:
    hr = report["human_inter_rater"]
    cj = report["consensus_vs_judge"]
    cc = report["consensus_vs_cosine"]
    lines = [
        "# Human Inter-Rater Reliability & Automated Evaluator Agreement",
        "",
        f"- **Evaluated Pairs:** `N = {report['n_pairs']}` | **Consensus Mode:** `{report['consensus_mode']}` (`n = {report['consensus_n']}`)",
        f"- **Human Inter-Rater Agreement (Rater A vs. Rater B):** **`{hr['percent_agreement']:.2f}%`** | **Cohen's $\\kappa$ = `{hr['cohens_kappa']:.4f}`** ({hr['interpretation']})",
        f"  - Contingency: Both Yes = `{hr['both_yes']}`, A Yes / B No = `{hr['a_yes_b_no']}`, A No / B Yes = `{hr['a_no_b_yes']}`, Both No = `{hr['both_no']}`",
        "",
        "## Confusion Matrices vs. Human Consensus (Positive = Meaning Preserved)",
        "",
        "| Evaluator | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | Cohen's $\\kappa$ |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        f"| Independent LLM Judge | {cj['tp']} | {cj['fp']} | {cj['fn']} | {cj['tn']} | {cj['accuracy']*100:.1f}% | {cj['precision']*100:.1f}% | {cj['recall']*100:.1f}% | {cj['f1']*100:.1f}% | {cj['cohens_kappa']:.4f} |",
        f"| Cosine $\\ge {report['cosine_threshold']:.2f}$ | {cc['tp']} | {cc['fp']} | {cc['fn']} | {cc['tn']} | {cc['accuracy']*100:.1f}% | {cc['precision']*100:.1f}% | {cc['recall']*100:.1f}% | {cc['f1']*100:.1f}% | {cc['cohens_kappa']:.4f} |",
    ]
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute human inter-rater agreement and confusion matrices.")
    parser.add_argument("--rater-a", type=pathlib.Path, default=pathlib.Path("results/human_rater_A.csv"))
    parser.add_argument("--rater-b", type=pathlib.Path, default=pathlib.Path("results/human_rater_B.csv"))
    parser.add_argument("--key", type=pathlib.Path, default=pathlib.Path("results/human_eval_key.csv"))
    parser.add_argument("--cosine-threshold", type=float, default=0.85)
    parser.add_argument("--consensus-mode", choices=("strict_and", "agreed_only"), default="strict_and")
    parser.add_argument("--out-md", type=pathlib.Path, default=None)
    parser.add_argument("--out-png", type=pathlib.Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = evaluate_agreement(
            rater_a_path=args.rater_a,
            rater_b_path=args.rater_b,
            key_path=args.key,
            cosine_threshold=args.cosine_threshold,
            consensus_mode=args.consensus_mode,
        )
    except (IncompleteHumanRatingsError, FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(format_markdown(report), encoding="utf-8")
    if args.out_png is not None:
        plot_confusion_matrices(report, args.out_png)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
