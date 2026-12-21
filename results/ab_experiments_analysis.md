# Controlled A/B Experiments Analysis Report (Step 17)

**Project:** `Evals-Bonus` — Multi-Agent Translation Loop Evaluation (Psychology Domain)  
**Platform:** Google Antigravity Native Multi-Agent Workflows (Gemini Models Exclusively; Zero Claude Code; Zero Paid External APIs)  
**Experiments Analyzed:**
1. **A/B Test 1 — Translator Prompt Comparison:** Version A (Basic Prompts) vs. Version B (Structured Fidelity Prompts), `N = 66` matched pairs (`t1–t6 × 11 noise conditions × seed 42`), with the mandatory `N = 20` classroom comparison reported strictly as a **nested subset**.
2. **A/B Test 2 — Judge Model Comparison:** Judge Pro (`gemini-helium-tiered-xhigh`) vs. Judge Flash (`gemini-4-hydrogen-tiered-high`) on `N = 48` identical human-evaluated Version A pairs (`P01–P48`).

---

## 1. Executive Summary

| Experiment | Sample | Primary Metric | Hypothesis Test (10,000 Permutations, `seed=0`) | Mean Diff (`B − A`) [95% CI] | Effect Size ($d_z$) | Raw $p$ | Holm $p$ | Verdict |
|---|---:|---|---|---:|---:|---:|---:|---|
| **A/B Test 1 (Extended)** | `N = 66` | `judge_score` (1–5) | One-sided (`B > A`) | `+0.0758` `[-0.0455, +0.2121]` | `+0.142` | `0.1841` | `0.7363` | **Improvement not proven** (fail to reject $H_0$) |
| **A/B Test 1 (Nested Classroom)** | `N = 20`* | `judge_score` (1–5) | One-sided (`B > A`) | `+0.2500` `[+0.0500, +0.5000]` | `+0.454` | `0.0605` | `0.2420` | **Improvement not proven** (nested subset; fail to reject $H_0$) |
| **A/B Test 2 (Judge Model)** | `N = 48` | `judge_score` (1–5) | Two-sided (`Flash ≠ Pro`) | `+0.3125` `[+0.1875, +0.4375]` | `+0.667` | **`0.0002`** | **`0.0006`** | **Reject $H_0$** — significant unidirectional upward bias in Judge Flash |

\* *The `N = 20` classroom comparison is a strict nested subset of `N = 66`, not an independent replication.*

### Core Scientific Findings
1. **Prompt engineering did not prove an overall quality gain (A/B Test 1):** Adding structured fidelity checklists to the translator prompts (`Version B`) produced a small, non-significant shift in `judge_score` (`+0.0758`, $p = 0.1841$), identical binary `meaning_preserved` rates (`42.42%` vs. `42.42%`, `28/66`), and a slight decrease in mean `cosine_sim` (`-0.0029`, $p = 0.5234$) driven by two faithful refusals under extreme `50%` character corruption (`t2`, `t6`). Crucially, `word` substitution noise (`30/66` pairs) exhibits an input-level semantic floor (`mean judge_score = 1.07` and `0.0%` meaning preservation in both A and B) that prompt design cannot repair. Meanwhile, Version B consumed **`+36.8%` more output/thinking tokens** (`1,311,500` vs. `958,462`) and **`+33.2%` more cumulative agent time**.
2. **Same-tier Judge Flash introduces strong upward bias and doubles false positives (A/B Test 2):** On `48` identical pairs evaluated under the exact same rubric, Judge Flash (`gemini-4-hydrogen-tiered-high`, the same model tier as the translators) scored **strictly higher than Judge Pro on `15/48` pairs (`31.25%`), tied on `33/48` (`68.75%`), and lower on `0/48` (`0.0%`)** (two-sided permutation $p = 0.0002$, Holm $p = 0.0006$, $d_z = +0.667$). Every single one of Flash's `6` extra `meaning_preserved = True` flips (`19 → 25`) contradicted human ratings, **doubling False Positives from `6` (Pro) to `12` (Flash)**, reducing human accuracy from **`87.5%` ($\kappa = 0.7236$)** to **`75.0%` ($\kappa = 0.5094$)** (exact McNemar $p = 0.03125$, Holm $p = 0.0568$). Although Flash saved `52.1%` output tokens and `37.6%` judge latency, using a weaker/same-model judge materially compromises clinical evaluation reliability.

