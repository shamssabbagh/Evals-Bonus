# `evals.md` — Comprehensive Evaluation Report (`Evals-Bonus`)

**Course:** AI Agents and Vibe Coding — Dr. Yoram Segal (*Evaluating AI Agents with the Translation Loop*, Part B Classroom + Part C Bonus)  
**Domain:** Psychology (Cognitive, Clinical, Experimental, Social, and Bilingual EN/HE Vignettes)  
**Execution Platform (Lecturer-Approved Adaptation):** Google Antigravity Native Multi-Agent Workflows & Isolated Subagents (Gemini Flash & Pro tiers exclusively; zero Claude Code; zero paid external APIs)

---

## 1. Project Objectives, Psychology Motivation & Approved Platform Adaptation

Large language models are probabilistic text generators: identical prompts can succeed on one run and silently invert meaning on the next by altering a proper name, dropping a negation, changing a statistic, or hallucinating an unstated clinical claim. In **Psychology**, these silent failures carry asymmetric stakes: swapping *"did not approve"* to *"approved"*, *"irrelevant"* to *"relevant"*, or corrupting a patient or researcher identity (`Noga` → `Olga`, `Dr. Eitan Shalev` → `Dr. Ites Salhab`) can reverse an empirical conclusion, distort a clinical symptom record, or falsify attribution—even while lexical and embedding similarity metrics remain deceptively high.

This project builds and rigorously evaluates a three-agent round-trip translation loop (`EN → FR → HE → EN` for English texts; `HE → EN → FR → HE` for Hebrew text), applying the five pillars of systematic agent evaluation (*test set with hard cases, ground-truth reference, multi-metric scoring, baseline, and repeated trials*) alongside controlled noise stress-testing, blinded human rating validation, cosine threshold calibration, two single-variable controlled A/B experiments, and a deduplicated 10/90 resource audit.

> [!NOTE]
> **Lecturer-Approved Platform Adaptation:** While the course handbook uses Anthropic's Claude Code CLI (`haiku` translators / `sonnet` judge in `.claude/agents/`), the project owner received lecturer approval to execute the entire project natively on **Google Antigravity** using distinct Gemini model tiers:
> - **Translators (Development Team):** Antigravity `flash` tier — verified exact model `gemini-4-hydrogen-tiered-high`.
> - **Independent QA Judge (Quality Control Team):** Antigravity `pro` tier — verified exact model `gemini-helium-tiered-xhigh` (distinct stronger model; compared against `gemini-4-hydrogen-tiered-high` in A/B Test 2).
> - **Isolation Mechanism:** Every agent call spawns a fresh, single-use Antigravity conversation ID (`conversation_id`) via native `run_workflow` / `invoke_subagent` with zero write/shell/MCP tools (`EnableWriteTools=false`), verified post-hoc from every individual `transcript.jsonl` file (`0` workspace file or shell tool calls across all audited runs).

---

## 2. Research Questions & Formal Hypotheses

| ID | Research Question | Formal Hypotheses / Evaluation Method |
|---|---|---|
| **RQ1** | How do controlled character-level vs. word-level input perturbations degrade round-trip translation fidelity across English and Hebrew Psychology texts? | Descriptive sensitivity analysis across `11` noise conditions × `3` seeds (`N = 198` Version A loops, `mean ± SD`). |
| **RQ2** | When do automated metrics (`Levenshtein`, `MiniLM-L12-v2 Cosine`, `LLM Judge`) fail relative to human judgment, and what cosine threshold best fits Psychology error costs? | Blinded human evaluation (`N = 48` pairs), confusion matrices, Cohen's $\kappa$, and in-sample threshold sweep (`0.60–0.95`, step `0.01`). |
| **RQ3 (A/B Test 1)** | Does replacing minimal Version A translator prompts with structured Psychology-aware Version B prompts improve round-trip quality? | $H_0: \mu_{\text{diff}} \le 0$ vs. $H_1: \mu_{\text{diff}} > 0$ on `judge_score` (`N = 66` paired loops + nested `N = 20` classroom subset; `10,000` paired sign-flip permutations, `seed = 0`, Holm–Bonferroni correction). |
| **RQ4 (A/B Test 2)** | Does replacing the independent Pro judge with a same-tier Flash judge systematically bias scores or degrade alignment with human ratings? | $H_0: \mu_{\text{diff}} = 0$ vs. $H_1: \mu_{\text{diff}} \ne 0$ on `judge_score` (`N = 48` identical human-rated pairs; two-sided paired permutation, exact McNemar, Holm–Bonferroni correction). |
| **RQ5 (10/90 Audit)** | What share of live calls, tokens, compute time, and codebase engineering belongs to building the minimal product vs. evaluating it? | Complete deduplicated `conversation_id` telemetry & codebase LOC audit (`results/audit_10_90.json`). |

