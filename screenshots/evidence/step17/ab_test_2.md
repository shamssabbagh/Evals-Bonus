# Paired A/B Statistical Test: Judge Pro (gemini-helium-tiered-xhigh) vs. Judge Flash (gemini-4-hydrogen-tiered-high)

- **Null Hypothesis ($H_0$):** No systematic difference exists between Judge Pro (gemini-helium-tiered-xhigh) and Judge Flash (gemini-4-hydrogen-tiered-high) on judge_score (mu_diff = 0).
- **Alternative Hypothesis ($H_1$):** Judge Pro (gemini-helium-tiered-xhigh) and Judge Flash (gemini-4-hydrogen-tiered-high) differ systematically on judge_score (mu_diff != 0).
- **Paired Sample Size:** `N = 48` matched pairs (joined on `pair_id`; `A total = 48`, `B total = 48`)
- **Test Configuration:** Paired sign-flip permutation test (`10,000` flips, `seed = 0`, `alternative = two-sided`, $\alpha = 0.05$), paired Cohen's $d_z$, bootstrap 95% CI, plus Holm–Bonferroni correction across `3` family metrics.

## Paired Metric Results

| Metric | Role | Mean A (± SD) | Mean B (± SD) | Mean Diff (B − A) | 95% Bootstrap CI | Effect Size ($d_z$) | Improved / Tied / Worsened | Perm $p$ | Holm $p$ | Paired $t$ $p$ |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `judge_score` | **Primary** | 2.3542 (±1.2963) | 2.6667 (±1.5205) | +0.3125 | `[+0.1875, +0.4375]` | +0.667 | 15 / 33 / 0 | `0.0002` | `0.0006` | `0.0000` |
| `meaning_preserved` | Secondary | 0.3958 (±0.4942) | 0.5208 (±0.5049) | +0.1250 | `[+0.0417, +0.2292]` | +0.374 | 6 / 42 / 0 | `0.0284` | `0.0568` | `0.0127` |
| `judge_match_human` | Secondary | 0.8750 (±0.3342) | 0.7500 (±0.4376) | -0.1250 | `[-0.2292, -0.0417]` | -0.374 | 0 / 42 / 6 | `0.0316` | `0.0568` | `0.0127` |

## Multiple-Comparison Note

The primary hypothesis is evaluated at $\alpha = 0.05$ on `judge_score`. All tested endpoints are reported above (including non-significant outcomes), with step-down Holm–Bonferroni adjusted $p$-values controlling family-wise error across the metric family.

## Conclusion

On primary metric `judge_score`, we reject H0: a statistically significant difference was observed (mean diff = +0.3125, 95% CI [+0.1875, +0.4375], d_z = +0.667, two-sided permutation p = 0.0002 < 0.05).