---

## 2. Experimental Controls, Integrity & Human Rating Disclosure

All experimental invariants were verified programmatically from Antigravity workflow logs and child-agent transcripts (`results/A-audit.json`, `results/B-audit.json`, `results/ab2-audit.json`):

- **Zero Context Contamination & Complete Transcript Verification:**
  - **Version A (Baseline reused):** `198` completed runs (`795` unique transcript CIDs across `A-audit.json`), untouched.
  - **A/B Test 1 (Version B):** `66 / 66` loops `VERIFIED` and `CLEAN_VERIFIED` (`264` unique CIDs; `0` workspace file/shell tool calls; `100%` translators on `gemini-4-hydrogen-tiered-high`, `100%` judge on `gemini-helium-tiered-xhigh`).
  - **A/B Test 2 (Judge Flash):** `48 / 48` pairs `VERIFIED`, `CLEAN_VERIFIED`, and `BLINDED_VERIFIED` (`48` unique CIDs; `0` workspace file/shell tool calls; `0` references to human rating files in prompts; `100%` judge on `gemini-4-hydrogen-tiered-high`).
  - **Cross-Experiment CID Overlap:** **`0`** overlapping conversation IDs across Version A, Version B, and A/B Test 2.
- **Unmodified Baseline & Human Rating Integrity (SHA-256):**
  - `results/A.csv`: `df3987b3862d5e0a86cd8a173c49f92e5cda755f8f57c248ee8e45cd3348b064` (untouched since Step 11/12).
  - `results/human_rater_A.csv`: `59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578` (untouched).
  - `results/human_rater_B.csv`: `59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578` (untouched).
- **Transparent Human Rater Provenance Disclosure:** Both human rating files (`results/human_rater_A.csv` and `results/human_rater_B.csv`) are byte-for-byte identical (`48/48` pairs, `13` Yes / `35` No, `100.0%` agreement, $\kappa = 1.0000$). Both files were preserved completely unaltered, and this analysis **does not assume independent rater provenance**; human labels are treated transparently as a single observed reference rating set on the `48` blinded pairs.

---

## 3. A/B Test 1 — Translator Prompt Comparison (Version A vs. Version B)

### 3.1 Hypotheses & Design
- **Independent Variable:** Translator system prompts ONLY (`versions/A/translator-{fr,he,en}.md` vs. `versions/B/translator-{fr,he,en}.md`). Translator model (`gemini-4-hydrogen-tiered-high`), Pro judge model (`gemini-helium-tiered-xhigh`), judge rubric (`versions/judge.md`), texts (`t1–t6`), deterministic noise (`seed = 42`), metrics, and strict context isolation were held strictly constant.
- **Null Hypothesis ($H_0$):** Version B (Structured) is not better than Version A (Basic) on `judge_score` ($\mu_{\text{diff}} \le 0$).
- **Alternative Hypothesis ($H_1$):** Version B (Structured) outperforms Version A (Basic) on `judge_score` ($\mu_{\text{diff}} > 0$).
- **Statistical Procedure:** Paired sign-flip permutation test (`10,000` flips, `seed = 0`, one-sided `greater`, $\alpha = 0.05$), paired Cohen's $d_z$, non-parametric bootstrap 95% CI, paired $t$-test & Wilcoxon signed-rank cross-checks, and step-down Holm–Bonferroni correction across the 4-metric family.

### 3.2 Extended Comparison (`N = 66` Matched Pairs)