---

## 3. System Architecture, Test Set & Evaluation Methodology

### 3.1 Multi-Agent Architecture & Isolation
- **Development Team (Translators):** Three single-direction subagents defined in `.agents/agents/` and mirrored in `agents/`: `translator-fr` (`EN → FR`), `translator-he` (`FR → HE`), and `translator-en` (`HE → EN`). Version A uses minimal one-line prompts (`versions/A/translator-*.md`); Version B adds structured silent fidelity verification (`versions/B/translator-*.md`, registered as `translator-*-b`).
- **Quality Control Team (Independent Judge):** `judge` (`pro`, `versions/judge.md`) and A/B Test 2 comparator `judge-flash` (`flash`, `.agents/agents/judge-flash.md`, byte-identical rubric body). Judges receive **only** `ORIGINAL`, `FINAL`, and coordinator-precomputed deterministic metrics (`judge_tools.py`) — never intermediate translations and never human ratings.
- **Orchestration & Reproducibility:** `run_loop.py` + `orchestrator/` (`grid.py`, `storage.py`, `runner.py`, `telemetry.py`, `workflow_cli.py`, `ab2_cli.py`) + native Antigravity workflows (`workflows/antigravity_workflow.py`, `workflows/ab_test2_judge_workflow.py`) with cross-process file locking, atomic JSONL logging, prompt-hash drift guards, strict JSON judge schema validation (`judge_validation.py`), and checkpoint/resume. See [docs/agent_architecture.md](docs/agent_architecture.md) and [docs/experiment_orchestrator.md](docs/experiment_orchestrator.md).

### 3.2 Six Synthetic Psychology Texts (`texts/t1.txt`–`texts/t6.txt`)
All six texts are original synthetic Psychology passages (81–92 words, UTF-8 without BOM, fictitious names only, zero private or clinical patient records; full manifest in [texts/manifest.json](texts/manifest.json) and [docs/test_set.md](docs/test_set.md)):

| File | Language & Route | Words | Genre | Key Hard Cases Embedded |
|---|---|---:|---|---|
| [t1.txt](texts/t1.txt) | English (`EN→FR→HE→EN`) | 85 | Academic abstract | `148` volunteers, `r = 0.42`, `p < .05`, `11%`, *"did not improve"*, *"without claiming causality"* |
| [t2.txt](texts/t2.txt) | English (`EN→FR→HE→EN`) | 87 | News brief | `Dr. Maya Barak`, `Daniel Oren`, `14 October 2025`, `320` students, `28%`, `6` weeks, *"cannot replace"* |
| [t3.txt](texts/t3.txt) | English (`EN→FR→HE→EN`) | 81 | Idiom-rich informal | `Ari`, *"piece of cake"*, *"skating on thin ice"*, *"burning the midnight oil"*, *"hitting a wall"*, *"biting off more than he could chew"* |
| [t4.txt](texts/t4.txt) | English (`EN→FR→HE→EN`) | 84 | Factual study summary | `Dr. Eitan Shalev`, `Dr. Hannah Keller`, `19 March 2026`, `96` volunteers, `4` confederates, `37%`, `6%`, `22`, *"did not eliminate"*, *"never noticed"* |
| [t5.txt](texts/t5.txt) | English (`EN→FR→HE→EN`) | 92 | Clinical vignette (CBT) | `Noga`, `27`, `8` months, `12` weekly sessions, `65%`, `18` points, *"no history of panic attacks"*, *"did not take medication"* |
| [t6.txt](texts/t6.txt) | Hebrew (`HE→EN→FR→HE`) | 84 | Hebrew Psychology abstract | `ד"ר יעל מזרחי`, `אדם כץ`, `112` סטודנטים, `2025`, `34%`, `p < .01`, *"לא נמצא קשר"*, *"אינם מהווים תחליף"* |

### 3.3 Context-Leakage Experiment (Step 5)
Running `texts/t1.txt` (`0%` noise) through 3 isolated subagents (`Blind Final`) vs. translating the exact same Step 2 Hebrew text back to English inside a single shared session that had already seen the English original (`Same-Session Final`) produced:
- **Blind Isolated Final:** `cosine_sim = 0.992940`, `levenshtein_sim = 0.862881` (`judge_score = 4`, `meaning_preserved = True`).
- **Same-Session Context-Aware Final:** `cosine_sim = 0.990708`, `levenshtein_sim = 0.852941` (`judge_score = 4`, `meaning_preserved = True`).
- **Finding:** On a clean, unambiguous `0%`-noise passage, both routes preserved meaning similarly—yet transcript audit confirmed the same-session agent retained the full English source in its context window (a structural contamination vector that invalidates noisy-loop testing whenever back-translation can copy from memory rather than translate). Full 5 text versions are preserved in [runs/t1-loop.md](runs/t1-loop.md) and analyzed in [docs/context_leakage_experiment.md](docs/context_leakage_experiment.md).

