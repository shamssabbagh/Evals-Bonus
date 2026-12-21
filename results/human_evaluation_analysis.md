# Human Agreement Analysis & Cosine Threshold Calibration (`Evals-Bonus` — Steps 14 & 15)

> **Dataset:** Stratified blinded Version A sample (`N = 48` pairs: `40` English `EN -> FR -> HE -> EN`, `8` Hebrew `HE -> EN -> FR -> HE`; `seed = 2026`)  
> **Human Inputs (Unmodified Genuine Ratings):** `results/human_rater_A.csv` & `results/human_rater_B.csv`  
> **Companion Artifacts:** [agreement.md](agreement.md), [threshold.md](threshold.md), [human_inter_rater_confusion.png](human_inter_rater_confusion.png), [human_vs_ai_confusion.png](human_vs_ai_confusion.png), [confusion.png](confusion.png), [threshold.png](threshold.png), [threshold_sensitivity.png](threshold_sensitivity.png)

---

## 1. Methodology & Input Validation

Two human raters independently evaluated the exact same 48 anonymized Psychology text pairs (`P01`–`P48`) using separate offline blinded HTML forms (`human_eval/rater_A_form.html`, `human_eval/rater_B_form.html`), with noise conditions, text IDs, cosine scores, Levenshtein scores, and LLM judge verdicts completely hidden.

Pre-analysis validation confirmed complete data integrity without modifying either human sheet:
- **Row & ID Integrity:** Both `results/human_rater_A.csv` (exported `2026-12-20 21:58:46`) and `results/human_rater_B.csv` (exported `2026-12-20 22:05:17`) contain exactly `48` unique pairs (`P01`–`P48`), exact schema `pair_id,original_text,final_text,human_kept,notes` (UTF-8 with BOM), `0` missing labels, and `48 / 48` valid lowercase `yes`/`no` entries.
- **Verbatim Text Preservation:** Every `original_text` and `final_text` field in both CSVs matches the Step 12 blinded source sheets character-for-character (`0` text mismatches).
- **Zero Fabrication & Preservation:** Both CSV files were kept strictly read-only (`SHA-256: 59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578`).

---

## 2. Human Inter-Rater Agreement (Step 14)

### 2.1 Human Rater A vs. Human Rater B Confusion Matrix (`N = 48`)

| | **Rater B: Yes (Kept)** | **Rater B: No (Lost)** | **Rater A Total** |
|---|---:|---:|---:|
| **Rater A: Yes (Kept)** | **13** | **0** | 13 (`27.1%`) |
| **Rater A: No (Lost)** | **0** | **35** | 35 (`72.9%`) |
| **Rater B Total** | 13 (`27.1%`) | 35 (`72.9%`) | **48** (`100.0%`) |

- **Agreements:** `48 / 48` (**`100.00%`**) | **Disagreements:** `0 / 48` (`0.00%`)
- **Observed Agreement ($p_o$):** `1.0000` | **Chance-Expected Agreement ($p_e$):** `0.6050`
- **Cohen's $\kappa$:** **`1.0000`** (*Almost Perfect*, Landis & Koch `0.81–1.00`)

### 2.2 Transparent Handling of Disagreements & Methodological Caution
Because `0` disagreements were observed between Rater A and Rater B, no tie-breaking or arbitrary resolution was needed: `agreed_only` (`n = 48`), `strict_and` (`n = 48`), Rater A alone, and Rater B alone yield identical ground-truth labels.

**Honest Interpretation:** While $\kappa = 1.0000$ indicates complete alignment under the explicit binary rubric (where word-noise nonsense, dropped negations, and corrupted person/patient names provide stark pass/fail signals), a perfect $\kappa$ on a modest stratified sample (`N = 48`, heavily weighted toward degraded pairs with `72.9%` `no`) must **not** be overclaimed as universal human reliability. Notably, both files contain identical labels across all 48 pairs with no free-text notes; independent replication with additional blind raters across subtler borderline cases is needed before claiming broader inter-annotator generalizability.

---

## 3. Human vs. Automated Evaluators (LLM Judge & Cosine Similarity)