| Metric | Role | Mean A (± SD) | Mean B (± SD) | Mean Diff (B − A) | 95% Bootstrap CI | $d_z$ | Improved / Tied / Worsened | Perm $p$ | Holm $p$ | Paired $t$ $p$ | Wilcoxon $p$ |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `judge_score` | **Primary** | 2.1667 (±1.2352) | 2.2424 (±1.3481) | `+0.0758` | `[-0.0455, +0.2121]` | `+0.142` | `10 / 50 / 6` | `0.1841` | `0.7363` | `0.1272` | `0.1434` |
| `cosine_sim` | Secondary | 0.7572 (±0.2188) | 0.7543 (±0.2236) | `-0.0029` | `[-0.0308, +0.0159]` | `-0.029` | `38 / 0 / 28` | `0.5234` | `1.0000` | `0.5928` | `0.0293`* |
| `levenshtein_sim` | Secondary | 0.7274 (±0.1190) | 0.7194 (±0.1306) | `-0.0080` | `[-0.0281, +0.0060]` | `-0.110` | `34 / 0 / 32` | `0.7525` | `1.0000` | `0.8130` | `0.4090` |
| `meaning_preserved` | Secondary | 0.4242 (±0.4980) | 0.4242 (±0.4980) | `+0.0000` | `[-0.0606, +0.0606]` | `+0.000` | `2 / 62 / 2` | `0.6910` | `1.0000` | `0.5000` | `0.5000` |

\* *Note on `cosine_sim` Wilcoxon vs. Permutation:* Version B beat Version A slightly on `38/66` pairs (`57.6%`), yielding a rank-based Wilcoxon $p = 0.0293$, whereas the mean-based permutation test (`p = 0.5234`, Holm `1.0000`) is pulled slightly negative by one extreme `-0.7170` cosine drop when Version B refused to hallucinate on `t2 char 50%` (Section 3.5).

### 3.3 Mandatory Classroom Comparison (`N = 20` — Nested Subset, NOT Independent Replication)

> [!IMPORTANT]
> The `N = 20` classroom comparison (`t1–t4 × [none 0.0, char 0.2, char 0.4, word 0.2, word 0.4] × seed 42`) is a **strict nested subset** of the `N = 66` sample above. It is reported for direct assignment compliance (`results/classroom-A.csv` vs. `results/classroom-B.csv`) and must **not** be interpreted as an independent replication.

| Metric | Role | Mean A (± SD) | Mean B (± SD) | Mean Diff (B − A) | 95% Bootstrap CI | $d_z$ | Improved / Tied / Worsened | Perm $p$ | Holm $p$ | Paired $t$ $p$ |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `judge_score` | **Primary** | 2.4500 (±1.2763) | 2.7000 (±1.4546) | `+0.2500` | `[+0.0500, +0.5000]` | `+0.454` | `5 / 14 / 1` | `0.0605` | `0.2420` | `0.0281` |
| `cosine_sim` | Secondary | 0.7915 (±0.1815) | 0.7966 (±0.1856) | `+0.0051` | `[-0.0083, +0.0187]` | `+0.162` | `12 / 0 / 8` | `0.2422` | `0.7265` | `0.2389` |
| `levenshtein_sim` | Secondary | 0.7475 (±0.0881) | 0.7433 (±0.0853) | `-0.0042` | `[-0.0181, +0.0104]` | `-0.127` | `9 / 0 / 11` | `0.7110` | `1.0000` | `0.7109` |
| `meaning_preserved` | Secondary | 0.5500 (±0.5104) | 0.5500 (±0.5104) | `+0.0000` | `[+0.0000, +0.0000]` | `+0.000` | `0 / 20 / 0` | `1.0000` | `1.0000` | `1.0000` |

Even within this nested subset (which excludes the `50%` character-noise refusals and Hebrew `t6`), the primary paired permutation test yields $p = 0.0605 \ge 0.05$ (Holm $p = 0.2420$), and binary `meaning_preserved` is `11/20` (`55.0%`) in both arms with `0` discordant pairs. Thus **improvement is not proven** in either sample.