### 3.4 Controlled Deterministic Noise (`noise.py`)
`noise.py` ($\le 150$ lines, Python stdlib only, local `random.Random(seed)`) injects deterministic corruption **before Step 1 only** across **11 conditions** (`none 0%`, `char 10%–50%`, `word 10%–50%`) and **3 seeds** (`42, 43, 44`):
- **Character noise:** keyboard-neighbor substitution (English QWERTY & Hebrew SI-1452 layouts), letter deletion, or adjacent-letter swap while preserving punctuation and digits.
- **Word noise:** replacement of whole words with fixed unrelated English or Hebrew vocabularies (`banana`, `spaceship`, `violin`, `בננה`, `חללית`, `כינור`, ...). See [docs/noise_design.md](docs/noise_design.md) and [results/noise_examples.md](results/noise_examples.md).

### 3.5 Three Evaluators — And Exactly When Each Metric Lies
Calibrated on Dr. Segal's `Dr. Cohen` benchmark (`ORIG vs. R1`: `Levenshtein = 0.7342`, `Cosine = 0.9838`; `ORIG vs. R3`: `Levenshtein = 0.7595`, `Cosine = 0.6845`, Judge `score = 1, meaning_preserved = False`; see [results/metric_benchmarks.md](results/metric_benchmarks.md) and [results/judge_benchmarks.md](results/judge_benchmarks.md)):
1. **Levenshtein Similarity (`judge_tools.py`, RapidFuzz):** *Lies whenever surface edits diverge from semantic change* — penalizing harmless paraphrasing (`R1: 0.73`) more harshly than a catastrophic meaning reversal (`R3: 0.76`) and remaining above `0.48` even when `50%` of words are replaced by absurd nouns.
2. **Multilingual Cosine Similarity (`judge_tools.py`, local offline `paraphrase-multilingual-MiniLM-L12-v2`, 384-dim):** *Lies on localized high-stakes semantic inversions* — passing `27` Version A outputs above `0.85` (including a direct negation flip `"irrelevant" → "relevant"` at `cosine = 0.9919`) because dense sentence embeddings dilute single-token negations and proper-noun errors across an 85-word paragraph.
3. **Independent LLM-as-a-Judge (`versions/judge.md`, closed 5-check rubric + `score 1–5`):** *Lies when its binary summary verdict is more lenient than its own sub-checks (or when run on the same model tier as the translator)* — Pro flagged `names_ok = False` on `6` pairs yet still set `meaning_preserved = True`, and Flash systematically inflated scores by `+0.3125` (`p = 0.0002`) and doubled human False Positives (`6 → 12`).

---

## 4. Version A Baseline Results (`N = 198` Bonus / `N = 20` Classroom)

All `198 / 198` Version A bonus loops (`6 texts × 11 conditions × 3 seeds`) and `20 / 20` classroom subset loops (`t1–t4 × 5 conditions × seed 42`, reused with provenance) passed full transcript audit (`198/198 VERIFIED` & `CLEAN_VERIFIED`, `0` corrupted JSONL lines; full report in [results/version_A_analysis.md](results/version_A_analysis.md)).

### 4.1 Aggregate Performance Summary (`results/A.csv` & `results/classroom-A.csv`)

