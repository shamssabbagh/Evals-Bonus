"""Paired A/B statistical testing for Evals-Bonus (A/B Test 1 & A/B Test 2).

Implements reproducible paired permutation tests (10,000 random sign flips, seed=0),
paired t-tests, Wilcoxon signed-rank tests, exact McNemar tests for binary metrics,
paired Cohen's d_z effect sizes, non-parametric bootstrap 95% confidence intervals,
and Holm-Bonferroni / Bonferroni multiple-comparison adjustments.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import sys
from typing import Any, Sequence

import numpy as np
from scipy import stats

DEFAULT_KEY_COLS = ("text", "noise", "level", "seed")
DEFAULT_METRICS = ("judge_score", "cosine_sim", "levenshtein_sim", "meaning_preserved")


def _parse_numeric(value: Any, metric: str) -> float:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    raw = str(value).strip().lower()
    if raw in ("true", "yes"):
        return 1.0
    if raw in ("false", "no"):
        return 0.0
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Non-numeric value {value!r} for metric {metric!r}") from exc


def _is_binary_metric(a_vals: np.ndarray, b_vals: np.ndarray) -> bool:
    uniq = set(np.unique(np.concatenate([a_vals, b_vals])).tolist())
    return uniq.issubset({0.0, 1.0})


def _make_pair_key(row: dict[str, str], key_cols: Sequence[str]) -> tuple[str, ...]:
    parts: list[str] = []
    for col in key_cols:
        if col not in row:
            raise ValueError(f"Missing join key column {col!r} in CSV row.")
        val = (row[col] or "").strip()
        if col == "level":
            val = f"{float(val):.4f}"
        parts.append(val)
    return tuple(parts)


def load_paired_datasets(
    csv_a: pathlib.Path,
    csv_b: pathlib.Path,
    key_cols: Sequence[str] = DEFAULT_KEY_COLS,
    *,
    require_all_b_matched: bool = True,
) -> tuple[list[tuple[str, ...]], list[dict[str, str]], list[dict[str, str]], dict[str, int]]:
    """Load and inner-join two experimental CSV files on exact unique pairing keys."""
    if not csv_a.is_file():
        raise FileNotFoundError(f"Baseline CSV (A) not found: {csv_a}")
    if not csv_b.is_file():
        raise FileNotFoundError(f"Comparison CSV (B) not found: {csv_b}")

    def _read_indexed(path: pathlib.Path) -> dict[tuple[str, ...], dict[str, str]]:
        indexed: dict[tuple[str, ...], dict[str, str]] = {}
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                if (row.get("status") or "completed").strip().lower() not in ("completed", ""):
                    continue
                k = _make_pair_key(row, key_cols)
                if k in indexed:
                    raise ValueError(f"Duplicate pair key {k} in {path}")
                indexed[k] = row
        if not indexed:
            raise ValueError(f"No completed rows found in {path}")
        return indexed

    map_a = _read_indexed(csv_a)
    map_b = _read_indexed(csv_b)

    common_keys = sorted(set(map_a.keys()).intersection(map_b.keys()))
    unmatched_b = sorted(set(map_b.keys()) - set(map_a.keys()))
    if require_all_b_matched and unmatched_b:
        raise ValueError(
            f"{len(unmatched_b)} row(s) in {csv_b} have no matching pair key in {csv_a}: {unmatched_b[:5]}"
        )
    if not common_keys:
        raise ValueError(f"Zero matching pair keys between {csv_a} and {csv_b} on {list(key_cols)}")

    rows_a = [map_a[k] for k in common_keys]
    rows_b = [map_b[k] for k in common_keys]
    counts = {
        "n_a_total": len(map_a),
        "n_b_total": len(map_b),
        "n_paired": len(common_keys),
        "n_unmatched_a": len(map_a) - len(common_keys),
        "n_unmatched_b": len(unmatched_b),
    }
    return common_keys, rows_a, rows_b, counts


def paired_permutation_test(
    values_a: Sequence[float],
    values_b: Sequence[float],
    *,
    n_permutations: int = 10_000,
    seed: int = 0,
    alternative: str = "greater",
) -> dict[str, Any]:
    """Run paired sign-flip permutation test plus paired t, Wilcoxon, McNemar, d_z, and bootstrap CI."""
    if alternative not in ("greater", "two-sided", "less"):
        raise ValueError(f"Invalid alternative {alternative!r}; expected 'greater', 'two-sided', or 'less'.")
    a = np.asarray(values_a, dtype=float)
    b = np.asarray(values_b, dtype=float)
    if a.ndim != 1 or b.ndim != 1 or len(a) != len(b) or len(a) == 0:
        raise ValueError("values_a and values_b must be non-empty 1D sequences of equal length.")

    n = len(a)
    diffs = b - a
    obs_diff = float(np.mean(diffs))
    sd_diff = float(np.std(diffs, ddof=1)) if n > 1 else 0.0
    effect_dz = (obs_diff / sd_diff) if sd_diff > 1e-12 else 0.0

    # Paired sign-flip permutation distribution (reproducible RNG)
    rng = np.random.default_rng(seed)
    signs = rng.choice(np.array([-1.0, 1.0]), size=(n_permutations, n))
    perm_means = (signs @ diffs) / n

    eps = 1e-12
    count_greater = int(np.sum(perm_means >= obs_diff - eps))
    count_less = int(np.sum(perm_means <= obs_diff + eps))
    count_two_sided = int(np.sum(np.abs(perm_means) >= abs(obs_diff) - eps))

    # Phipson-Smyth Monte Carlo p-values: (k + 1) / (M + 1)
    p_greater = (count_greater + 1) / (n_permutations + 1)
    p_less = (count_less + 1) / (n_permutations + 1)
    p_two_sided = (count_two_sided + 1) / (n_permutations + 1)

    if alternative == "greater":
        p_primary = p_greater
    elif alternative == "less":
        p_primary = p_less
    else:
        p_primary = p_two_sided

    # Non-parametric bootstrap 95% CI on mean(B - A)
    boot_rng = np.random.default_rng(seed + 10_000)
    boot_idx = boot_rng.integers(0, n, size=(n_permutations, n))
    boot_means = np.mean(diffs[boot_idx], axis=1)
    ci_low, ci_high = np.percentile(boot_means, [2.5, 97.5])

    # Parametric paired t-test (secondary cross-check)
    if n > 1 and sd_diff > 1e-12:
        t_res = stats.ttest_rel(b, a, alternative=alternative)
        t_stat = float(t_res.statistic)
        t_pval = float(t_res.pvalue)
    else:
        t_stat = 0.0
        t_pval = 1.0

    # Non-parametric Wilcoxon signed-rank test (secondary cross-check)
    nonzero_diffs = diffs[np.abs(diffs) > eps]
    if len(nonzero_diffs) >= 1:
        try:
            w_res = stats.wilcoxon(nonzero_diffs, alternative=alternative)
            w_stat = float(w_res.statistic)
            w_pval = float(w_res.pvalue)
        except ValueError:
            w_stat, w_pval = None, None
    else:
        w_stat, w_pval = None, 1.0

    # Exact McNemar test when metric is binary (0/1)
    mcnemar_info: dict[str, Any] | None = None
    if _is_binary_metric(a, b):
        b_only = int(np.sum((a == 0.0) & (b == 1.0)))  # A failed, B succeeded
        a_only = int(np.sum((a == 1.0) & (b == 0.0)))  # A succeeded, B failed
        disc = b_only + a_only
        if disc == 0:
            mc_p = 1.0
        else:
            mc_p = float(stats.binomtest(b_only, disc, p=0.5, alternative=alternative).pvalue)
        mcnemar_info = {
            "b_improved_over_a": b_only,
            "a_better_than_b": a_only,
            "discordant_pairs": disc,
            "exact_mcnemar_p": round(mc_p, 6),
        }

    return {
        "n_pairs": n,
        "alternative": alternative,
        "n_permutations": n_permutations,
        "seed": seed,
        "mean_a": round(float(np.mean(a)), 6),
        "sd_a": round(float(np.std(a, ddof=1)) if n > 1 else 0.0, 6),
        "mean_b": round(float(np.mean(b)), 6),
        "sd_b": round(float(np.std(b, ddof=1)) if n > 1 else 0.0, 6),
        "mean_diff": round(obs_diff, 6),
        "sd_diff": round(sd_diff, 6),
        "effect_size_dz": round(effect_dz, 6),
        "ci95_low": round(float(ci_low), 6),
        "ci95_high": round(float(ci_high), 6),
        "n_improved": int(np.sum(diffs > eps)),
        "n_tied": int(np.sum(np.abs(diffs) <= eps)),
        "n_worsened": int(np.sum(diffs < -eps)),
        "p_value": round(p_primary, 6),
        "p_one_sided_greater": round(p_greater, 6),
        "p_two_sided": round(p_two_sided, 6),
        "paired_t_stat": round(t_stat, 6),
        "paired_t_p": round(t_pval, 6),
        "wilcoxon_stat": round(w_stat, 6) if w_stat is not None else None,
        "wilcoxon_p": round(w_pval, 6) if w_pval is not None else None,
        "mcnemar": mcnemar_info,
    }


def apply_multiple_comparison_adjustments(results_by_metric: dict[str, dict[str, Any]]) -> None:
    """Compute Bonferroni and Holm-Bonferroni adjusted p-values across all tested metrics in-place."""
    metrics = list(results_by_metric.keys())
    m = len(metrics)
    if m == 0:
        return

    # Sort metrics by raw p_value ascending for step-down Holm-Bonferroni
    ordered = sorted(metrics, key=lambda k: results_by_metric[k]["p_value"])
    running_max = 0.0
    for rank, metric in enumerate(ordered):
        raw_p = results_by_metric[metric]["p_value"]
        bonf_p = min(1.0, raw_p * m)
        holm_step = min(1.0, raw_p * (m - rank))
        running_max = max(running_max, holm_step)
        results_by_metric[metric]["p_bonferroni"] = round(bonf_p, 6)
        results_by_metric[metric]["p_holm"] = round(running_max, 6)
        results_by_metric[metric]["n_family_tests"] = m


def run_ab_analysis(
    csv_a: pathlib.Path,
    csv_b: pathlib.Path,
    *,
    label_a: str = "Version A",
    label_b: str = "Version B",
    key_cols: Sequence[str] = DEFAULT_KEY_COLS,
    metrics: Sequence[str] = DEFAULT_METRICS,
    primary_metric: str = "judge_score",
    alternative: str = "greater",
    n_permutations: int = 10_000,
    seed: int = 0,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Execute complete paired A/B evaluation across all requested metrics."""
    if primary_metric not in metrics:
        raise ValueError(f"primary_metric {primary_metric!r} must be included in metrics {list(metrics)}")

    _, rows_a, rows_b, counts = load_paired_datasets(csv_a, csv_b, key_cols=key_cols)

    results_by_metric: dict[str, dict[str, Any]] = {}
    for idx, metric in enumerate(metrics):
        vals_a = [_parse_numeric(r[metric], metric) for r in rows_a]
        vals_b = [_parse_numeric(r[metric], metric) for r in rows_b]
        # Same base seed across metrics ensures exact reproducibility; offset avoids identical draw correlation
        res = paired_permutation_test(
            vals_a,
            vals_b,
            n_permutations=n_permutations,
            seed=seed if metric == primary_metric else (seed + idx + 1),
            alternative=alternative,
        )
        res["is_primary"] = metric == primary_metric
        results_by_metric[metric] = res

    apply_multiple_comparison_adjustments(results_by_metric)

    primary_res = results_by_metric[primary_metric]
    if alternative == "greater":
        h0_text = f"{label_b} is not better than {label_a} on {primary_metric} (mu_diff <= 0)."
        h1_text = f"{label_b} outperforms {label_a} on {primary_metric} (mu_diff > 0)."
        if primary_res["p_value"] < alpha:
            conclusion = (
                f"On primary metric `{primary_metric}`, we reject H0 "
                f"(mean diff = {primary_res['mean_diff']:+.4f}, 95% CI [{primary_res['ci95_low']:+.4f}, {primary_res['ci95_high']:+.4f}], "
                f"d_z = {primary_res['effect_size_dz']:+.3f}, one-sided permutation p = {primary_res['p_value']:.4f} < {alpha})."
            )
        else:
            conclusion = (
                f"On primary metric `{primary_metric}`, improvement is not proven — we fail to reject H0 "
                f"(mean diff = {primary_res['mean_diff']:+.4f}, 95% CI [{primary_res['ci95_low']:+.4f}, {primary_res['ci95_high']:+.4f}], "
                f"d_z = {primary_res['effect_size_dz']:+.3f}, one-sided permutation p = {primary_res['p_value']:.4f} >= {alpha})."
            )
    elif alternative == "less":
        h0_text = f"{label_b} is not lower than {label_a} on {primary_metric} (mu_diff >= 0)."
        h1_text = f"{label_b} is lower than {label_a} on {primary_metric} (mu_diff < 0)."
        conclusion = (
            f"On primary metric `{primary_metric}`, "
            + ("we reject H0" if primary_res["p_value"] < alpha else "difference is not proven (fail to reject H0)")
            + f" (mean diff = {primary_res['mean_diff']:+.4f}, d_z = {primary_res['effect_size_dz']:+.3f}, p = {primary_res['p_value']:.4f})."
        )
    else:
        h0_text = f"No systematic difference exists between {label_a} and {label_b} on {primary_metric} (mu_diff = 0)."
        h1_text = f"{label_a} and {label_b} differ systematically on {primary_metric} (mu_diff != 0)."
        if primary_res["p_value"] < alpha:
            conclusion = (
                f"On primary metric `{primary_metric}`, we reject H0: a statistically significant difference was observed "
                f"(mean diff = {primary_res['mean_diff']:+.4f}, 95% CI [{primary_res['ci95_low']:+.4f}, {primary_res['ci95_high']:+.4f}], "
                f"d_z = {primary_res['effect_size_dz']:+.3f}, two-sided permutation p = {primary_res['p_value']:.4f} < {alpha})."
            )
        else:
            conclusion = (
                f"On primary metric `{primary_metric}`, no statistically significant difference was proven — we fail to reject H0 "
                f"(mean diff = {primary_res['mean_diff']:+.4f}, 95% CI [{primary_res['ci95_low']:+.4f}, {primary_res['ci95_high']:+.4f}], "
                f"d_z = {primary_res['effect_size_dz']:+.3f}, two-sided permutation p = {primary_res['p_value']:.4f} >= {alpha})."
            )

    return {
        "label_a": label_a,
        "label_b": label_b,
        "csv_a": str(csv_a).replace("\\", "/"),
        "csv_b": str(csv_b).replace("\\", "/"),
        "key_cols": list(key_cols),
        "counts": counts,
        "primary_metric": primary_metric,
        "alternative": alternative,
        "alpha": alpha,
        "n_permutations": n_permutations,
        "seed": seed,
        "h0": h0_text,
        "h1": h1_text,
        "metrics": results_by_metric,
        "conclusion": conclusion,
    }