Positive class = **Meaning Preserved (`yes` / `True`)**. Full confusion grids appear in [confusion.png](confusion.png) and [human_vs_ai_confusion.png](human_vs_ai_confusion.png).

| Comparison (`N = 48`) | TP | FP | FN | TN | Accuracy | Precision | Recall | Specificity | F1 | Cohen's $\kappa$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Rater A vs. LLM Judge (`meaning_preserved`)** | 13 | 6 | 0 | 29 | 87.5% | 68.4% | 100.0% | 82.9% | 81.2% | `0.7236` |
| **Rater B vs. LLM Judge (`meaning_preserved`)** | 13 | 6 | 0 | 29 | 87.5% | 68.4% | 100.0% | 82.9% | 81.2% | `0.7236` |
| **Agreed Human vs. LLM Judge (`meaning_preserved`)** | 13 | 6 | 0 | 29 | 87.5% | 68.4% | 100.0% | 82.9% | 81.2% | `0.7236` |
| **Agreed Human vs. Baseline Cosine ($\ge 0.85$)** | 13 | 15 | 0 | 20 | 68.8% | 46.4% | 100.0% | 57.1% | 63.4% | `0.4194` |
| **Agreed Human vs. Calibrated Cosine ($\ge 0.95$)** | 10 | 3 | 3 | 32 | 87.5% | 76.9% | 76.9% | 91.4% | 76.9% | `0.6835` |

**Language Subset Breakdown** ([human_inter_rater_confusion.png](human_inter_rater_confusion.png)):
- **English (`n = 40`, `11` Human Yes):** LLM Judge matched humans on `34 / 40` (`85.0%`), Cosine $\ge 0.85$ on `28 / 40` (`70.0%`), and Calibrated Cosine $\ge 0.95$ on `35 / 40` (`87.5%`).
- **Hebrew (`n = 8`, `2` Human Yes):** LLM Judge matched humans on **`8 / 8` (`100.0%`)**, Cosine $\ge 0.85$ on `5 / 8` (`62.5%`), and Calibrated Cosine $\ge 0.95$ on `7 / 8` (`87.5%`). *(Single Hebrew source text `t6`; descriptive only.)*

### 3.1 Root-Cause Analysis of All 6 LLM Judge False Positives
The independent Gemini Pro Judge achieved `100.0%` recall (`FN = 0`) and substantial agreement ($\kappa = 0.7236$), but produced **6 False Positives** — all on English character-noise pairs. Strikingly, **every single one (`6 / 6`) shared the exact same profile: `judge_score = 3` and `names_ok = False`**:

| Pair | Text & Condition | Cosine | Judge Score | Rubric Flags | What Corrupted (Why Humans Rated `no`) |
|---|---|---:|---:|---|---|
| `P03` | `t2`, `char 30%` | `0.9424` | `3` | `names_ok=False` | `"Dr. Maya Barak"` → `"Dr. Maya Badau"` / `"Dr. Barra"`; `"Daniel Oren"` → `"Daniel"`; `"fictional campus survey"` → `"local case survey"` |
| `P26` | `t3`, `char 30%` | `0.8005` | `3` | `names_ok=False`, `numbers_ok=False` | `"Ari"` → `"Earl"`; `"two straight weeks"` → `"several weeks in a row"` |
| `P32` | `t5`, `char 30%` | `0.7616` | `3` | `names_ok=False` | Patient name `"Noga"` → `"Olga"` |
| `P36` | `t5`, `char 40%` | `0.7926` | `3` | `names_ok=False` | Patient name `"Noga"` → `"Ngz"` |
| `P37` | `t4`, `char 10%` | `0.9593` | `3` | `names_ok=False` | `"Dr. Eitan Shalev"` → `"Dr. Ites Salhab"` |
| `P45` | `t5`, `char 50%` | `0.7886` | `3` | `names_ok=False` | Patient name `"Noga"` → `"Nora"`; `"social avoidance"` → `"social anxiety"` |