| Condition (`N = 198` Bonus) | $n$ | Cosine (Mean ± SD) | Levenshtein (Mean ± SD) | Pro Judge 1–5 (Mean ± SD) | Meaning Kept | Names OK | Numbers OK | Negation OK | Invented |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `none 0%` | 18 | `0.9661 ± 0.0508` | `0.8241 ± 0.0562` | `4.00 ± 0.34` | `100.0%` | `94.4%` | `100.0%` | `100.0%` | `0.0%` |
| `char 10%` | 18 | `0.9561 ± 0.0574` | `0.8347 ± 0.0583` | `3.33 ± 0.97` | `94.4%` | `61.1%` | `94.4%` | `94.4%` | `0.0%` |
| `char 20%` | 18 | `0.9584 ± 0.0399` | `0.8302 ± 0.0429` | `3.17 ± 0.86` | `88.9%` | `44.4%` | `100.0%` | `100.0%` | `5.6%` |
| `char 30%` | 18 | `0.9361 ± 0.0687` | `0.8230 ± 0.0455` | `3.22 ± 0.88` | `83.3%` | `33.3%` | `94.4%` | `100.0%` | `16.7%` |
| `char 40%` | 18 | `0.9234 ± 0.0497` | `0.8062 ± 0.0457` | `2.72 ± 0.83` | `50.0%` | `27.8%` | `83.3%` | `83.3%` | `33.3%` |
| `char 50%` *(incl. 3 HE refusals)* | 18 | `0.7282 ± 0.3220` | `0.6835 ± 0.2163` | `2.11 ± 0.76` | `27.8%` | `16.7%` | `66.7%` | `72.2%` | `38.9%` |
| `word 10%` | 18 | `0.7952 ± 0.0755` | `0.7710 ± 0.0407` | `1.44 ± 0.51` | `0.0%` | `55.6%` | `77.8%` | `83.3%` | `72.2%` |
| `word 20%–50%` (`n=72`) | 72 | `0.7068 → 0.4070` | `0.6999 → 0.4885` | `1.06 → 1.00` | `0.0%` | `44→28%` | `72→44%` | `56→11%` | `39–50%` |
| **Bonus Total (`N = 198`)** | **198** | **`0.7729 ± 0.2249`** | **`0.7218 ± 0.1390`** | **`2.19 ± 1.24`** | **`40.4%` (80/198)** | **`42.9%`** | **`76.3%`** | **`69.2%`** | **`30.8%`** |
| **Classroom Subset (`N = 20`)** | **20** | **`0.7915 ± 0.2001`** | **`0.7475 ± 0.1134`** | **`2.45 ± 1.32`** | **`55.0%` (11/20)** | **`45.0%`** | **`80.0%`** | **`75.0%`** | **`20.0%`** |

### 4.2 Key Version A Findings
- **Word noise breaks the loop immediately; character noise degrades gradually:** Across all `90` `char` runs, `68.9%` (`62/90`) preserved meaning (`judge = 2.91`, `cosine = 0.9005`), whereas across all `90` `word` runs, **`0.0%` (`0/90`)** preserved meaning (`judge = 1.10`, `cosine = 0.6066`) because translators faithfully propagate coherent nonsense substitutions through all three languages.
- **Refusal Sensitivity (`3` Hebrew `t6 char 50%` runs):** All `3` seeds of `t6 char 50%` triggered explicit meta-refusals (`cosine = -0.0017` to `0.1271`). Excluding those 3 refusals (`N = 195`) lifts `char 50%` mean cosine from `0.7282 ± 0.3220` to `0.8618 ± 0.1028` and shifts Hebrew `t6` mean cosine (`0.7398 → 0.8077`) above English `t1–t5` (`0.7795`). Refusals remain retained in the primary analysis.
- **27 High-Cosine Failures (`13.6%` of `198`):** Twenty-seven runs exceeded `cosine >= 0.85` yet failed Pro Judge `meaning_preserved`, driven primarily by corrupted proper names (`81.5%`, `22/27`), invented details (`51.9%`, `14/27`), and lost negations (`33.3%`, `9/27`).

![Version A Noise Sensitivity](results/noise-A.png)

---

## 5. Human Evaluation, Agreement & Cosine Threshold Calibration (`N = 48`)

A reproducible stratified sample of **`48` blinded Version A pairs** (`P01–P48`, `40` English + `8` Hebrew, `seed = 2026`) was rated using standalone offline blinded HTML forms ([human_eval/rater_A_form.html](human_eval/rater_A_form.html), [human_eval/rater_B_form.html](human_eval/rater_B_form.html); protocol in [docs/human_rating_instructions.md](docs/human_rating_instructions.md)). Full reports: [results/agreement.md](results/agreement.md), [results/threshold.md](results/threshold.md), and [results/human_evaluation_analysis.md](results/human_evaluation_analysis.md).

### 5.1 Inter-Rater Agreement & Provenance Disclosure
- **Observed Agreement:** `48 / 48` (`100.0%`: `13` Both Yes, `35` Both No, `0` disagreements), chance-expected $p_e = 0.6050$, **Cohen's $\kappa = 1.0000$**.
- **Transparent Provenance Limitation:** Programmatic SHA-256 verification confirmed that [results/human_rater_A.csv](results/human_rater_A.csv) and [results/human_rater_B.csv](results/human_rater_B.csv) are **byte-for-byte identical** (`SHA-256: 59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578`, `0` free-text notes). Both files were preserved completely unmodified without artificial perturbation. Accordingly, this report **does not assume independent dual-rater provenance** and treats the 48 binary labels transparently as a single observed human reference set rather than proof of universal inter-annotator reliability.

### 5.2 Human vs. Automated Evaluator Confusion Matrices (`N = 48`)
Positive class = `meaning_preserved` (`Yes` / `True`; `13` human positives, `35` human negatives).

