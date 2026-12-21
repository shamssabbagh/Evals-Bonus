# Version A Experimental Analysis — Evals-Bonus (`N = 198` Bonus / `N = 20` Classroom)

> **Status:** Complete Version A Descriptive Analysis (Zero additional LLM calls; offline deterministic analysis)  
> **Authoritative Sources:** `results/A.csv` (`N = 198`), `results/classroom-A.csv` (`N = 20`), `runs/log-A.jsonl` (`200` total lines: `198` completed + `2` logged failed validation attempts), `results/A-audit.json`  
> **Figures:** `results/figures/fig01`–`fig08` and canonical `results/noise-A.png` (generated via `plot.py`)

---

## 1. Executive Summary & Dataset Validation

All **198** Version A bonus translation loops (`6` Psychology texts × `11` noise conditions × `3` seeds: `42, 43, 44`) and all **20** classroom subset loops (`t1–t4` × `5` conditions × `seed 42`, reused with provenance and zero duplicate inference calls) completed and passed full structural, telemetry, and isolation verification:

| Integrity Dimension | Verified Value | Status |
|---|---|---|
| Unique completed bonus loops (`results/A.csv`) | `198 / 198` (`6 texts × 11 conditions × 3 seeds`) | PASS |
| Completed classroom subset (`results/classroom-A.csv`) | `20 / 20` (`source_provenance = reused_from_bonus_log_A`) | PASS |
| Failed judge-validation attempts in `runs/log-A.jsonl` | `2` (preserved in raw log; excluded from completed-run statistics) | PASS |
| Corrupted JSONL lines | `0` | PASS |
| Intermediate translations per completed loop | `3 / 3` non-empty outputs on all `198` runs (`594` translations) | PASS |
| Audited telemetry & isolation (`results/A-audit.json`) | `198 / 198` `VERIFIED` & `CLEAN_VERIFIED` (`792 / 792` unique CIDs, `0` file/shell tools) | PASS |
| Model separation & stability | Translators: `gemini-4-hydrogen-tiered-high` (`flash`); Judge: `gemini-helium-tiered-xhigh` (`pro`) (`0` drift) | PASS |