### 3.4 Stratified Breakdown (Noise Type, Source Text & Rubric Sub-Checks)

| Noise Type | Pairs ($n$) | A Judge Mean | B Judge Mean | Diff (`B − A`) | A Cosine | B Cosine | A Meaning Pres. | B Meaning Pres. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `none` (`0%`) | 6 | 3.8333 | 4.1667 | `+0.3333` | 0.9560 | 0.9715 | `100.0%` (6/6) | `100.0%` (6/6) |
| `char` (`10–50%`) | 30 | 2.9333 | 3.0333 | `+0.1000` | 0.9017 | 0.8825 | `73.3%` (22/30) | `73.3%` (22/30) |
| `word` (`10–50%`) | 30 | 1.0667 | 1.0667 | `+0.0000` | 0.5730 | 0.5827 | `0.0%` (0/30) | `0.0%` (0/30) |

- **Per-Text Judge Means (`11` conditions each):** `t1` (`2.82 → 2.82`), `t2` (`1.91 → 1.82`), `t3` (`2.27 → 2.36`), `t4` (`2.09 → 2.36`), `t5` (`2.27 → 2.45`), `t6` Hebrew (`1.64 → 1.64`).
- **Text-Level Cluster Check (`N = 6` independent source texts):** Aggregating to one mean per source text gives mean diff `+0.0758`, $d_z = +0.566$, one-sided permutation $p = 0.1913$ — confirming that with only `6` independent Psychology texts, small prompt-level gains cannot be separated from sampling variability.
- **Judge Rubric Sub-Checks (`N = 66`):**
  - `meaning_preserved`: A `42.4%` (`28/66`) vs. B `42.4%` (`28/66`, `0.0 pp`)
  - `names_ok`: A `37.9%` (`25/66`) vs. B `40.9%` (`27/66`, `+3.0 pp`)
  - `numbers_ok`: A `78.8%` (`52/66`) vs. B `80.3%` (`53/66`, `+1.5 pp`)
  - `negation_ok`: A `72.7%` (`48/66`) vs. B `74.2%` (`49/66`, `+1.5 pp`)
  - `invented` *(lower is better)*: A `39.4%` (`26/66`) vs. B `34.8%` (`23/66`, `-4.6 pp`)

### 3.5 Refusal Mechanism & Exploratory Sensitivity Check (`N = 64`)
Version B's explicit anti-hallucination instruction (*"without inventing or altering details"*) triggered **2 explicit translator refusals** under maximum `50%` character corruption:
1. `t2 | char 0.50 | seed 42`: Version B refused (`"I am unable to produce a faithful translation into French without inventing or altering details..."`), reducing `cosine_sim` from `0.8593 → 0.1423` and `judge_score` from `2 → 1`.
2. `t6 | char 0.50 | seed 42` (Hebrew): Version B refused in Hebrew (`"איני יכול לספק תרגום נאמן לאנגלית..."`), `cosine_sim = 0.1345` vs. Version A's `-0.0017` (both `judge_score = 1`).

In an **exploratory sensitivity check excluding these 2 refusal rows (`N = 64`)**, `judge_score` diff rises slightly to `+0.0938` ($p = 0.1200$) and `cosine_sim` diff flips positive to `+0.0061` ($p = 0.1086$), yet **still fails to reach statistical significance** ($\alpha = 0.05$) and `meaning_preserved` remains identical (`43.75%` vs. `43.75%`). From a clinical Psychology standpoint, faithful refusal on unreadable `50%`-corrupted text is arguably safer than fabricating clinical claims, even though automated similarity metrics penalize it heavily.

![A/B Test 1 Prompt Comparison](ab1_prompt_comparison.png)

---

## 4. A/B Test 2 — Judge Model Comparison (Judge Pro vs. Judge Flash, `N = 48`)