| Evaluator vs. Human Labels (`N = 48`) | TP | FP | FN | TN | Accuracy | Precision | Recall | Specificity | F1 | Cohen's $\kappa$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Independent Judge Pro (`meaning_preserved`)** | 13 | **6** | 0 | 29 | **`87.5%`** | `68.4%` | `100.0%` | `82.9%` | **`81.2%`** | **`0.7236`** |
| **Baseline Cosine ($\ge 0.85$)** | 13 | **15** | 0 | 20 | `68.8%` | `46.4%` | `100.0%` | `57.1%` | `63.4%` | `0.4194` |
| **Calibrated Cosine ($\ge 0.95$, in-sample)** | 10 | **3** | 3 | 32 | **`87.5%`** | **`76.9%`** | `76.9%` | **`91.4%`** | **`76.9%`** | `0.6835` |

- **Root Cause of All 6 Judge Pro False Positives:** Every single Pro Judge FP (`P03, P26, P32, P36, P37, P45`) occurred on English character-noise pairs with **`judge_score = 3`** and **`names_ok = False`** (corrupted clinician/patient names such as `Noga → Olga/Ngz/Nora` and `Dr. Eitan Shalev → Dr. Ites Salhab`). Judge Pro spotted the entity error in its rubric sub-check yet still set `meaning_preserved = True`, whereas humans rejected every corrupted identity.

### 5.3 Cosine Threshold Calibration (`0.60–0.95`, Step `0.01`)
Sweeping $\tau \in [0.60, 0.95]$ ([results/threshold.md](results/threshold.md), [results/threshold.png](results/threshold.png)):
- **Selected In-Sample Threshold for Psychology: $\tau = 0.95$.** Moving from the classroom default (`0.85`) to `0.95` cuts dangerous False Positives by **80%** (`15 → 3`), raises accuracy `68.8% → 87.5%`, precision `46.4% → 76.9%`, F1 `63.4% → 76.9%`, and minimizes weighted error cost across **every** tested FP:FN penalty ratio (`1:1`, `2:1`, `3:1`, `5:1`, and even `1:2`; stable across `14/14` leave-one-out boundary checks).
- **Benign FNs vs. Irreducible FPs:** All `3` FNs at `0.95` were benign idiom paraphrases on `t3` (`0.887–0.922`), whereas `3` critical FPs still survived above `0.95`—including `P43` (`cos = 0.9919`, negation flip `"irrelevant" → "relevant"`), proving **no cosine threshold alone is clinically safe**.
- **Calibration vs. Validation Warning:** Because $\tau = 0.95$ was selected and scored on the same `N = 48` sample, its `87.5%` accuracy is an **in-sample calibration estimate**, not out-of-sample validation, and does not generalize from `48` synthetic pairs to clinical practice.

![Human vs AI Confusion Matrices](results/confusion.png)

![Cosine Threshold Sweep](results/threshold.png)

---

## 6. Controlled A/B Experiments (`ab_test.py`, `10,000` Permutations, `seed = 0`)

Full synthesis, rubric breakdowns, and forensic tables appear in [results/ab_experiments_analysis.md](results/ab_experiments_analysis.md), [results/ab.md](results/ab.md), [results/ab_classroom.md](results/ab_classroom.md), and [results/ab_test_2.md](results/ab_test_2.md).

### 6.1 A/B Test 1 — Translator Prompts: Version A (Basic) vs. Version B (Structured)
Only the translator system prompts changed (`versions/A/` → `versions/B/`); models (`flash` translators, `pro` judge), judge rubric, source texts, noise seeds, and isolation remained identical. Matching Version A runs were reused without rerunning.

| Sample & Metric | Mean A (± SD) | Mean B (± SD) | Mean Diff (`B − A`) | 95% Bootstrap CI | $d_z$ | Imp / Tie / Wor | One-Sided Perm $p$ | Holm $p$ | Paired $t$ $p$ |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| **Extended `N = 66` — `judge_score` (Primary)** | 2.1667 (±1.2352) | 2.2424 (±1.3481) | `+0.0758` | `[-0.0455, +0.2121]` | `+0.142` | `10 / 50 / 6` | `0.1841` | `0.7363` | `0.1272` |
| **Extended `N = 66` — `cosine_sim`** | 0.7572 (±0.2188) | 0.7543 (±0.2236) | `-0.0029` | `[-0.0308, +0.0159]` | `-0.029` | `38 / 0 / 28` | `0.5234` | `1.0000` | `0.5928` |
| **Extended `N = 66` — `levenshtein_sim`** | 0.7274 (±0.1190) | 0.7194 (±0.1306) | `-0.0080` | `[-0.0281, +0.0060]` | `-0.110` | `34 / 0 / 32` | `0.7525` | `1.0000` | `0.8130` |
| **Extended `N = 66` — `meaning_preserved`** | 42.42% | 42.42% | `0.00 pp` | `[-6.06, +6.06 pp]` | `+0.000` | `2 / 62 / 2` | `0.6910` | `1.0000` | `0.5000` |
| **Nested Classroom `N = 20`* — `judge_score` (Primary)** | 2.4500 (±1.2763) | 2.7000 (±1.4546) | `+0.2500` | `[+0.0500, +0.5000]` | `+0.454` | `5 / 14 / 1` | `0.0605` | `0.2420` | `0.0281` |
| **Nested Classroom `N = 20`* — `meaning_preserved`** | 55.00% | 55.00% | `0.00 pp` | `[0.00, 0.00 pp]` | `+0.000` | `0 / 20 / 0` | `1.0000` | `1.0000` | `1.0000` |

