# Human Inter-Rater Reliability & Automated Evaluator Agreement

- **Evaluated Pairs:** `N = 48` | **Consensus Mode:** `agreed_only` (`n = 48`)
- **Human Inter-Rater Agreement (Rater A vs. Rater B):** **`100.00%`** | **Cohen's $\kappa$ = `1.0000`** (Almost Perfect (0.81–1.00))
  - Contingency: Both Yes = `13`, A Yes / B No = `0`, A No / B Yes = `0`, Both No = `35`

## Confusion Matrices vs. Human Consensus (Positive = Meaning Preserved)

| Evaluator | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | Cohen's $\kappa$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Independent LLM Judge | 13 | 6 | 0 | 29 | 87.5% | 68.4% | 100.0% | 81.2% | 0.7236 |
| Cosine $\ge 0.85$ | 13 | 15 | 0 | 20 | 68.8% | 46.4% | 100.0% | 63.4% | 0.4194 |