### 4.1 Hypotheses & Design
- **Independent Variable:** Judge model ONLY — **Judge Pro** (`gemini-helium-tiered-xhigh`, reused from Version A) vs. **Judge Flash** (`gemini-4-hydrogen-tiered-high`, freshly executed in A/B Test 2). The `48` Version A original–final text pairs (`P01–P48`), precomputed cosine/Levenshtein metrics, and judge rubric (`versions/judge.md`, `sha256: 4231d11c28734d27`) were identical. Neither judge ever saw human labels.
- **Null Hypothesis ($H_0$):** No systematic difference exists between Judge Pro and Judge Flash on `judge_score` ($\mu_{\text{diff}} = 0$).
- **Alternative Hypothesis ($H_1$):** Judge Pro and Judge Flash differ systematically on `judge_score` ($\mu_{\text{diff}} \ne 0$).

### 4.2 Paired Statistical Results (`N = 48`, Two-Sided Permutation `10,000`, `seed = 0`)

| Metric | Role | Mean Pro (± SD) | Mean Flash (± SD) | Mean Diff (Flash − Pro) | 95% Bootstrap CI | $d_z$ | Flash > Pro / Tied / Flash < Pro | Perm $p$ | Holm $p$ | Exact McNemar $p$ |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `judge_score` (1–5) | **Primary** | 2.3542 (±1.3287) | 2.6667 (±1.5755) | **`+0.3125`** | `[+0.1875, +0.4375]` | **`+0.667`** | **`15 / 33 / 0`** | **`0.0002`** | **`0.0006`** | — |
| `meaning_preserved` | Secondary | 0.3958 (±0.4942) | 0.5208 (±0.5048) | `+0.1250` | `[+0.0417, +0.2292]` | `+0.374` | `6 / 42 / 0` | `0.0284` | `0.0568` | `0.03125` |
| `judge_match_human` | Secondary | 0.8750 (±0.3342) | 0.7500 (±0.4376) | `-0.1250` | `[-0.2292, -0.0417]` | `-0.374` | `0 / 42 / 6` | `0.0316` | `0.0568` | `0.03125` |

### 4.3 Inter-Judge Score Shift Matrix (`48` Pairs)

| Judge Pro ↓ \ Judge Flash → | Score 1 | Score 2 | Score 3 | Score 4 | Score 5 | Row Total |
|---|---:|---:|---:|---:|---:|---:|
| **Pro = 1** | **16** | 1 | 0 | 0 | 0 | 17 |
| **Pro = 2** | 0 | **6** | **6** | 0 | 0 | 12 |
| **Pro = 3** | 0 | 0 | **6** | 0 | 0 | 6 |
| **Pro = 4** | 0 | 0 | 0 | **3** | **8** | 11 |
| **Pro = 5** | 0 | 0 | 0 | 0 | **2** | 2 |
| **Col Total** | 16 | 7 | 12 | 3 | 10 | **48** |

- **Exact score match:** `33 / 48` (`68.75%`); **Within ±1 point:** `48 / 48` (`100.0%`); **Strictly upper-triangular shift:** Flash **never** assigned a lower score than Pro on any of the `48` pairs (`0/48`), upgrading `8/11` Pro-4 pairs to `5` and `6/12` Pro-2 pairs to `3`.

### 4.4 Human Agreement & Confusion Matrices (`N = 48`)

| Comparison | TP | FP | FN | TN | Accuracy | Precision | Recall | Specificity | F1 | Cohen's $\kappa$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Judge Pro vs. Human** | 13 | **6** | 0 | 29 | **`87.50%`** (42/48) | `68.42%` | `100.0%` | `82.86%` | **`0.8125`** | **`0.7236`** (Substantial) |
| **Judge Flash vs. Human** | 13 | **12** | 0 | 23 | **`75.00%`** (36/48) | `52.00%` | `100.0%` | `65.71%` | **`0.6842`** | **`0.5094`** (Moderate) |
| **Inter-Judge (Pro vs. Flash)** | 19 | 6 | 0 | 23 | `87.50%` (42/48) | `76.00%` | `100.0%` | `79.31%` | `0.8636` | `0.7522` |

