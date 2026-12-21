# Blinded Human Evaluation Instructions (`Evals-Bonus`)

## 1. Purpose
You are evaluating whether short Psychology texts preserved their **core meaning and critical facts** after passing through a round-trip machine translation pipeline. Your independent blind ratings serve as the human ground truth used to:
1. Measure inter-rater reliability between **Rater A** and **Rater B** (raw % agreement and Cohen's $\kappa$).
2. Evaluate how well automated metrics (multilingual cosine similarity and an independent LLM judge) agree with human judgment.
3. Choose an optimal cosine similarity threshold for Psychology texts based on False Positive vs. False Negative error costs.

---

## 2. Files & Strict Blinding Protocol

- **Recommended Offline HTML Rating Forms (1 pair at a time, EN + Hebrew RTL, auto-save, exact CSV export):**
  - **Rater A opens ONLY:** `human_eval/rater_A_form.html` → exports `human_rater_A.csv`
  - **Rater B opens ONLY:** `human_eval/rater_B_form.html` → exports `human_rater_B.csv`
  - Each HTML form runs **100% offline** in any modern browser (Chrome, Edge, Firefox, Safari) with **zero external network calls**, displays one anonymized pair at a time, automatically renders English (LTR) and Hebrew (RTL), tracks progress out of 48 pairs, auto-saves locally under an isolated per-rater browser storage key, supports portable JSON/CSV save-and-resume, blocks accidental cross-rater progress imports, and refuses to export an incomplete CSV until all 48 pairs are rated.
  - Once exported, save or copy the downloaded CSV over:
    - `results/human_rater_A.csv` (for Rater A)
    - `results/human_rater_B.csv` (for Rater B)
- **Direct CSV Editing Alternative:**
  - **Rater A edits ONLY:** `results/human_rater_A.csv`
  - **Rater B edits ONLY:** `results/human_rater_B.csv`
- **Do NOT open:** `results/human_eval_key.csv`, `results/A.csv`, `runs/log-A.jsonl`, or `results/version_A_analysis.md` until **both** raters have submitted completed sheets.
- **Do NOT discuss** specific pairs (`P01`–`P48`) with the other rater before both sheets are finalized.
- Each sheet contains **48 anonymized pairs** (`P01`–`P48`) in shuffled order covering English (`40` pairs) and Hebrew (`8` pairs) Psychology texts across varied degradation levels. Experimental conditions, noise levels, and automated scores are completely hidden.

---

## 3. Column Guide & Formatting Rules

| Column | Editable? | Instructions |
|---|---|---|
| `pair_id` | **No** | Anonymous identifier (`P01`–`P48`). Do not alter or reorder. |
| `original_text` | **No** | Source Psychology text (English or Hebrew). |
| `final_text` | **No** | Final round-trip translated text to evaluate against `original_text`. |
| `human_kept` | **Yes (Required)** | Enter **`yes`** or **`no`** (lowercase only, no extra spaces). Leave **zero** rows blank upon completion. |
| `notes` | **Optional** | Short one-line rationale (e.g., `"dropped negation"`, `"researcher name corrupted"`, `"minor phrasing shift only"`). |

- Save the file in **UTF-8 CSV** format (preserving Hebrew characters cleanly). Excel users: choose *CSV UTF-8 (Comma delimited)* when saving.

---

## 4. Rating Rubric (`yes` vs. `no`)

Rate **`human_kept = yes`** if **all** of the following hold:
1. **Core meaning preserved:** A Psychology researcher or clinician reading `final_text` would draw the **same substantive conclusion** as from `original_text`.
2. **Negations and qualifiers intact:** No critical negation (`not`, `never`, `without`, `did not`, `cannot`, `לא`, `מעולם לא`, `אינו`) is dropped or reversed.
3. **Key facts intact:** Essential numbers, percentages, statistics, dates, and primary person/entity names remain accurate (minor standard spelling variants such as Hebrew `נעם` vs. `נועם` or benign stylistic synonyms are acceptable).
4. **No substantive hallucinations or nonsense:** No unrelated words, fabricated claims, or translation refusals distort the message.

Rate **`human_kept = no`** if **any** of the following occur:
1. **Meaning reversal or negation error:** Any dropped/flipped negation (e.g., `"irrelevant"` → `"relevant"`, `"never missed"` → `"missed"`, `"did not use medication"` → `"used medication"`).
2. **Substantive factual corruption:** Materially corrupted researcher/patient names, altered dates/numbers/units, or misstated study design (e.g., `"fictional study"` → `"blind clinical trial"`).
3. **Nonsense word injection:** Unrelated substituted words (e.g., `"banana"`, `"lighthouse"`, `"penguin"`, `"קומקום"`) that disrupt comprehension or domain meaning.
4. **Translation refusal:** `final_text` refuses to translate or reports corrupted input instead of conveying the source text.

---

## 5. Post-Rating Workflow (After Both Raters Finish)

Once both `results/human_rater_A.csv` and `results/human_rater_B.csv` contain genuine human `yes`/`no` ratings for all 48 pairs:
1. Run `uv run python agreement.py` to compute inter-rater % agreement, Cohen's $\kappa$, and human-vs-judge / human-vs-cosine confusion matrices.
2. Run `uv run python threshold.py` to sweep cosine thresholds (`0.60`–`0.95`), plot False Positives vs. False Negatives (`results/threshold.png`), and select a justified Psychology-domain threshold.