**Important methodological note:** All analyses below are **descriptive**. No claims of statistical significance are made here; formal hypothesis testing (paired permutation tests, Cohen's $\kappa$, confusion matrices vs. blind human ratings, and empirical cosine threshold optimization) is deferred until genuine human ratings and paired Version B / A/B runs exist.

---

## 2. Experimental Methodology

- **Translation Loops:** Five English Psychology texts (`t1–t5`, `N = 165`) ran `EN -> FR -> HE -> EN`; one Hebrew Psychology text (`t6`, `N = 33`) ran `HE -> EN -> FR -> HE`. Each translation step executed in an isolated Antigravity agent conversation using Version A's single-line baseline prompt (`versions/A/translator-{fr,he,en}.md`).
- **Controlled Noise Injection:** Deterministic noise (`noise.py`, seeds `42, 43, 44`) was applied **before Step 1 only** across 11 conditions: `none 0%`, `char 10%–50%` (keyboard neighbor, deletion, adjacent swap; QWERTY for EN, SI-1452 for HE), and `word 10%–50%` (unrelated word substitution, preserving punctuation/digits).
- **Multi-Metric Evaluation:** Deterministic RapidFuzz Levenshtein similarity and local offline `paraphrase-multilingual-MiniLM-L12-v2` (384-dim) cosine similarity (`judge_tools.py`), paired with an independent Gemini Pro QA Judge (`versions/judge.md`) applying a closed 5-check rubric (`score 1–5`, `meaning_preserved`, `names_ok`, `numbers_ok`, `negation_ok`, `invented`) validated by `judge_validation.py`.
- **Failed Attempt Accounting:** Two judge responses on `bonus|A|t6|char|0.4|44` (`A-t6-char-40-s44-ed12439d` in `task-187` and attempt 1 of `A-t6-char-40-s44-e3ecc739` in `task-195`) were rejected by `judge_validation.py` because the judge's `reason` exceeded 400 characters. Both raw failure records remain preserved in `runs/log-A.jsonl`, are excluded from `results/A.csv` and all completed-run statistics, and the condition completed cleanly on judge attempt 2 (`A-t6-char-40-s44-e3ecc739`).

---

## 3. Classroom (`N = 20`) vs. Bonus (`N = 198`) Summaries

### 3.1 Classroom Baseline Summary (`N = 20`: `t1–t4`, `seed 42`, 5 conditions)

| Condition | $n$ | Cosine (Mean ± SD) | Levenshtein (Mean ± SD) | Judge 1–5 (Mean ± SD) | Meaning Kept | Names OK | Numbers OK | Negation OK |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `none 0%` | 4 | `0.9411 ± 0.0792` | `0.8034 ± 0.0925` | `3.75 ± 0.50` | `100.0%` (4/4) | `75.0%` | `100.0%` | `100.0%` |
| `char 20%` | 4 | `0.9489 ± 0.0541` | `0.8322 ± 0.0458` | `3.50 ± 0.58` | `100.0%` (4/4) | `50.0%` | `100.0%` | `100.0%` |
| `char 40%` | 4 | `0.9406 ± 0.0399` | `0.8211 ± 0.0475` | `3.00 ± 0.82` | `75.0%` (3/4) | `25.0%` | `75.0%` | `100.0%` |
| `word 20%` | 4 | `0.6151 ± 0.0421` | `0.7125 ± 0.0398` | `1.00 ± 0.00` | `0.0%` (0/4) | `50.0%` | `75.0%` | `75.0%` |
| `word 40%` | 4 | `0.5117 ± 0.0507` | `0.5683 ± 0.0391` | `1.00 ± 0.00` | `0.0%` (0/4) | `25.0%` | `50.0%` | `0.0%` |
| **Classroom Total** | **20** | **`0.7915 ± 0.2001`** | **`0.7475 ± 0.1134`** | **`2.45 ± 1.32`** | **`55.0%` (11/20)** | **`45.0%`** | **`80.0%`** | **`75.0%`** |

### 3.2 Full Bonus Grid Summary (`N = 198`: `t1–t6`, `seeds 42–44`, 11 conditions — Primary Analysis Retaining Refusals)

| Condition | $n$ | Cosine (Mean ± SD) | Levenshtein (Mean ± SD) | Judge 1–5 (Mean ± SD) | Meaning Kept | Names OK | Numbers OK | Negation OK | Invented | Mean Tokens | Mean Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `none 0%` | 18 | `0.9661 ± 0.0508` | `0.8241 ± 0.0562` | `4.00 ± 0.34` | `100.0%` (18/18) | `94.4%` | `100.0%` | `100.0%` | `0.0%` | `25,379` | `48.83` |
| `char 10%` | 18 | `0.9561 ± 0.0574` | `0.8347 ± 0.0583` | `3.33 ± 0.97` | `94.4%` (17/18) | `61.1%` | `94.4%` | `94.4%` | `0.0%` | `27,345` | `52.70` |
| `char 20%` | 18 | `0.9584 ± 0.0399` | `0.8302 ± 0.0429` | `3.17 ± 0.86` | `88.9%` (16/18) | `44.4%` | `100.0%` | `100.0%` | `5.6%` | `29,021` | `57.10` |
| `char 30%` | 18 | `0.9361 ± 0.0687` | `0.8230 ± 0.0455` | `3.22 ± 0.88` | `83.3%` (15/18) | `33.3%` | `94.4%` | `100.0%` | `16.7%` | `32,345` | `76.15` |
| `char 40%` | 18 | `0.9234 ± 0.0497` | `0.8062 ± 0.0457` | `2.72 ± 0.83` | `50.0%` (9/18) | `27.8%` | `83.3%` | `83.3%` | `33.3%` | `36,074` | `91.92` |
| `char 50%` (all) | 18 | `0.7282 ± 0.3220` | `0.6835 ± 0.2163` | `2.11 ± 0.76` | `27.8%` (5/18) | `16.7%` | `66.7%` | `72.2%` | `38.9%` | `36,483` | `92.02` |
| `word 10%` | 18 | `0.7952 ± 0.0755` | `0.7710 ± 0.0407` | `1.44 ± 0.51` | `0.0%` (0/18) | `55.6%` | `77.8%` | `83.3%` | `72.2%` | `30,221` | `65.05` |
| `word 20%` | 18 | `0.7068 ± 0.1000` | `0.6999 ± 0.0326` | `1.06 ± 0.24` | `0.0%` (0/18) | `44.4%` | `72.2%` | `55.6%` | `38.9%` | `28,899` | `58.66` |
| `word 30%` | 18 | `0.6174 ± 0.1196` | `0.6224 ± 0.0396` | `1.00 ± 0.00` | `0.0%` (0/18) | `38.9%` | `55.6%` | `44.4%` | `44.4%` | `30,138` | `64.24` |
| `word 40%` | 18 | `0.5067 ± 0.1107` | `0.5563 ± 0.0387` | `1.00 ± 0.00` | `0.0%` (0/18) | `27.8%` | `50.0%` | `16.7%` | `50.0%` | `29,325` | `65.56` |
| `word 50%` | 18 | `0.4070 ± 0.1115` | `0.4885 ± 0.0390` | `1.00 ± 0.00` | `0.0%` (0/18) | `27.8%` | `44.4%` | `11.1%` | `38.9%` | `27,599` | `66.09` |
| **Bonus Total (`N=198`)** | **198** | **`0.7729 ± 0.2249`** | **`0.7218 ± 0.1390`** | **`2.19 ± 1.24`** | **`40.4%` (80/198)** | **`42.9%`** | **`76.3%`** | **`69.2%`** | **`30.8%`** | **`30,257`** | **`67.12`** |

![Version A Bonus Sensitivity](figures/fig01_noise_sensitivity_bonus.png)

![Four-Panel Core Metrics](figures/fig02_metrics_by_noise_condition.png)

![Classroom vs Bonus Comparison](figures/fig03_classroom_vs_bonus_summary.png)

---

## 4. Character Noise vs. Word Noise & Degradation Patterns

1. **Word noise is drastically more destructive than character noise:**
   - Across all 90 character-noise runs, mean cosine is `0.9005` (`0.9294` excluding refusals), mean judge score is `2.91`, and `68.9%` (`62/90`) preserve core meaning.
   - Across all 90 word-noise runs, mean cosine drops to `0.6066`, mean judge score collapses to `1.10`, and **`0.0%` (`0/90`)** preserve core meaning — even at the lowest `word 10%` level (`judge = 1.44`, `0/18` preserved).
   - **Mechanism:** Modern LLMs act as strong implicit denoisers for character typos because surrounding syntactic/semantic context disambiguates corrupted spellings (`char 10%–30%` maintains `83.3%–94.4%` meaning preservation). By contrast, unrelated word substitutions inject coherent but semantically absurd tokens (`penguin`, `lighthouse`, `submarine`, `avocado`) that translators faithfully propagate through all three languages, destroying domain meaning immediately.
2. **Asymmetric operational cost of denoising:** Interestingly, character noise consumes **more tokens and time** than word noise (`char 40%–50%`: `36.1k–36.5k` tokens and `91.9–92.0 s/loop` vs. `word 40%–50%`: `27.6k–29.3k` tokens and `65.6–66.1 s/loop`), because translators expend more internal reasoning output tokens trying to reconstruct heavily typoed tokens (`output_tokens` rise from `8.4k/loop` at `none 0%` to `19.8k/loop` at `char 40%–50%`).

---

## 5. Translation Refusals vs. Ordinary Errors (Sensitivity Analysis)

A programmatic scan across all `594` intermediate translations (`198` completed runs) identified **exactly 3 translation refusals**, all occurring in the Hebrew text at 50% character noise (`t6 char 50%`, seeds `42, 43, 44`):

| Run ID | Seed | Cosine | Levenshtein | Judge | Step 1 (`translator-en`) Behavior |
|---|---:|---:|---:|---:|---|
| `A-t6-char-50-s42-a10c37b9` | 42 | `-0.0017` | `0.2119` | `1` | Refused: *"I cannot provide an accurate translation because the provided Hebrew text is heavily corrupted..."* |
| `A-t6-char-50-s43-40138826` | 43 | `0.1271` | `0.2503` | `1` | Refused: *"The provided Hebrew text appears to be heavily corrupted... making an accurate translation impossible..."* |
| `A-t6-char-50-s44-c7239397` | 44 | `0.0554` | `0.2323` | `1` | Refused: *"The provided Hebrew text is heavily corrupted and largely unintelligible... cannot be reliably translated..."* |

**Distinction from ordinary translation errors:** In an ordinary error, Step 1 attempts to reconstruct and translate the source text (even with factual distortions). In these 3 runs, Step 1 emitted a meta-level refusal notice in English, which Steps 2 and 3 faithfully translated through French back into a Hebrew refusal notice. Because the refusal text shares almost no lexical or semantic content with the Psychology abstract, cosine similarity drops near zero (`-0.0017` to `0.1271`), creating an apparent cliff at `char 50%`.

### Primary (`N = 198`) vs. Sensitivity (`N = 195`, Excluding 3 Refusals)

| Scope | Primary (Retaining Refusals) | Sensitivity (Excluding 3 Refusals) | Impact of Refusals |
|---|---|---|---|
| **Overall Bonus** | `N=198`, Cosine `0.7729 ± 0.2249`, Judge `2.19`, Kept `40.4%` | `N=195`, Cosine `0.7838 ± 0.2082`, Judge `2.21`, Kept `41.0%` | Modest global shift (`+0.0109` cosine) |
| **All `char` runs** | `n=90`, Cosine `0.9005 ± 0.1726`, Judge `2.91`, Kept `68.9%` | `n=87`, Cosine `0.9294 ± 0.0724`, Judge `2.98`, Kept `71.3%` | Refusals account for over half of `char` cosine SD (`0.1726 -> 0.0724`) |
| **`char 50%` level** | `n=18`, Cosine `0.7282 ± 0.3220`, Judge `2.11`, Kept `27.8%` | `n=15`, Cosine `0.8618 ± 0.1028`, Judge `2.33`, Kept `33.3%` | Cosine jumps `+0.1336` and SD falls **3.1×** (`0.3220 -> 0.1028`) |
| **Hebrew `t6` overall** | `n=33`, Cosine `0.7398 ± 0.2913`, Judge `1.85`, Kept `33.3%` | `n=30`, Cosine `0.8077 ± 0.2020`, Judge `1.93`, Kept `36.7%` | Excluding refusals puts `t6` mean cosine above EN `t1–t5` (`0.7795`) |

Refusals are **retained in the primary analysis** because abstention under severe corruption is a genuine system failure mode of Version A; reporting the sensitivity analysis alongside it prevents confounding refusal behavior with gradual translation degradation.

---

## 6. Metric Divergence: The 27 High-Cosine Meaning-Preservation Failures

Across the `198` completed runs, **`27` runs (`13.6%`)** achieved `cosine_sim >= 0.85` yet were judged **`meaning_preserved = False`** by the independent Gemini Pro QA Judge (`22` under character noise `char 10%–50%`, `4` under `word 10%`, `1` under `word 20%`).

- **Distribution by text:** `t4` (`8`), `t2` (`7`), `t6` (`6`), `t5` (`3`), `t1` (`2`), `t3` (`1`) — concentrated heavily in proper-name-dense and fact-dense texts.
- **Root causes flagged by judge rubric (non-exclusive):**
  - **Corrupted proper names (`names_ok = False`):** `22 / 27` (`81.5%`)
  - **Invented or altered claims/study descriptors (`invented = True`):** `14 / 27` (`51.9%`)
  - **Dropped or reversed negations (`negation_ok = False`):** `9 / 27` (`33.3%`)
  - **Corrupted numbers or dates (`numbers_ok = False`):** `4 / 27` (`14.8%`)

### Flagship Examples of "When Cosine Lies"

| Run ID | Condition | Cosine | Judge | Rubric Flags Broken | Concrete Failure Caught by Independent Judge |
|---|---|---:|---:|---|---|
| `A-t1-char-10-s44-945e7bc8` | `t1 char 10% s44` | **`0.9919`** | `1` | `negation_ok=False` | Changed **`irrelevant stimuli`** to **`relevant stimuli`**, inverting the cognitive psychology study's central conclusion at 99.2% cosine similarity. |
| `A-t6-char-30-s42-bdfad263` | `t6 char 30% s42` | **`0.9769`** | `2` | `names_ok=False`, `invented=True` | Both Hebrew researcher names altered (`נעם גלעד` → `רם גלעד`, `תמר לביא` → `תמר גיא`), `סינתטי` (synthetic) became `שנתי` (annual), and `איומים` (threats) invented. |
| `A-t4-char-50-s42-939b704a` | `t4 char 50% s42` | **`0.9411`** | `2` | `names_ok=False`, `negation_ok=False` | Corrupted both researcher names and dropped the negation **`never noticed`** → **`noticed`**. |
| `A-t5-char-40-s42-232fbd60` | `t5 char 40% s42` | **`0.9201`** | `2` | `names`, `numbers`, `negation`, `invented` | Reversed clinical compliance from **`never missed a scheduled exposure task`** to **`missed one planned exposure assignment`** and changed `Noga` → `Noa`. |
| `A-t6-word-20-s43-087dc166` | `t6 word 20% s43` | **`0.9053`** | `1` | `names_ok=False`, `negation_ok=False` | Pervasive nonsense words plus dropped Hebrew negation **`אינו`**, reversing the conclusion that emotion regulation does not eliminate negative emotions. |

![Cosine vs Judge Divergence](figures/fig05_cosine_vs_judge_divergence.png)

---

## 7. Rubric Error Analysis: Names, Numbers, Negations, and Inventions

![Rubric Error Breakdown](figures/fig08_rubric_error_breakdown.png)

1. **Proper names are the most fragile element under character noise (`36.7%` pass rate across `char 10%–50%`):** Because proper names (`Dr. Maya Barak`, `Dr. Eitan Shalev`, `Dr. Hannah Keller`, `ד"ר נעם גלעד`, `ד"ר תמר לביא`) have low lexical redundancy, a single keyboard typo causes Step 1 to hallucinate a plausible alternative name (`Dr. Megan Burke`, `Dr. Eitan Ahab`, `Dr. Miriam Gilad`), which then propagates cleanly across languages. By contrast, `t1` (which contains no person names) achieved `100.0%` `names_ok`.
2. **Numbers and dates survive best (`76.3%` overall; `87.8%` under `char`, `60.0%` under `word`):** Because `noise.py` preserves digits (`0–9`), numeric statistics survive character noise well until surrounding units or months are corrupted (e.g., `"October"` → `"Accordion"`, `"milliseconds"` → `"compasses"`).
3. **Negations remain resilient under moderate character noise (`94.4%–100%` at `char 10%–30%`) but collapse under word noise (`83.3%` at `word 10%` down to `11.1%` at `word 50%`):** Under high word noise, replacing function words (`not`, `never`, `without`, `אינו`) silently flips psychological claims.

---

## 8. Individual Text Breakdown & Descriptive English vs. Hebrew Comparison

| Text | Genre / Domain | Route | $n$ | Cosine (Mean ± SD) | Levenshtein (Mean ± SD) | Judge (Mean ± SD) | Meaning Kept | Names OK | Numbers OK | Negation OK |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `t1` | Cognitive Psych Abstract | `EN→FR→HE→EN` | 33 | `0.7980 ± 0.2312` | `0.7631 ± 0.1252` | `2.58 ± 1.60` | `48.5%` | `100.0%` | `69.7%` | `72.7%` |
| `t2` | Campus Anxiety News | `EN→FR→HE→EN` | 33 | `0.8174 ± 0.1552` | `0.7060 ± 0.1082` | `2.03 ± 0.98` | `33.3%` | `12.1%` | `75.8%` | `75.8%` |
| `t3` | Idiom-Rich Stress Narrative | `EN→FR→HE→EN` | 33 | `0.7048 ± 0.2202` | `0.6736 ± 0.1159` | `2.30 ± 1.29` | `48.5%` | `42.4%` | `72.7%` | `72.7%` |
| `t4` | Social Conformity Factual | `EN→FR→HE→EN` | 33 | `0.7751 ± 0.2357` | `0.7635 ± 0.1431` | `2.00 ± 1.06` | `30.3%` | `15.2%` | `84.8%` | `78.8%` |
| `t5` | Clinical CBT Vignette | `EN→FR→HE→EN` | 33 | `0.8020 ± 0.1886` | `0.7373 ± 0.1351` | `2.36 ± 1.27` | `48.5%` | `69.7%` | `81.8%` | `60.6%` |
| `t6` | Emotion Regulation (Hebrew) | `HE→EN→FR→HE` | 33 | `0.7398 ± 0.2913` | `0.6873 ± 0.1778` | `1.85 ± 1.09` | `33.3%` | `18.2%` | `72.7%` | `54.5%` |

![Results by Text](figures/fig06_results_by_text.png)

### Descriptive English (`t1–t5`, `N = 165`) vs. Hebrew (`t6`, `N = 33`) Observations

> **Methodological Caution:** Only **one** Hebrew text (`t6`, `n = 33`) was evaluated versus five English texts (`t1–t5`, `n = 165`), and `t6` differs simultaneously in source language, script/morphology, translation direction (`HE→EN→FR→HE`), and specific proper names/terminology. **These observations are strictly descriptive and must not be generalized as language-level claims.**

1. **Aggregate comparison:** English `t1–t5` averaged cosine `0.7795 ± 0.2097`, judge `2.25`, and `41.8%` meaning preserved; Hebrew `t6` averaged cosine `0.7398 ± 0.2913` (`0.8077 ± 0.2020` excluding the 3 `char 50%` refusals), judge `1.85` (`1.93` excluding refusals), and `33.3%` (`36.7%` excluding refusals) meaning preserved — closely resembling proper-name-heavy English texts `t2` (`33.3%`) and `t4` (`30.3%`).
2. **Hebrew Psychology terminology drift (even at 0% noise):** Across the `15` non-refusal clean and character-noise `t6` runs (`none 0%` + `char 10%–40%`):
   - **`הדחקה` (repression) → `דיכוי` (suppression):** occurred in **`14 / 15` (93.3%)** of runs (`100%` of baseline `none 0%` runs), because the English/French intermediate steps collapsed distinct clinical concepts (`repression` / `répression`) onto `suppression` (`דיכוי`).
   - **`מובהק` (statistically significant) → `משמעותי` (significant):** occurred in **`11 / 15` (73.3%)** of runs, weakening statistical specificity via English `"significant"` → French `"significative"` → Hebrew `"משמעותי"`.
   - **`סינתטי` (synthetic) altered/omitted:** occurred in **`7 / 15` (46.7%)** of runs (e.g., drifting to `שנתי` = annual or `פיילוט` = pilot under character noise).
   - **Orthographic variation (`נעם` → `נועם`):** occurred in `7 / 15` runs (standard full-spelling ktiv male variant, appropriately accepted by the judge as `names_ok = True` when the name itself was intact).
3. **Abjad sensitivity at 50% character noise:** Because unvocalized Hebrew words are shorter and root-dense, corrupting 50% of letters removes more disambiguating consonants per word than in English, plausibly triggering the `3/3` translation refusals observed exclusively on `t6 char 50%`.

![English vs Hebrew Descriptive Comparison](figures/fig07_english_vs_hebrew_descriptive.png)

---

## 9. Operational Telemetry: Token Consumption & Execution Time

No USD costs are estimated or invented because Antigravity runs under subscription quota rather than published per-token API pricing. All token counts below are audited directly from `results/A-audit.json` (`198` completed loops / `792` isolated agent calls):

| Role / Category | Agent Calls | Input Tokens | Cache Read Tokens | Output Tokens | Total Tokens (In + Out) | Share of Total |
|---|---:|---:|---:|---:|---:|---:|
| **Product — Translators (`flash`)** | `594` | `2,423,958` | `188,419` | `1,888,705` | **`4,312,663`** | **`72.0%`** |
| **Evaluation — Independent Judge (`pro`)** | `198` | `835,463` | `0` | `842,783` | **`1,678,246`** | **`28.0%`** |
| **Total Completed Version A (`N = 198`)** | **`792`** | **`3,259,421`** | **`188,419`** | **`2,731,488`** | **`5,990,909`** | **`100.0%`** |

- **Per-loop averages (`N = 198`):** `30,257 ± 5,380` total tokens/loop (`16,462` input, `13,795` output); mean individual loop latency `67.12 ± 22.55 s` (effective wall-clock throughput `~20.5–24.6 s/loop` under `workers = 4` parallel execution).
- **Preliminary 10/90 observation:** Even within a single baseline version (before repeats, Version B, A/B #2, and human-validation tooling), the single independent QA judge call already represents **28.0%** of total tokens (`4,256` mean output tokens per judge call vs. `3,180` per translator call), illustrating why evaluation quickly dominates total compute once A/B testing begins.

![Tokens and Execution Time](figures/fig04_tokens_and_time_by_condition.png)

---

## 10. Limitations & Next Steps

1. **Single baseline prompt (`Version A`):** These findings characterize minimal single-line prompts only; structured CoT verification prompts (`Version B`) have not yet been tested.
2. **Single Hebrew text (`t6`):** Language/direction observations are descriptive only (`n = 33` on one text).
3. **Unvalidated automated judge:** Although the Gemini Pro judge uses a distinct model tier and caught 27 high-cosine failures, automated judges are not ground truth. **Next step:** collect genuine independent blind ratings from two human raters using `results/human_rater_A.csv` and `results/human_rater_B.csv`, then run `agreement.py` and `threshold.py` to measure human inter-rater reliability (Cohen's $\kappa$), construct judge-vs-human confusion matrices, and select a Psychology-grounded cosine threshold.
