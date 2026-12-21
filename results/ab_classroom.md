# Paired A/B Statistical Test: Version A (Classroom Subset) vs. Version B (Classroom Subset)

- **Null Hypothesis ($H_0$):** Version B (Classroom Subset) is not better than Version A (Classroom Subset) on judge_score (mu_diff <= 0).
- **Alternative Hypothesis ($H_1$):** Version B (Classroom Subset) outperforms Version A (Classroom Subset) on judge_score (mu_diff > 0).
- **Paired Sample Size:** `N = 20` matched pairs (joined on `text, noise, level, seed`; `A total = 20`, `B total = 20`)
- **Test Configuration:** Paired sign-flip permutation test (`10,000` flips, `seed = 0`, `alternative = greater`, $\alpha = 0.05$), paired Cohen's $d_z$, bootstrap 95% CI, plus Holm–Bonferroni correction across `4` family metrics.

## Paired Metric Results

| Metric | Role | Mean A (± SD) | Mean B (± SD) | Mean Diff (B − A) | 95% Bootstrap CI | Effect Size ($d_z$) | Improved / Tied / Worsened | Perm $p$ | Holm $p$ | Paired $t$ $p$ |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `judge_score` | **Primary** | 2.4500 (±1.3169) | 2.7000 (±1.5927) | +0.2500 | `[+0.0500, +0.5000]` | +0.454 | 4 / 16 / 0 | `0.0605` | `0.2420` | `0.0282` |
| `cosine_sim` | Secondary | 0.7915 (±0.2001) | 0.7966 (±0.1944) | +0.0051 | `[-0.0083, +0.0187]` | +0.162 | 11 / 0 / 9 | `0.2422` | `0.7265` | `0.2389` |
| `levenshtein_sim` | Secondary | 0.7475 (±0.1134) | 0.7433 (±0.1157) | -0.0042 | `[-0.0181, +0.0104]` | -0.127 | 8 / 0 / 12 | `0.7110` | `1.0000` | `0.7109` |
| `meaning_preserved` | Secondary | 0.5500 (±0.5104) | 0.5500 (±0.5104) | +0.0000 | `[+0.0000, +0.0000]` | +0.000 | 0 / 20 / 0 | `1.0000` | `1.0000` | `1.0000` |

## Multiple-Comparison Note

The primary hypothesis is evaluated at $\alpha = 0.05$ on `judge_score`. All tested endpoints are reported above (including non-significant outcomes), with step-down Holm–Bonferroni adjusted $p$-values controlling family-wise error across the metric family.

## Conclusion

On primary metric `judge_score`, improvement is not proven — we fail to reject H0 (mean diff = +0.2500, 95% CI [+0.0500, +0.5000], d_z = +0.454, one-sided permutation p = 0.0605 >= 0.05).

> [!NOTE]
> **Nested Subset Disclosure:** This `N = 20` classroom comparison (`t1–t4` × `[none 0.0, char 0.2, char 0.4, word 0.2, word 0.4]` × `seed = 42`) is a strict nested subset of the `N = 66` A/B Test 1 sample, NOT an independent replication.
