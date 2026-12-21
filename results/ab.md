# Paired A/B Statistical Test: Version A (Basic) vs. Version B (Structured)

- **Null Hypothesis ($H_0$):** Version B (Structured) is not better than Version A (Basic) on judge_score (mu_diff <= 0).
- **Alternative Hypothesis ($H_1$):** Version B (Structured) outperforms Version A (Basic) on judge_score (mu_diff > 0).
- **Paired Sample Size:** `N = 66` matched pairs (joined on `text, noise, level, seed`; `A total = 198`, `B total = 66`)
- **Test Configuration:** Paired sign-flip permutation test (`10,000` flips, `seed = 0`, `alternative = greater`, $\alpha = 0.05$), paired Cohen's $d_z$, bootstrap 95% CI, plus Holm–Bonferroni correction across `4` family metrics.

## Paired Metric Results

| Metric | Role | Mean A (± SD) | Mean B (± SD) | Mean Diff (B − A) | 95% Bootstrap CI | Effect Size ($d_z$) | Improved / Tied / Worsened | Perm $p$ | Holm $p$ | Paired $t$ $p$ |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `judge_score` | **Primary** | 2.1667 (±1.2476) | 2.2424 (±1.3594) | +0.0758 | `[-0.0455, +0.2121]` | +0.142 | 10 / 50 / 6 | `0.1841` | `0.7363` | `0.1272` |
| `cosine_sim` | Secondary | 0.7572 (±0.2330) | 0.7543 (±0.2335) | -0.0029 | `[-0.0308, +0.0159]` | -0.029 | 38 / 0 / 28 | `0.5234` | `1.0000` | `0.5928` |
| `levenshtein_sim` | Secondary | 0.7274 (±0.1349) | 0.7194 (±0.1477) | -0.0080 | `[-0.0281, +0.0060]` | -0.110 | 34 / 0 / 32 | `0.7525` | `1.0000` | `0.8130` |
| `meaning_preserved` | Secondary | 0.4242 (±0.4980) | 0.4242 (±0.4980) | +0.0000 | `[-0.0606, +0.0606]` | +0.000 | 2 / 62 / 2 | `0.6910` | `1.0000` | `0.5000` |

## Multiple-Comparison Note

The primary hypothesis is evaluated at $\alpha = 0.05$ on `judge_score`. All tested endpoints are reported above (including non-significant outcomes), with step-down Holm–Bonferroni adjusted $p$-values controlling family-wise error across the metric family.

## Conclusion

On primary metric `judge_score`, improvement is not proven — we fail to reject H0 (mean diff = +0.0758, 95% CI [-0.0455, +0.2121], d_z = +0.142, one-sided permutation p = 0.1841 >= 0.05).