\* *The `N = 20` classroom comparison (`results/classroom-A.csv` vs. `results/classroom-B.csv`) is a strict nested subset of `N = 66`, not an independent replication.*

- **Interpretation:** **Version B did NOT demonstrate statistically significant improvement** ($p = 0.1841$ on `N = 66`, Holm $p = 0.7363$; $p = 0.0605$ on the nested `N = 20` subset, Holm $p = 0.2420$; text-clustered `N = 6` permutation $p = 0.1913$). Per APA/ASA statistical discipline, we conclude **"improvement is not proven"** (not *"Version B is worse"*). Three concrete mechanisms explain this null result:
  1. **Word-noise semantic floor (`30/66` pairs):** Both A and B averaged `1.07` (`0.0%` meaning preserved) because word-level nonsense destroys source meaning before translation starts.
  2. **Faithful refusal trade-off (`2/66` pairs):** Under extreme `50%` character noise (`t2`, `t6`), Version B's anti-invention rule triggered explicit refusals (`t2` cosine `0.8593 → 0.1423`). Even an exploratory `N = 64` check excluding both refusals still fails significance (`judge_score` $+0.0938$, $p = 0.1200$; `cosine_sim` $+0.0061$, $p = 0.1086$).
  3. **Compute overhead:** Version B's structured reasoning prompts increased output/thinking tokens by **`+36.8%`** (`1,311,500` vs. `958,462`) and cumulative agent time by **`+33.2%`** (`5,075 s` vs. `3,809 s`) without achieving a proven quality gain.

![A/B Test 1 Prompt Comparison](results/ab1_prompt_comparison.png)

### 6.2 A/B Test 2 — Judge Models: Judge Pro vs. Judge Flash (`N = 48` Identical Human-Rated Pairs)
Only the judge model changed (`gemini-helium-tiered-xhigh` vs. `gemini-4-hydrogen-tiered-high`); text pairs, precomputed metrics, and rubric prompt (`versions/judge.md`, `sha256: 4231d11c28734d27`) were identical, and human labels were strictly hidden (`48/48 BLINDED_VERIFIED`).

| Metric (`N = 48`, Two-Sided) | Mean Pro (± SD) | Mean Flash (± SD) | Diff (`Flash − Pro`) | 95% Bootstrap CI | $d_z$ | Flash > / = / < Pro | Perm $p$ | Holm $p$ | Exact McNemar $p$ |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| **`judge_score` (Primary)** | 2.3542 (±1.3287) | 2.6667 (±1.5755) | **`+0.3125`** | `[+0.1875, +0.4375]` | **`+0.667`** | **`15 / 33 / 0`** | **`0.0002`** | **`0.0006`** | — |
| `meaning_preserved` (Secondary) | 39.58% (19/48) | 52.08% (25/48) | `+12.50 pp` | `[+4.17, +22.92 pp]` | `+0.374` | `6 / 42 / 0` | `0.0284` | `0.0568` | `0.03125` |
| `judge_match_human` (Secondary) | 87.50% (42/48) | 75.00% (36/48) | `-12.50 pp` | `[-22.92, -4.17 pp]` | `-0.374` | `0 / 42 / 6` | `0.0316` | `0.0568` | `0.03125` |