def format_markdown(report: dict[str, Any]) -> str:
    """Format A/B statistical results as a clean GitHub-flavored Markdown report."""
    c = report["counts"]
    lines = [
        f"# Paired A/B Statistical Test: {report['label_a']} vs. {report['label_b']}",
        "",
        f"- **Null Hypothesis ($H_0$):** {report['h0']}",
        f"- **Alternative Hypothesis ($H_1$):** {report['h1']}",
        f"- **Paired Sample Size:** `N = {c['n_paired']}` matched pairs (joined on `{', '.join(report['key_cols'])}`; `A total = {c['n_a_total']}`, `B total = {c['n_b_total']}`)",
        f"- **Test Configuration:** Paired sign-flip permutation test (`{report['n_permutations']:,}` flips, `seed = {report['seed']}`, `alternative = {report['alternative']}`, $\\alpha = {report['alpha']}$), paired Cohen's $d_z$, bootstrap 95% CI, plus Holm–Bonferroni correction across `{len(report['metrics'])}` family metrics.",
        "",
        "## Paired Metric Results",
        "",
        "| Metric | Role | Mean A (± SD) | Mean B (± SD) | Mean Diff (B − A) | 95% Bootstrap CI | Effect Size ($d_z$) | Improved / Tied / Worsened | Perm $p$ | Holm $p$ | Paired $t$ $p$ |",
        "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for metric, r in report["metrics"].items():
        role = "**Primary**" if r["is_primary"] else "Secondary"
        lines.append(
            f"| `{metric}` | {role} | {r['mean_a']:.4f} (±{r['sd_a']:.4f}) | "
            f"{r['mean_b']:.4f} (±{r['sd_b']:.4f}) | {r['mean_diff']:+.4f} | "
            f"`[{r['ci95_low']:+.4f}, {r['ci95_high']:+.4f}]` | {r['effect_size_dz']:+.3f} | "
            f"{r['n_improved']} / {r['n_tied']} / {r['n_worsened']} | "
            f"`{r['p_value']:.4f}` | `{r['p_holm']:.4f}` | `{r['paired_t_p']:.4f}` |"
        )

    lines.extend([
        "",
        "## Multiple-Comparison Note",
        "",
        f"The primary hypothesis is evaluated at $\\alpha = {report['alpha']}$ on `{report['primary_metric']}`. "
        "All tested endpoints are reported above (including non-significant outcomes), with step-down Holm–Bonferroni adjusted $p$-values controlling family-wise error across the metric family.",
        "",
        "## Conclusion",
        "",
        report["conclusion"],
    ])
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run paired A/B permutation and parametric tests.")
    parser.add_argument("--a", dest="csv_a", type=pathlib.Path, default=pathlib.Path("results/A.csv"))
    parser.add_argument("--b", dest="csv_b", type=pathlib.Path, default=pathlib.Path("results/B.csv"))
    parser.add_argument("--label-a", default="Version A")
    parser.add_argument("--label-b", default="Version B")
    parser.add_argument("--keys", nargs="+", default=list(DEFAULT_KEY_COLS))
    parser.add_argument("--metrics", nargs="+", default=list(DEFAULT_METRICS))
    parser.add_argument("--primary-metric", default="judge_score")
    parser.add_argument("--alternative", choices=("greater", "two-sided", "less"), default="greater")
    parser.add_argument("--permutations", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--out-md", type=pathlib.Path, default=None)
    parser.add_argument("--out-json", type=pathlib.Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = run_ab_analysis(
            args.csv_a,
            args.csv_b,
            label_a=args.label_a,
            label_b=args.label_b,
            key_cols=args.keys,
            metrics=args.metrics,
            primary_metric=args.primary_metric,
            alternative=args.alternative,
            n_permutations=args.permutations,
            seed=args.seed,
            alpha=args.alpha,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(format_markdown(report), encoding="utf-8")
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