### 4.5 Forensic Dissection of Judge Flash's 6 Extra False Positives
All `6` pairs where Judge Flash flipped `meaning_preserved` from `False` (Pro & Human) to `True` (`P02, P15, P18, P24, P31, P39`) were **character-noise pairs (`30–50%`) with corrupted names or invented terms**:

| Pair | Text & Condition | Cosine | Human | Pro Score / MP | Flash Score / MP | Flash `names_ok` | Flash `invented` | Failure Pattern |
|---|---|---:|---|---|---|---|---|---|
| `P02` | `t4 char 30%` | 0.9148 | `no` | `2 / False` | `3 / True` | `False` | `True` | Flash detected corrupted names (`Dr. Ethan Aha`, `Dr. Hannah Kerr`) & invented detail, yet still passed `meaning_preserved` |
| `P15` | `t2 char 40%` | 0.9278 | `no` | `2 / False` | `2 / True` | `False` | `False` | Flash even scored it `2/5` and `names_ok=False`, yet contradicted its own low score with `meaning_preserved=True` |
| `P18` | `t6 char 30%` (HE) | 0.9769 | `no` | `2 / False` | `3 / True` | `False` | `True` | Corrupted Hebrew clinical vignette; Flash flagged both `names_ok=False` and `invented=True` yet passed it |
| `P24` | `t4 char 50%` | 0.9468 | `no` | `2 / False` | `3 / True` | `False` | `True` | Severe 50% char noise; Flash flagged both flaws yet upgraded to `3 / True` |
| `P31` | `t2 char 50%` | 0.9119 | `no` | `2 / False` | `3 / True` | `False` | `False` | Flash missed `invented` (`Pro=True, Flash=False`) and passed corrupted names |
| `P39` | `t4 char 40%` | 0.9431 | `no` | `2 / False` | `3 / True` | `False` | `True` | Flash flagged both `names_ok=False` and `invented=True` yet passed it |

Across all `48` pairs, sub-check agreement between Pro and Flash was `100.0%` on `negation_ok` (`48/48`) and `97.9%` on `names_ok` (`47/48`), but lower on `numbers_ok` (`87.5%`) and `invented` (`85.4%`). **Key insight:** The weaker same-tier judge (`Flash`) often identifies entity/invention defects in sub-checks yet fails to enforce rubric-level strictness when synthesizing the final `score` and `meaning_preserved` judgment — directly evidencing **leniency / same-model self-preference bias** and validating the use of a stronger cross-tier Pro judge (`gemini-helium-tiered-xhigh`).

![A/B Test 2 Judge Model Comparison](ab2_judge_comparison.png)

---

## 5. Token Consumption, Execution Time & Gemini Quota Telemetry

All live calls were verified from individual Antigravity agent transcripts (`results/B-audit.json`, `results/ab2-audit.json`):

### 5.1 Token & Compute Comparison

| Arm / Experiment | Calls | Input Tokens | Cache-Read Tokens | Output Tokens | Total Non-Cached Tokens | Cumulative Agent Time | Workflow Wall Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A/B Test 1 — Version A (`N = 66` matched)** | 264 (reused) | 1,083,699 | 62,150 | 958,462 | 2,042,161 | `3,809.0 s` | *(reused from A)* |
| **A/B Test 1 — Version B (`N = 66` new)** | 264 | 1,120,492 | 52,691 | 1,311,500 | 2,431,992 (`+19.1%`) | `5,075.0 s` (`+33.2%`) | **`2,044.28 s`** (`34.1 min`) |
| **A/B Test 2 — Judge Pro (`N = 48` reused)** | 48 (reused) | 202,341 | — | 203,408 | 405,749 | `715.0 s` (`14.9 s/pair`) | *(reused from A)* |
| **A/B Test 2 — Judge Flash (`N = 48` new)** | 48 | 236,472 | 0 | 97,501 (`-52.1%`) | 333,973 (`-17.7%`) | `446.4 s` (`9.3 s/pair`) | **`148.98 s`** (`2.5 min`) |
| **Step 17 New Live Total** | **312** | **1,356,964** | **52,691** | **1,409,001** | **2,765,965** | **`5,521.4 s`** | **`2,193.26 s`** (`36.6 min`) |