**Key Diagnostic Finding:** The LLM Judge **detected** the entity/patient name corruption in all 6 pairs (`names_ok = False`, capping `judge_score` at `3`), yet still set its binary `meaning_preserved` flag to `True`. Human raters enforced the Psychology rubric more strictly, rejecting every corrupted clinician, researcher, or patient identity. Across the full 5-point scale, human approvals separated cleanly by score (`score 1–3`: `0 / 35` human `yes`; `score 4–5`: `13 / 13` human `yes`). While `judge_score >= 4` yields `48 / 48` alignment *in-sample*, this is a post-hoc calibration observation rather than a validated production rule.

---

## 4. Cosine Similarity Threshold Calibration (`0.60–0.95`, Step 15)

### 4.1 Threshold Sweep Summary (`0.60` to `0.95`, step `0.01`, `N = 48`)
Full 36-point table is saved in [threshold.md](threshold.md) and plotted in [threshold.png](threshold.png).

| Cosine Threshold ($\tau$) | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | Weighted Cost (`2×FP + 1×FN`) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.60` | 13 | 28 | 0 | 7 | 41.7% | 31.7% | 100.0% | 48.1% | 56.0 |
| `0.70` | 13 | 27 | 0 | 8 | 43.8% | 32.5% | 100.0% | 49.1% | 54.0 |
| `0.75` | 13 | 24 | 0 | 11 | 50.0% | 35.1% | 100.0% | 52.0% | 48.0 |
| `0.80` | 13 | 18 | 0 | 17 | 62.5% | 41.9% | 100.0% | 59.1% | 36.0 |
| `0.85` *(Classroom Baseline)* | 13 | 15 | 0 | 20 | 68.8% | 46.4% | 100.0% | 63.4% | 30.0 |
| `0.88` | 13 | 13 | 0 | 22 | 72.9% | 50.0% | 100.0% | 66.7% | 26.0 |
| `0.90` | 11 | 12 | 2 | 23 | 70.8% | 47.8% | 84.6% | 61.1% | 26.0 |
| `0.92` | 11 | 9 | 2 | 26 | 77.1% | 55.0% | 84.6% | 66.7% | 20.0 |
| `0.93` | 10 | 7 | 3 | 28 | 79.2% | 58.8% | 76.9% | 66.7% | 17.0 |
| `0.94` | 10 | 7 | 3 | 28 | 79.2% | 58.8% | 76.9% | 66.7% | 17.0 |
| **`0.95` *(Selected Optimum)*** | **10** | **3** | **3** | **32** | **87.5%** | **76.9%** | **76.9%** | **76.9%** | **9.0** |

### 4.2 Selected Empirical Threshold & Psychology Justification: **`τ = 0.95`**
Within the prescribed `0.60–0.95` sweep, **`τ = 0.95`** is selected as the empirically calibrated cosine threshold for Psychology texts:
1. **Substantial Reduction in Dangerous False Positives:** Raising the cutoff from the classroom default (`0.85`) to `0.95` cuts False Positives by **80%** (`15 → 3`), lifting precision from `46.4%` to `76.9%`, accuracy from `68.8%` to `87.5%`, F1 from `63.4%` to `76.9%`, and Cohen's $\kappa$ from `0.4194` to `0.6835` while cutting weighted error cost (`2×FP + 1×FN`) by **70%** (`30.0 → 9.0`).
2. **Asymmetric Error Costs in Psychology:** In psychological research and clinical documentation, a **False Positive** (approving a corrupted text containing a flipped negation, misquoted clinical dosage/symptom score, misidentified patient/researcher, or fabricated detail) is substantially more harmful than a **False Negative** (flagging a valid paraphrase for quick human/judge verification).
3. **Why the 3 False Negatives at `0.95` Are Benign:** All 3 False Negatives (`P08` at `0.8903`, `P29` at `0.8872`, `P44` at `0.9215`) come from `t3` (the idiom-rich informal paragraph), where valid round-trip translation replaced idioms (*"piece of cake"*, *"burning the midnight oil"*) with literal synonyms. Every non-idiomatic human-approved text (`t1, t2, t4, t5, t6`; `10 / 10` pairs) scored `cosine >= 0.9817`.
4. **Why Even `τ = 0.95` Cannot Stand Alone:** Three severe False Positives still exceed `0.95`:
   - `P43` (`t1`, `char 10%`, **`cos = 0.9919`**): negation reversal (`"irrelevant"` → `"relevant"`, caught by LLM Judge with `score = 1`, `negation_ok = False`).
   - `P18` (`t6` Hebrew, `char 30%`, **`cos = 0.9769`**): corrupted researcher names and invented details (caught by LLM Judge with `score = 2`, `names_ok = False`, `invented = True`).
   - `P37` (`t4`, `char 10%`, **`cos = 0.9593`**): corrupted researcher name (`Dr. Eitan Shalev` → `Dr. Ites Salhab`, flagged `names_ok = False` by LLM Judge).
   This confirms that dense sentence embeddings remain partially blind to single-token negations, proper-noun corruption, and localized hallucinations even above `0.95`.

### 4.3 Sensitivity to Error-Cost Assumptions & Rater Disagreements
Plotted in [threshold_sensitivity.png](threshold_sensitivity.png):
- **Error-Cost Weighting Sensitivity:** Across **every** tested FP:FN cost ratio — `1:1` (equal cost / max accuracy), `2:1` (default Psychology), `3:1` (high clinical safety), `5:1` (strict clinical safety), and even `1:2` (recall-priority) — **`τ = 0.95`** uniquely minimizes weighted cost (and simultaneously maximizes Accuracy and F1).
- **Disagreement & Boundary Perturbation Sensitivity:** Although `0` real rater disagreements occurred, stress-testing sensitivity confirms stability:
  - *Leave-one-out exclusion* of every single borderline pair in `[0.88, 0.96]` (`14` pairs, simulating hypothetical single-pair disagreements excluded under `agreed_only`) selects `τ = 0.95` in `14 / 14` runs.
  - *Ambiguous-zone stress test* excluding all `6` `judge_score = 3` name-corruption pairs (`n = 42`) — or hypothetically treating them as preserved under a lenient rater bound — still selects `τ = 0.95`.

---

## 5. Calibration vs. Independent Validation & Key Limitations

1. **In-Sample Calibration Only (Not Independent Validation):** The threshold `τ = 0.95` and its reported `87.5%` accuracy / `76.9%` F1 were selected **in-sample** on the same `N = 48` Version A sample used to evaluate it. Selecting and scoring a threshold on the same dataset is **optimistically biased**; genuine validation requires evaluating `τ = 0.95` unchanged on a held-out set of unseen texts or Version B outputs.
2. **No Claim of Generalizability from 48 Pairs:** `N = 48` covers only `6` synthetic Psychology passages (`5` English, `1` Hebrew) under controlled synthetic noise. These results **do not generalize** to arbitrary clinical records, real patient notes, longer academic manuscripts, or other embedding models.
3. **Upper Boundary Effect:** Because the optimal cutoff (`0.95`) lies on the upper boundary of the prescribed `0.60–0.95` grid, higher cutoffs (`0.96–0.98`) were outside the fixed sweep range; however, even `0.99` cannot eliminate `P43` (`0.9919`), reinforcing that no cosine cutoff solves negation blindness.
4. **Class Imbalance & Zero-Disagreement Caveat:** Only `13 / 48` (`27.1%`) pairs were human-approved, and `0` disagreements occurred between the two raters, leaving wide binomial uncertainty on recall (`10 / 13`) and precision (`10 / 13`).

---

## 6. Practical Implications for Psychology Evaluation Pipelines

- **Never rely on `Cosine >= 0.85` for Psychology texts:** Half (`53.6%`, `15 / 28`) of all outputs passing `0.85` contained meaning-breaking errors.
- **Use a two-stage hybrid gate:** Apply **`Cosine >= 0.95`** only as a low-cost triage filter (auto-rejecting clearly degraded outputs below `0.95` or routing idiomatic edge cases for review), paired with an **independent rubric-based LLM Judge** that explicitly enforces `negation_ok`, `names_ok`, `numbers_ok`, and `invented == False` (requiring `score >= 4` rather than accepting `score = 3` name corruptions).
- **Preserve human-in-the-loop auditing** for any clinical, diagnostic, or published research Psychology content where a single flipped negation (`P43`) or altered identity (`P37`, `P32`) carries real scientific or patient-safety consequences.