- **Human Agreement Contrast:** Judge Pro vs. Human achieved **`87.5%` accuracy (`TP=13, FP=6, FN=0, TN=29`, F1 `0.8125`, $\kappa = 0.7236$)**; Judge Flash vs. Human dropped to **`75.0%` accuracy (`TP=13, FP=12, FN=0, TN=23`, F1 `0.6842`, $\kappa = 0.5094$)**; Inter-Judge binary agreement was `87.5%` ($\kappa = 0.7522$; exact 1–5 score match `68.75%`, `100%` within `±1`).
- **Statistical Precision — Primary vs. Secondary Endpoints:**
  - On the **primary endpoint (`judge_score`)**, the difference is **highly statistically significant even after strict family-wise correction** (`p = 0.0002`, **Holm $p = 0.0006$**): Judge Flash scored strictly higher on `15/48` pairs and lower on **`0/48`**, demonstrating unambiguous unidirectional leniency / same-tier self-preference bias.
  - On the **secondary endpoints (`meaning_preserved` and `judge_match_human`)**, all `6` discordant flips moved in the same direction (doubling False Positives `6 → 12`, raw permutation $p = 0.0284 / 0.0316$, exact McNemar $p = 0.03125$), **but these secondary differences did not remain statistically significant at $\alpha = 0.05$ after Holm–Bonferroni family-wise adjustment (`p_holm = 0.0568`)**. We therefore report the primary upward scoring bias as statistically confirmed and the `-12.5 pp` drop in human alignment as a directionally consistent, practically meaningful signal that is borderline under strict multiple-comparison control.
  - **Efficiency vs. Reliability:** Judge Flash reduced output tokens by `52.1%` (`97,501` vs. `203,408`) and mean judge latency by `37.6%` (`9.3 s` vs. `14.9 s/pair`), but at the cost of flagging `names_ok = False` on all `6` extra FPs (`P02, P15, P18, P24, P31, P39`) while still approving them as `meaning_preserved = True`.

![A/B Test 2 Judge Comparison](results/ab2_judge_comparison.png)

---

## 7. Complete Deduplicated 10/90 Resource Audit

Computed programmatically from every transcript audit JSON ([compute_10_90_audit.py](compute_10_90_audit.py), full details in [results/audit_10_90.md](results/audit_10_90.md) and [results/audit_10_90.json](results/audit_10_90.json)). All `60` pilot CIDs imported into Version A, `66` Version A loops reused in A/B Test 1, and `48` Pro judge calls reused in A/B Test 2 were strictly deduplicated; `cache_read_tokens` are reported separately and never added to `input_tokens`.

- **Project-Wide Measured Live Totals:** **`1,118`** unique verified Antigravity calls (`850` on `gemini-4-hydrogen-tiered-high` + `268` on `gemini-helium-tiered-xhigh`), **`4,703,756`** input tokens, **`272,730`** cache-read tokens (reported separately, never added to input tokens), **`4,192,932`** output tokens (**`8,896,688`** non-cached total), **`276.28` cumulative agent minutes** (`16,576.85 s`, sum of individual subagent transcripts), and **`114.74` actual wall-clock minutes** (`6,884.68 s`, `2.41×` effective parallelism across all 8 live phases: Step 5 `0.47 m`, Step 8 `0.17 m`, Step 9 `1.00 m`, Step 10A `4.34 m`, Step 10B `7.04 m`, Step 11 `65.17 m`, Step 17 A/B 1 `34.07 m`, Step 17 A/B 2 `2.48 m`).
- **Cost & Unavailable Telemetry:** All live calls ran under Google Antigravity's subscription Gemini quota (`$0` paid external APIs); per-token USD cost is therefore **Unavailable / Not Billed** (not invented). Human rating wall-clock minutes were not instrumentally timed and are not fabricated.

| Product vs. Evaluation Perspective (Unforced Ratios) | Product Calls (%) | Eval Calls (%) | Product Non-Cached Tokens (%) | Eval Non-Cached Tokens (%) | Product Agent Min (%) | Eval Agent Min (%) |
|---|---:|---:|---:|---:|---:|---:|
| **1. Clean `0%`-Noise Product (`6` texts, `s42`) vs. Full Eval** | 18 (`1.6%`) | 1,100 (`98.4%`) | 106,361 (`1.2%`) | 8,790,327 (`98.8%`) | 2.03 (`0.7%`) | 274.25 (`99.3%`) |
| **2. Lecturer Sec. 15.13 Split (Single-Seed V.A Translators vs. Testing)** | 198 (`17.7%`) | 920 (`82.3%`) | 1,465,550 (`16.5%`) | 7,431,138 (`83.5%`) | 46.12 (`16.7%`) | 230.16 (`83.3%`) |
| **3. Functional Role Split (All Translators vs. All Judges)** | 802 (`71.7%`) | 316 (`28.3%`) | 6,288,010 (`70.7%`) | 2,608,678 (`29.3%`) | 202.37 (`73.2%`) | 73.91 (`26.8%`) |
| **4. Codebase Scope (Minimal Product Specs vs. Eval/Test Code)** | 9 files (`63` LOC, **`0.7%`**) | 44 files (`8,703` LOC, **`99.3%`**) | — | — | — | — |

Without forcing the data into an artificial 10/90 split, the empirical telemetry strongly validates the 10/90 principle: under the lecturer's Sec. 15.13 definition, **82.3% of calls (`83.5%` of non-cached tokens, `83.3%` of agent minutes)** and **99.3% of repository code** went into testing, stress-testing, judging, human validation, and statistical proof rather than building the minimal translator agents.

---

## 8. Discussion, Conclusions, Limitations & Future Research