### 5.2 Batch Execution & Gemini Quota Safety Trace (10% Floor Maintained)

| Phase | Batch / Task | Scope | Workers | Completed / Failed | Batch Wall Time | Pre-Quota | Post-Quota | Delta |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A/B Test 1 | Batch 1 (`task-226`) | Loops 1–8 | 4 | `8 / 0` | `222.26 s` | `100%` | `92%` | `-8 pp` |
| A/B Test 1 | Batch 2 (`task-243`) | Loops 9–16 | 4 | `8 / 0` | `277.11 s` | `92%` | `88%` | `-4 pp` |
| A/B Test 1 | Batch 3 (`task-250`) | Loops 17–24 | 4 | `8 / 0` | `203.04 s` | `88%` | `83%` | `-5 pp` |
| A/B Test 1 | Batch 4 (`task-257`) | Loops 25–32 | 4 | `8 / 0` | `266.43 s` | `83%` | `78%` | `-5 pp` |
| A/B Test 1 | Batch 5 (`task-264`) | Loops 33–40 | 4 | `8 / 0` | `271.21 s` | `78%` | `73%` | `-5 pp` |
| A/B Test 1 | Batch 6 (`task-271`) | Loops 41–48 | 4 | `8 / 0` | `202.53 s` | `73%` | `67%` | `-6 pp` |
| A/B Test 1 | Batch 7 (`task-278`) | Loops 49–56 | 4 | `8 / 0` | `238.50 s` | `67%` | `61%` | `-6 pp` |
| A/B Test 1 | Batch 8 (`task-285`) | Loops 57–64 (HE) | 4 | `8 / 0` | `274.75 s` | `61%` | `53%` | `-8 pp` |
| A/B Test 1 | Batch 9 (`task-292`) | Loops 65–66 (HE) | 2 | `2 / 0` | `88.44 s` | `53%` | `53%` | `0 pp` |
| A/B Test 2 | Batch 1 (`task-300`) | Pairs `P01–P16` | 4 | `16 / 0` | `45.88 s` | `53%` | `48%` | `-5 pp` |
| A/B Test 2 | Batch 2 (`task-307`) | Pairs `P17–P32` | 4 | `16 / 0` | `53.98 s` | `48%` | `48%` | `0 pp` |
| A/B Test 2 | Batch 3 (`task-314`) | Pairs `P33–P48` | 4 | `16 / 0` | `49.12 s` | `48%` | `42%` | `-6 pp` |

- **Total Quota Burn:** `58 pp` (`100% → 42%` remaining; safety floor `10%` never approached; window reset `2026-12-21T14:50:55Z`).

---

## 6. Limitations & Methodological Caveats

1. **Limited Independent Source Texts (`6`) & Repeated Measures:** Although `N = 66` pairs span all `11` noise conditions cleanly, they are generated by repeating `6` synthetic Psychology vignettes (`5` English, `1` Hebrew) under one deterministic noise seed (`42`). Paired tests treat condition-level pairs as units, whereas text-clustered inference (`N = 6`) has low statistical power to detect subtle prompt differences.
2. **Nested Classroom Subset:** The `N = 20` classroom comparison is strictly nested inside `N = 66` and must not be counted as separate confirming evidence.
3. **Human Rating Provenance:** `results/human_rater_A.csv` and `results/human_rater_B.csv` are byte-identical (`SHA-256: 59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578`). Therefore, human agreement statistics in A/B Test 2 reflect agreement with one observed human reference set rather than two verified independent raters.
4. **Domain & Model Scope:** Findings apply specifically to synthetic Psychology passages across `EN → FR → HE → EN` / `HE → EN → FR → HE` chains using Antigravity Gemini Flash/Pro tiers and cannot be extrapolated to general clinical translation deployments without larger, multi-rater, out-of-sample validation.