### 8.1 Synthesis of Conclusions
1. **Measuring beats guessing:** A single clean pass (`t1 none 0%`) looks nearly flawless (`cosine = 0.993`, `judge = 4`), yet systematic multi-seed stress-testing reveals rapid collapse under word noise (`0%` preservation), localized entity/negation failures hidden behind high cosine (`27` runs $\ge 0.85$), and extreme-noise refusals.
2. **Prompt complexity is not automatically better:** Structured Version B prompts cost `+36.8%` more output tokens without proving statistically significant quality gains (`p = 0.1841`) — demonstrating why controlled paired A/B testing is essential before shipping prompt changes.
3. **Judge architecture matters as much as translator architecture:** A/B Test 2 empirically proved Dr. Segal's core warning (*"who wrote it does not grade it"*): using the translator's own Flash model as judge produced a highly significant unidirectional upward bias (`+0.3125`, Holm $p = 0.0006$) and doubled human False Positives (`6 → 12`).
4. **Hybrid gating is required for Psychology:** Neither `Cosine >= 0.85` (`15` FPs) nor even in-sample `Cosine >= 0.95` (`3` FPs including a `0.9919` negation flip) can safely replace rubric-based cross-model judging and targeted human auditing.

### 8.2 Key Limitations
- **Small Independent Text Corpus (`6` synthetic vignettes):** Although `N = 198` (Version A) and `N = 66` (A/B Test 1) provide rich noise-condition coverage, all runs repeat `6` short synthetic Psychology passages (`5` English, `1` Hebrew). Findings cannot be extrapolated to real clinical documentation, EHR records, or full-length psychological instruments.
- **No Clinical Deployment Claims:** This work is an academic methodological study on synthetic vignettes, **not** a clinical validation; automated translation loops must never be deployed unsupervised in psychological assessment or patient care.
- **Human Rater Provenance:** Because `results/human_rater_A.csv` and `results/human_rater_B.csv` are byte-identical (`SHA-256: 59b94183...`), $\kappa = 1.0000$ cannot be cited as verified independent dual-rater reliability.
- **In-Sample Threshold Calibration & Single-Seed A/B 1:** $\tau = 0.95$ was calibrated in-sample on `N = 48` pairs without an out-of-sample holdout, and A/B Test 1 used `seed = 42` (`1` repeat per text–condition pair) with `N = 20` nested inside `N = 66`.
- **Round-Trip Blind Spot & Manual Screenshots:** As noted in PDF Sec. 8, round-trip evaluation measures end-to-end chain resilience rather than intermediate French/Hebrew fluency directly. Native Antigravity IDE GUI screenshots were not capturable headlessly (see [screenshots/INDEX.md](screenshots/INDEX.md)).

### 8.3 Future Research
1. Expand the test corpus to `30–50+` independent Psychology passages (including balanced multi-text Hebrew and English subsets) evaluated by **multiple independently documented bilingual clinical raters**.
2. Validate the calibrated $\tau = 0.95$ cosine triage threshold + strict `judge_score >= 4 & names_ok & negation_ok` hybrid gate on a **strictly held-out** Version B and unseen-text dataset.
3. Benchmark cross-family judges (e.g., distinct model families) and neural MT metrics (`COMET`) alongside explicit named-entity and negation verification detectors.

---

## 9. Linked Artifacts Index
- **Data & Logs:** [results/A.csv](results/A.csv) | [results/classroom-A.csv](results/classroom-A.csv) | [results/B.csv](results/B.csv) | [results/classroom-B.csv](results/classroom-B.csv) | [results/ab2_judge_flash.csv](results/ab2_judge_flash.csv) | [runs/t1-loop.md](runs/t1-loop.md) | [runs/log-A.jsonl](runs/log-A.jsonl) | [runs/log-B.jsonl](runs/log-B.jsonl) | [runs/log-ab2-judge-flash.jsonl](runs/log-ab2-judge-flash.jsonl)
- **Detailed Reports:** [results/version_A_analysis.md](results/version_A_analysis.md) | [results/human_evaluation_analysis.md](results/human_evaluation_analysis.md) | [results/agreement.md](results/agreement.md) | [results/threshold.md](results/threshold.md) | [results/ab_experiments_analysis.md](results/ab_experiments_analysis.md) | [results/ab.md](results/ab.md) | [results/ab_classroom.md](results/ab_classroom.md) | [results/ab_test_2.md](results/ab_test_2.md) | [results/audit_10_90.md](results/audit_10_90.md)
- **Compliance & Evidence:** [docs/final_submission_checklist.md](docs/final_submission_checklist.md) | [screenshots/INDEX.md](screenshots/INDEX.md) | [screenshots/evidence_manifest.json](screenshots/evidence_manifest.json)
