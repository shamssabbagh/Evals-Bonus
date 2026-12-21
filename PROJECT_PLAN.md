# Evals-Bonus — Project Plan

**Course:** AI Agents and Vibe Coding  
**Instructor:** Dr. Yoram Segal  
**Project Name:** `Evals-Bonus`  
**Academic Domain:** Psychology  
**Reference Specification:** `evals-translation-loop-summary.pdf` (Part B, Section 15 & Part C, Section 16)

---

## 1. Project Objectives

1. **Build a Reproducible Evaluation Framework (Eval) from Scratch:**  
   Implement the full classroom exercise infrastructure centered on a three-agent round-trip **Translation Loop** (`EN -> FR -> HE -> EN`), where the original text serves as a free reference key to measure meaning preservation across stochastic LLM runs.
2. **Enforce Strict Context Isolation & Separation of Duties:**  
   Guarantee that every translation step and every QA judge evaluation executes inside a genuinely clean, isolated agent context window—preventing **Context Leak** (where a downstream translator sees the original text) and enforcing the rule *"whoever wrote does not evaluate themselves."*
3. **Evaluate Agent Robustness Under Controlled Noise:**  
   Inject deterministic character-level and word-level noise (`seed`-controlled) before the first translator only, and quantify degradation across three complementary metrics: **Levenshtein character similarity**, **Multilingual Cosine semantic similarity** (`paraphrase-multilingual-MiniLM-L12-v2`), and an **Independent LLM-as-a-Judge** using a closed rubric.
4. **Validate Automated Judges Against Blind Human Labels:**  
   Construct confusion matrices (TP, FP, FN, TN, Accuracy, Precision, Recall) comparing automated judges against blind human judgment, measure inter-annotator reliability via **Cohen's kappa ($\kappa$)**, and sweep cosine thresholds to choose an optimal Psychology-domain threshold based on **FP vs. FN** error costs.
5. **Prove Improvements Statistically via Controlled A/B Testing:**  
   Run paired A/B experiments changing **exactly one variable at a time**, testing explicit null hypotheses ($H_0$) via **paired permutation tests** (10,000 sign flips), reporting $p$-values and effect sizes without overclaiming.
6. **Scale from Classroom Demo to Full Bonus Experiment:**  
   Extend the classroom pipeline to meet every Part C (Section 16) bonus requirement: $\ge 6$ Psychology texts (including a Hebrew text running `HE -> EN -> FR -> HE`), 11 noise conditions (`0%–50%` in `10%` steps), 3 repeat seeds (`42, 43, 44` = 198 loops per version with safe resume), $\ge 40$ blind human labels with inter-rater agreement, cosine threshold sweep, a second single-variable A/B test, and a full **10/90 audit** (tokens, cost, and time: product vs. evaluation).

---

## 2. Classroom Exercise Requirements (Part B, Section 15)

The foundational infrastructure must implement all 12 steps of Section 15:

1. **Workspace & Local Embedding Model (Section 15.2):**
   - Organized directory hierarchy (`texts/`, `runs/`, `results/`, `versions/A/`, `versions/B/`, `agents/`, `screenshots/`, `docs/`).
   - Local multilingual sentence embedding model `paraphrase-multilingual-MiniLM-L12-v2` (384-dim, ~470 MB via `sentence-transformers` under `uv run`; lightweight fallback if ever needed: `model2vec` with `minishlab/potion-base-8M`).
2. **Baseline Psychology Test Set (Section 15.3):**
   - Four short English Psychology texts (`texts/t1.txt` .. `texts/t4.txt`), **60–100 words each**, using **fictitious names only** (no real private or student data):
     - `t1.txt`: Academic abstract (e.g., Psychology study with statistics such as `p < .05` and participant counts).
     - `t2.txt`: Short news item (with person name and date).
     - `t3.txt`: Idiom-rich, informal paragraph.
     - `t4.txt`: Factual text containing at least **2 person names, 2 numbers, 1 date, and 1 negation** (e.g., `"did not"`, `"never"`).
   - Documented test-set table: file, genre, word count, and embedded hard cases.
3. **Development Team — Three Isolated Translator Agents, Version A (Section 15.4, Adapted to Antigravity):**
   - `translator-fr` (`EN -> FR`), `translator-he` (`FR -> HE`), `translator-en` (`HE -> EN`).
   - Version A prompt (baseline, single-line instruction):  
     `"Translate the text you receive from X to Y. Output only the translation."`
   - Defined natively for Antigravity in `.agents/agents/` (mirrored in `agents/`) and registered via `define_subagent`; prompt bodies saved in `versions/A/` (`translator-fr.md`, `translator-he.md`, `translator-en.md`) for scripted reuse.
   - All three translators use the same lightweight Gemini model tier (`flash`), reserving `pro` for the independent QA Judge.
4. **First Blind Loop & Context-Leak Demonstration (Section 15.5):**
   - Run `texts/t1.txt` through the three isolated translators strictly sequentially (`translator-he` sees only French; `translator-en` sees only Hebrew; neither ever sees the original English).
   - Save `runs/t1-loop.md` with 4 sections: Original, French, Hebrew, Final English (blind).
   - Perform the **same-session context-leak test**: translate the Hebrew text back to English inside the same session where the original English is visible, append as `"final English (same session)"`, and list every difference between both finals and the original.
5. **Controlled Noise Injector — `noise.py` (Section 15.6):**
   - $\le 150$ lines, Python standard library only, UTF-8 file I/O.
   - `char_noise(text, level, seed)`: for fraction `level` of letters, randomly replace with a keyboard neighbor, delete, or swap with the next letter; preserve punctuation.
   - `word_noise(text, level, seed)`: replace fraction `level` of words with random unrelated words; preserve punctuation.
   - Deterministic: same seed produces identical output; different seed produces different output.
   - CLI: `uv run noise.py FILE --type char|word --level 0.2 --seed 42`.
   - Verified on `texts/t4.txt` at char 20%/40% and word 20%/40%. Applied **before the first translator only**.
6. **Numeric Evaluation Tools — `judge_tools.py` (Section 15.7):**
   - $\le 150$ lines with inline PEP 723 `# /// script` dependencies (`sentence-transformers`, `rapidfuzz`) so `uv run` executes cleanly without polluting global packages.
   - `levenshtein_sim(a, b)`: $1 - \frac{d(a,b)}{\max(|a|,|b|)}$.
   - `cosine_sim(a, b)`: normalized embeddings from `paraphrase-multilingual-MiniLM-L12-v2`, dot product; `cosine_dist = 1 - cosine_sim`.
   - CLI: `uv run judge_tools.py FILE_A FILE_B` outputting JSON `{levenshtein_sim, cosine_sim, cosine_dist}`.
   - Calibration check against the lecture's `ORIG`, `R1`, `R3` sentences verifying Levenshtein ranks broken `R3` above valid `R1` while Cosine ranks them correctly.
7. **QA Team — Independent Judge Agent (Section 15.8):**
   - Saved in `agents/judge.md` and `versions/judge.md`.
   - Strictly isolated QA role: never translates, never sees intermediate FR/HE outputs, receives ONLY `ORIGINAL`, `FINAL`, and `judge_tools.py` metrics.
   - Uses a distinct/stronger model than the translators to reduce self-preference bias.
   - Evaluates a closed 5-check rubric: (1) meaning kept, (2) names kept, (3) numbers & dates kept, (4) negations kept, (5) nothing invented/hallucinated. Explicit rule: high cosine alone is insufficient (one lost `"not"` breaks meaning).
   - Replies ONLY with valid JSON:  
     `{"score": 1-5, "meaning_preserved": true|false, "names_ok": bool, "numbers_ok": bool, "negation_ok": bool, "invented": bool, "cosine_sim": float, "levenshtein_sim": float, "reason": "one line"}`.
   - Verified on the `ORIG` vs `R3` calibration pair (`meaning_preserved: false`).
8. **Orchestrator Script — `run_loop.py` (Section 15.9):**
   - Modularized ($\le 150$ lines per file if split).
   - Supports `--version A` / `--version B` (loading prompts from `versions/<V>/` and `versions/judge.md`).
   - Classroom baseline grid: `4 texts (t1..t4) x 5 conditions [none 0, char 0.2, char 0.4, word 0.2, word 0.4]`, `seed = 42` -> 20 loops (80 isolated agent calls).
   - Every step invokes a fresh, isolated agent context; runs loops concurrently (configurable worker count to respect rate limits).
   - Logs **every** intermediate text (original, noisy input, intermediate translations, final text, judge verdict) to `runs/log-<V>.jsonl`.
   - Saves metrics, token counts, cost, and elapsed seconds to `results/<V>.csv`.
9. **Sensitivity Visualization — `plot.py` (Section 15.10):**
   - Generates `results/noise-A.png` from `results/A.csv`: two panels (`char noise`, `word noise`), x-axis = noise level, y-axis = score (`0–1`), three curves (`cosine_sim`, `levenshtein_sim`, `judge_score / 5`), with title, axis labels, and legend.
   - Concise analysis of which noise type is more destructive and where the metrics diverge.
10. **Blind Human Labeling & Confusion Matrices — `confusion.py` (Section 15.11):**
    - Generate blind labeling sheet `results/human.csv` (`id, original, final, human_kept` — strictly omitting all scores and judge outputs). Classroom baseline: 10 rows (seed 1, mixed noise levels including high-noise rows so both classes appear).
    - Human labels each row `yes` / `no` blindly.
    - `confusion.py` joins `human.csv` with `A.csv` by `id` (Positive = meaning kept) and computes two confusion matrices vs. human labels: (1) Judge `meaning_preserved`, (2) `cosine_sim >= 0.85`.
    - Reports TP, FP, FN, TN, Accuracy, Precision, Recall into `results/confusion.md` and `results/confusion.png`.
11. **Version B & Paired A/B Test — `ab_test.py` (Section 15.12):**
    - Single controlled prompt upgrade in `versions/B/translator-fr|he|en.md`: structured **ROLE** (`professional translator X->Y`), **TASK** (silently list every name, number, date, and negation; translate; verify each listed item survived), and **FORMAT** (output only the final translation, nothing else—never print the internal list).
    - Run exact same grid and seed (`--version B`) -> `results/B.csv` and `runs/log-B.jsonl`.
    - `ab_test.py`: pairs `A.csv` and `B.csv` by `(text, noise, level)` (and `seed` in bonus).
    - Null hypothesis $H_0$: *"version B is not better than version A."*
    - Paired permutation test (10,000 random sign flips, `seed = 0`, one-sided $p$) on both `judge_score` and `cosine_sim`.
    - Reports mean A, mean B, mean diff, $p$, effect size (`mean_diff / sd_diff`), and one conclusion sentence in `results/ab.md` (if $p \ge 0.05$: *"improvement not proven"*, never *"B is worse"*).
12. **Synthesis Report & Documentation — `evals.md` & `README.md` (Section 15.13):**
    - `evals.md`: Setup, Results tables & links, one sentence per metric on when it lies, 10/90 audit (product vs. testing tokens & cost), limitations, and next steps.
    - `README.md` with clear explanations and screenshots.

---

## 3. Bonus Assignment Requirements (Part C, Section 16)

To satisfy the individual bonus assignment ("From Classroom Exercise to Real Experiment"), the classroom infrastructure must be scaled as follows:

| Dimension | Classroom Baseline (Sec. 15) | Bonus Extension (`Evals-Bonus`, Sec. 16) |
|---|---|---|
| **Test Texts** | 4 English texts (`t1..t4`) | **$\ge 6$ Psychology texts (`t1..t6`)**, including **at least 1 Hebrew text** (`t6.txt`). For the Hebrew text, run the loop **`HE -> EN -> FR -> HE`** (starting and ending in Hebrew) and support Hebrew-aware character/word noise in `noise.py`. |
| **Noise Grid** | 5 conditions (`0`, char `0.2/0.4`, word `0.2/0.4`) | **11 conditions**: `0%–50%` in steps of `10%` (`none 0.0`, `char 0.1..0.5`, `word 0.1..0.5`). |
| **Repeats (Seeds)** | 1 repeat (`seed = 42`) | **3 repeats per loop** (`seeds = 42, 43, 44`) -> `6 texts x 11 conditions x 3 seeds = 198 loops` (~792 isolated agent calls per version). |
| **Resumability & Cost Pilot** | Single run | `run_loop.py` **must resume safely if interrupted** (skipping already-completed `(text, noise, level, seed)` tuples). **Pilot cost check:** run 1 text first, measure tokens/cost/time, then run the full grid. |
| **Sensitivity Plot** | Mean curves | `plot.py` plots **`mean ± sd`** error bars/bands per noise level computed across the 3 repeats. |
| **Human Labeling & Agreement** | 10 rows, 1 rater | **$\ge 40$ blind-labeled rows**, independently rated by **two raters** (`human_a`, `human_b`). Implement **`agreement.py`** computing raw **% agreement** and **Cohen's kappa ($\kappa = \frac{p_o - p_e}{1 - p_e}$)**. |
| **Cosine Threshold Sweep** | Fixed `0.85` | Implement **`threshold.py`**: sweep cosine thresholds `0.60..0.95` against human labels, plot **FP vs. FN** in **`results/threshold.png`**, and select & justify an optimal threshold for **Psychology** (arguing whether FP or FN is costlier in psychological research/clinical text). |
| **Second A/B Test** | 1 A/B test (Prompt A vs B) | Conduct a **second single-variable A/B test** with `ab_test.py` (e.g., comparing two judge models such as lightweight vs. strong judge on identical translation outputs, or a second isolated single-factor change), reporting $H_0$, paired permutation $p$-value, and effect size. |
| **10/90 Audit** | Basic tokens & cost | Full **10/90 Audit** comparing **product calls** (translators) vs. **evaluation/QA calls** (judge, reruns, repeats, Version B, A/B #2) in **tokens, cost, AND minutes/wall-clock time**. |
| **Submission & Repo** | GitHub repo + README | New standalone **individual** GitHub repository (`Evals-Bonus`) with updated `evals.md`, `README.md` including screenshots of graphs and runs, and note specifying which prior assignment grade the bonus should average with (never pushed until explicitly requested). |

### 3.1 Verified Full Bonus Experimental Design Matrix
- **Texts:** `6` Psychology texts (`t1..t5` English running `EN -> FR -> HE -> EN`; `t6` Hebrew running `HE -> EN -> FR -> HE`).
- **Noise Conditions (`11` total):**
  - `1` shared `0%` baseline condition (`none`, level `0.0`).
  - `5` character noise conditions: `10%, 20%, 30%, 40%, 50%` (`char`, levels `0.1, 0.2, 0.3, 0.4, 0.5`).
  - `5` word noise conditions: `10%, 20%, 30%, 40%, 50%` (`word`, levels `0.1, 0.2, 0.3, 0.4, 0.5`).
- **Seeds (`3` repeats):** `42, 43, 44`.
- **Total Loops per Full Experimental Version:**  
  `6 texts × 11 noise conditions × 3 seeds = 198 translation loops` (~`792` isolated agent calls per full version: 3 translators + 1 independent judge per loop).

---

## 4. Antigravity-Native Isolated Agent Architecture

### 4.1 Verified Environment Status (Steps 1–4 Audits)
- **Platform Policy:** **Google Antigravity exclusively (Gemini models only).** Claude Code is not used and no Claude account or `.claude/` directory is part of this project.
- **`uv`:** Installed and on `PATH` — `uv 0.13.9` (`<USER_HOME>/.local\bin\uv.exe`).
- **Python (Project Environment Ready):**
  - Bare `python` and `python3` on `PATH` currently hit the disabled Windows Store aliases (`WindowsApps\python.exe` / `python3.exe`); all project commands run via `uv run python` inside `.venv` (**CPython 3.12.16**, pinned via `.python-version` and `pyproject.toml` `requires-python = ">=3.12,<3.13"`).
  - Reproducible lockfile generated (`uv.lock`); all 7 required libraries verified (`sentence-transformers 6.3.0`, `rapidfuzz 4.0.1`, `numpy 2.5.5`, `pandas 3.1.2`, `matplotlib 3.11.2`, `scipy 1.18.1`, `scikit-learn 1.8.0` pinned to satisfy Windows Application Control).
  - Multilingual embedding model `paraphrase-multilingual-MiniLM-L12-v2` downloaded, cached locally, verified offline (`dim = 384`), and passed the Psychology smoke test (`Cosine(A, B) = 0.990587` vs. `Cosine(A, C) = -0.059590`). See `docs/environment_setup.md` for full details.
- **Git:** Missing from `PATH` (not installed per user instruction).
- **Antigravity Desktop App:** Installed (`<USER_HOME>/AppData\Local\Programs\Antigravity\Antigravity.exe`) with active Gemini model access (`flash_lite`, `flash`, `pro` tiers; Gemini Carbon/Hydrogen/Neon/Helium families at `90%` quota remaining).
- **Antigravity CLI (`agy`):** Not installed on `PATH` (not installed per user instruction).

### 4.2 Antigravity-Native Mechanisms for Isolated Agent Contexts & Automation
1. **Native Subagents (`define_subagent` + `invoke_subagent`) — Registered & Ready Now:**
   - `translator-fr`, `translator-he`, and `translator-en` are defined with `EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false`, uniform `flash` tier, and exact single-line Version A instructions.
   - Each `invoke_subagent` call opens a clean, independent conversation (`conversationId`) with zero shared chat history. Best for Step 5 blind loop + context-leak verification.
   - *Verified caveat:* Antigravity subagents inherit read-only codebase tools by platform design; isolation is therefore reinforced via zero-path prompts + automated `transcript.jsonl` tool-call audits.
2. **Native Dynamic Workflows (`run_workflow`) — Primary Automation Path (Zero Extra API Charges):**
   - Orchestrates single-use isolated `await agent(prompt, schema, role, model)` calls in Python with `parallel()`, `pipeline()`, JSON schema validation, wall-clock timing, and checkpoint-and-resume logging (`runs/log-<V>.jsonl`, `results/<V>.csv`) under the existing Antigravity quota.
   - *Verified caveat:* Requires a working `python3` on `PATH` (currently blocked by the Windows Store `python3.exe` alias) and batched execution to respect rolling Antigravity quotas across 198 loops.
3. **Antigravity Python SDK (`google-antigravity`) — Standalone Python Alternative (Not Installed):**
   - Installable into `.venv` via `uv add google-antigravity` for standalone `uv run run_loop.py` execution using `LocalAgentConfig` per call.
   - *Cost caveat:* Authenticates via `GEMINI_API_KEY` or Vertex AI (separate from Antigravity subscription quota) and may incur API charges; will not be installed without explicit approval.

See `docs/agent_architecture.md` for the full architecture, verified vs. unverified isolation boundaries, and PDF comparison matrix.

---

## 5. Required Deliverables

### Classroom Infrastructure Deliverables (Part B, Section 15)
- `texts/t1.txt` .. `texts/t4.txt` — 4 English Psychology test texts (60–100 words each, fictitious names).
- `agents/translator-fr.md`, `agents/translator-he.md`, `agents/translator-en.md`, `agents/judge.md` — Agent role specifications.
- `versions/A/translator-fr.md`, `versions/A/translator-he.md`, `versions/A/translator-en.md` — Version A prompt bodies.
- `versions/B/translator-fr.md`, `versions/B/translator-he.md`, `versions/B/translator-en.md` — Version B structured CoT prompt bodies.
- `versions/judge.md` — Independent QA judge prompt body.
- `noise.py` — Deterministic character & word noise injector (`stdlib` only).
- `judge_tools.py` — Levenshtein similarity + local multilingual Cosine similarity (`uv run` inline deps).
- `run_loop.py` — Parallel isolated-context loop orchestrator (with JSONL full logging & CSV metrics).
- `plot.py` — Sensitivity plotter (`results/noise-A.png`).
- `confusion.py` — Confusion matrix evaluator (`results/confusion.md`, `results/confusion.png`).
- `ab_test.py` — Paired permutation A/B test (`results/ab.md`).
- `runs/t1-loop.md` — First blind loop + same-session context-leak comparison.
- `runs/log-A.jsonl`, `runs/log-B.jsonl` — Full intermediate system logs.
- `results/A.csv`, `results/B.csv`, `results/human.csv` — Experimental datasets and blind human labels.
- `evals.md` — Synthesis evaluation report.

### Bonus Assignment Deliverables (Part C, Section 16)
- `texts/t5.txt`, `texts/t6.txt` — Additional Psychology texts (`t6.txt` in Hebrew, running `HE -> EN -> FR -> HE`).
- Hebrew-loop support in `agents/`, `versions/A/`, `versions/B/`, `noise.py`, and `run_loop.py` (including safe resume across `seeds = 42, 43, 44` and 11 noise conditions `0%–50%` step `10%`).
- `results/noise-A.png` (and/or `noise-bonus.png`) updated with **`mean ± sd`** error bars across the 3 repeats.
- `results/human_a.csv`, `results/human_b.csv` (or combined blind labeling sheets covering $\ge 40$ rows rated independently by two raters).
- `agreement.py` + `results/agreement.md` — Raw % agreement and **Cohen's kappa ($\kappa$)**.
- `threshold.py` + `results/threshold.png` + `results/threshold.md` — Cosine threshold sweep (`0.60..0.95`), FP vs. FN curve, and justified optimal threshold for Psychology.
- Second single-variable A/B test outputs (e.g., `results/ab_test_2.md` and corresponding CSV/JSONL logs) with $H_0$, $p$-value, and effect size.
- Updated `evals.md` linking all artifacts, including full **10/90 audit** (tokens, cost, and minutes).
- `README.md` with clear documentation and screenshots stored in `screenshots/` (graphs, confusion matrices, threshold sweep, and orchestrator runs).
- Clean standalone GitHub repository `Evals-Bonus` (created/pushed only after explicit user approval).

---

## 6. Step-by-Step Implementation Checklist

### Phase 1: Project Setup & Environment Audit (STEP 1 — Complete)
- [x] Inspect current workspace directory (`Evals-Bonus`).
- [x] Read `evals-translation-loop-summary.pdf` thoroughly (Part B Sec. 15 & Part C Sec. 16).
- [x] Create required directory structure (`texts/`, `runs/`, `results/`, `versions/A/`, `versions/B/`, `agents/`, `screenshots/`, `docs/`).
- [x] Audit environment tools (`Python`, `uv`, `Git`, `Antigravity CLI`, `Claude Code CLI`) and document isolated agent execution options.
- [x] Write `PROJECT_PLAN.md`.
- [x] **Approval Gate:** Step 1 approved; Python dependencies and embedding model installation approved for Step 2.

### Phase 2A: Environment Setup & Embedding Model Installation (STEP 2 — Complete)
- [x] Pin Python 3.12 via `.python-version` and create reproducible `pyproject.toml` + `uv.lock` with `uv sync --python 3.12`.
- [x] Install and verify imports for all 7 required libraries (`sentence-transformers`, `rapidfuzz`, `numpy`, `pandas`, `matplotlib`, `scipy`, `scikit-learn==1.8.0`).
- [x] Download, cache, and verify offline loading of `paraphrase-multilingual-MiniLM-L12-v2` (dimension `384`).
- [x] Run 3-sentence Psychology semantic similarity smoke test (`Cosine(A, B) = 0.990587 > Cosine(A, C) = -0.059590`).
- [x] Document verified setup, versions, smoke test, and error resolutions in `docs/environment_setup.md`.
- [x] Create `.gitignore` excluding `.venv/`, `__pycache__/`, `.env`, keys/credentials, local model caches, and `evals-translation-loop-summary.pdf`.
- [x] Verify full bonus experimental design matrix (`6 texts × 11 noise conditions × 3 seeds = 198 loops/version`).
- [x] **Approval Gate:** Step 2 approved; proceeded to Step 3 (Psychology test set creation).

### Phase 2B: Psychology Test Set Creation & QA (STEP 3 — Complete)
- [x] Author all 6 synthetic Psychology texts (`texts/t1.txt`–`texts/t5.txt` in English, `texts/t6.txt` in Hebrew; 81–92 words each, UTF-8 without BOM, zero metadata/headings, fictional names only, zero invented citations).
- [x] Create `texts/manifest.json` with full metadata, translation routes (`EN -> FR -> HE -> EN` for `t1–t5`; `HE -> EN -> FR -> HE` for `t6`), word counts, and hard cases.
- [x] Document test set rationale, genres, translation challenges, exact hard cases, and QA review in `docs/test_set.md`.
- [x] Execute independent QA verification confirming all 6 files pass encoding, word-count, language, route, and verbatim hard-case checks.
- [x] **Approval Gate:** Step 3 approved; proceeded to Step 4 (translation agents & Version A prompts).

### Phase 2C: Antigravity-Native Translation Agents & Version A Prompts (STEP 4 — Revised & Complete)
- [x] Remove Claude-specific `.claude/` agent definitions so the project is 100% Antigravity-native (Gemini models only).
- [x] Create Antigravity-native translation agent definitions in `.agents/agents/translator-{fr,he,en}.md` and mirror them in `agents/translator-{fr,he,en}.md` using uniform `flash` tier and exact single-line Version A instructions.
- [x] Register `translator-fr`, `translator-he`, and `translator-en` natively via `define_subagent` (`EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false`).
- [x] Preserve exact Version A prompt bodies in `versions/A/translator-{fr,he,en}.md` and keep `versions/B/` empty.
- [x] Investigate available Gemini models/quotas, Dynamic Workflows (`run_workflow`), and Antigravity Python SDK (`google-antigravity`), distinguishing verified capabilities from assumptions requiring live testing.
- [x] Update `docs/agent_architecture.md` and `PROJECT_PLAN.md` with the Antigravity-only architecture, PDF comparison matrix, limitations, and quota/cost analysis.
- [x] Run structural QA verifying `.claude/` removal, valid YAML in `.agents/agents/` & `agents/`, exact Version A parity, empty `versions/B/`, cyclic EN/HE route coverage, and unmodified SHA-256 hashes for `texts/t1.txt`–`texts/t6.txt`.
- [x] **Approval Gate:** Revised Antigravity-only Step 4 architecture approved; proceeded to Step 5.

### Phase 2D: First Blind Loop & Context-Leakage Experiment (STEP 5 — Complete)
- [x] Execute 3-step blind isolated translation loop on `texts/t1.txt` (`0%` noise) using Antigravity `invoke_subagent` (`translator-fr` -> `translator-he` -> `translator-en`, uniform `flash` tier -> verified `gemini-4-hydrogen-tiered-high`).
- [x] Execute controlled same-session context-aware comparison (`same-session-translator`, Turn 1 `EN -> FR` exposure + Turn 2 `HE -> EN` on identical Blind Step 2 Hebrew output, same `gemini-4-hydrogen-tiered-high` model).
- [x] Audit all 4 `transcript.jsonl` logs confirming independent conversation IDs, zero workspace file-reading tool calls, exact model IDs, timestamps, and real token counts (`input_tokens`, `cache_read_tokens`, `output_tokens`).
- [x] Save all 5 unedited text sections in `runs/t1-loop.md` and complete telemetry in `runs/t1-loop-metadata.json`.
- [x] Compute exact local Cosine (`0.992940` blind vs. `0.990708` context-aware) and RapidFuzz Levenshtein (`0.862881` blind vs. `0.852941` context-aware) similarities and write full analysis in `docs/context_leakage_experiment.md`.
- [x] **Approval Gate:** Step 5 experiment results approved; proceeded to Step 6 (deterministic noise injector).

### Phase 3A: Deterministic Noise Injection (STEP 6 — Complete)
- [x] Implement `noise.py` ($\le 150$ lines, Python stdlib only, UTF-8 I/O, local `random.Random(seed)`): `char_noise` (English QWERTY + Hebrew SI-1452 keyboard neighbors, delete, adjacent swap), `word_noise` (English + Hebrew fixed unrelated vocabularies), `[0.0, 0.5]` level validation, and CLI (`uv run noise.py FILE --type char|word|none --level ... --seed ...`).
- [x] Write and pass full `unittest` suite in `tests/test_noise.py` (10/10 tests covering all 6 texts, levels `0%–50%`, seeds `42, 43, 44`, punctuation/digit preservation, EN/HE script integrity, invalid levels, empty input, CLI parity, and SHA-256 immutability of original texts).
- [x] Generate CLI demonstrations on `texts/t4.txt` and `texts/t6.txt` and save actual outputs + measured edit distances in `results/noise_examples.md`.
- [x] Document noise design, requested level vs. measured edit distance, 11 conditions, Hebrew extensions, and limitations in `docs/noise_design.md`.
- [x] **Approval Gate:** Step 6 noise injector approved; proceeded to Step 7 (`judge_tools.py` deterministic evaluation metrics).

### Phase 3B: Deterministic Evaluation Metrics (STEP 7 — Complete)
- [x] Implement `judge_tools.py` ($\le 150$ lines, PEP 723 `# /// script` metadata, UTF-8 I/O, single-load offline `paraphrase-multilingual-MiniLM-L12-v2` cache, RapidFuzz Levenshtein + unclamped Cosine similarity + Cosine distance + JSON CLI).
- [x] Calibrate on Lecturer's benchmark (`ORIG` vs `R1` = `0.7342 / 0.9838 / 0.0162`; `ORIG` vs `R3` = `0.7595 / 0.6845 / 0.3155`, matching PDF Table 2 to 2 decimal places).
- [x] Reproduce Step 5 `t1-loop.md` similarities to all 6 decimal places and benchmark `t4.txt` (English) & `t6.txt` (Hebrew) noise conditions (`seed = 42`), saving `results/metric_benchmarks.json` and `results/metric_benchmarks.md`.
- [x] Write `tests/test_judge_tools.py` and pass both Step 6 and Step 7 `unittest` suites (`21 / 21` tests).
- [x] Document metric formulas, empty-string policy, benchmark analysis, limitations, and rationale for an independent QA judge in `docs/evaluation_metrics.md`.
- [x] **Approval Gate:** Step 7 deterministic metrics approved; proceeded to Step 8 (independent Antigravity QA judge).

### Phase 3C: Independent QA Judge (STEP 8 — Complete)
- [x] Create `.agents/agents/judge.md`, `agents/judge.md`, and `versions/judge.md` and register native Antigravity subagent `judge` (`EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false`, Gemini `pro` tier -> verified exact model `gemini-helium-tiered-xhigh`, distinct from translators' `gemini-4-hydrogen-tiered-high`).
- [x] Implement strict validator `judge_validation.py` and mocked unit test suite `tests/test_judge_validation.py` (`9 / 9` tests).
- [x] Execute exactly 3 isolated live judge evaluations on Gemini `pro`: Lecturer `ORIG vs. R3` (`score: 1`, `meaning_preserved: false`, `names_ok: false`, `numbers_ok: true`, `negation_ok: false`, `invented: false`), Step 5 `t1` Blind Final (`score: 4`, `meaning_preserved: true`), and Step 5 `t1` Context-Aware Final (`score: 4`, `meaning_preserved: true`).
- [x] Audit all 3 judge `transcript.jsonl` logs (3 distinct conversation IDs, `0` file-read/shell tool calls, exact model & token telemetry) and validate all raw JSON responses against `judge_tools.py` within `tol = 1e-4`.
- [x] Save `results/judge_benchmarks.json`, `results/judge_benchmarks.md`, and `docs/judge_design.md` (documenting the coordinator-precomputed metric deviation from Section 15.8 & alignment with Section 15.9).
- [x] **Approval Gate:** Step 8 judge implementation approved; proceeded to Step 9 (automated experiment orchestrator).

### Phase 4A: Automated Experiment Orchestrator (STEP 9 — Complete)
- [x] Probe Antigravity `run_workflow` runtime (confirmed Python 3.14.5 auto-discovery bypassing Windows Store `python3` alias + `.venv/Scripts/python.exe` CPython 3.12.16 invocation with zero system changes).
- [x] Implement `run_loop.py` (139 lines, $\le 150$) and modular `orchestrator/` package (`grid.py`, `storage.py`, `runner.py`, `workflow_cli.py`) plus native Antigravity workflow `workflows/antigravity_workflow.py`.
- [x] Support `--version A|B` (cleanly rejecting missing Version B), `--grid classroom` (20 loops) & `--grid bonus` (198 loops, zero duplicates), `--workers 1..4`, `--resume`, `--dry-run`, `--max-loops`, EN/HE cyclic routes, atomic JSONL logging, authoritative 25-column UTF-8 CSV regeneration, corrupted-line recovery, prompt/model drift guards, and isolation/quota abort guards.
- [x] Write offline mocked unit test suite `tests/test_run_loop.py` (`9 / 9` tests; all `39 / 39` project tests passing).
- [x] Execute Part 9 limited live 1-loop integration test natively via `run_workflow` (`t4`, `word 0.4`, `seed 42`, `Version A`, `workers 1` → `cos=0.4555`, `lev=0.6152`, `judge_score=1`, `meaning_preserved=false`; verified `gemini-4-hydrogen-tiered-high` translators & `gemini-helium-tiered-xhigh` judge; `0` file/shell tools; `69% -> 67%` quota).
- [x] Document architecture, schemas, resume/parallelism, and limitations in `docs/experiment_orchestrator.md`.
- [x] **Approval Gate:** Step 9 orchestrator and integration test approved; proceeded to Step 10 (telemetry completion, controlled pilot batch, and evidence pipeline).

### Phase 4B: Telemetry Backfill, Controlled Pilot Batches & Live Parallel Verification (STEPS 10A & 10B — Complete; Full 33-Loop Pilot In Progress: `15 / 33`)
- [x] **STEP 10A:** Implemented `orchestrator/telemetry.py` + `tests/test_telemetry.py` (`5/5` tests), verified Step 9 integration-test telemetry backfill (0 LLM calls), hardened cross-process file locking in `orchestrator/storage.py` (`msvcrt.locking` / `fcntl.flock`), verified 33-loop `t1` pilot dry-run, completed sequential 5-loop batch (`workers = 1`, `seed 42`: `none 0.0`, `char 0.2/0.4`, `word 0.2/0.4`), and established permanent evidence policy (`docs/evidence_collection_policy.md`, `.agents/rules/evidence-policy.md`, `screenshots/INDEX.md`, `screenshots/evidence_manifest.json`).
- [x] **STEP 10B:** Verified existing 5 pilot runs and 28 pending keys; executed live two-worker parallel validation (`task-621`: `char 0.1` & `char 0.3`, `seed 42`, `workers = 2`, verified `62.83 s` temporal overlap) plus 4 additional bounded `workers = 2` batches (`task-631`, `task-640`, `task-649`, `task-658`: `10` new loops / `40` new live agent calls, Gemini quota `53% -> 48%`, `-5 pp`).
- [x] **STEP 10B Audit & Analysis:** Audited all `15 / 15` completed pilot runs (`15/15 VERIFIED` & `CLEAN_VERIFIED`, `60/60` unique CIDs, zero model drift, zero JSONL corruption), completed all 11 noise conditions for `seed 42` + 4 conditions for `seed 43`, updated `results/pilot-A.csv`, `results/pilot-A-audit.json`, `results/pilot-summary.md`, `docs/pilot_study.md`, and archived Step 10B sanitized evidence in `screenshots/evidence/step10b/`.
- [x] **Approval Gate:** Step 10B approved; remaining pilot loops integrated directly into Step 11 (Full Version A bonus experiment).

### Phase 4C & 5: Full Version A Bonus Experiment (STEP 11 — Complete: `198 / 198` Verified)
- [x] Safely imported all `15` verified pilot loops into `runs/log-A.jsonl`, `results/A.csv`, and `results/A-audit.json` with explicit provenance (preserving `runs/log-pilot-A.jsonl` & `results/pilot-A*` untouched).
- [x] Fixed synchronous subprocess event-loop bottleneck in `workflows/antigravity_workflow.py` using `asyncio.to_thread(_call_venv, ...)` (verified by `test_workflow_uses_asyncio_to_thread_and_preserves_write_lock`).
- [x] Validated live 4-worker execution (`task-717`: `4` loops in `46.66 s`) and ran 3 additional `workers = 4` batches (`task-727`, `task-736`, `task-745`: `18` new loops in `370.86 s`, `0` failures, completing `100%` of `texts/t1.txt` = `33 / 33` loops across all 11 conditions × 3 seeds).
- [x] Resumed Version A bonus execution from checkpoint (`33 / 198`) across 11 bounded `workers = 4` batches (`task-44..task-124`: `128` new loops in `2,629.48 s`, `0` failures, pausing at `41%` quota), then resumed under the updated `10%` safety floor across 5 bounded `workers = 4` batches (`task-171..task-203`: final `37` loops — remaining `4` `t5` + all `33` Hebrew `t6` `HE -> EN -> FR -> HE` loops — in `909.89 s`, finishing with `15%` Gemini quota remaining).
- [x] Audited all `198 / 198` completed runs (`198/198 VERIFIED` & `CLEAN_VERIFIED`, `792/792` unique isolated CIDs, unchanged models `gemini-4-hydrogen-tiered-high` / `gemini-helium-tiered-xhigh`, `0` corrupted JSONL lines, `2` transparently logged `>400 char` judge validation retries on `t6 char 0.4 s44` excluded from CSV) and completed `20 / 20` (`100%`) of the Classroom Grid subset in `results/classroom-A.csv` & `results/classroom-A-summary.md` (`source_provenance = reused_from_bonus_log_A`, `0` duplicate LLM calls).
- [x] Completed all `198 / 198` Version A bonus loops (`t1–t5` English `EN -> FR -> HE -> EN` + `t6` Hebrew `HE -> EN -> FR -> HE`; `0` pending; ready for Step 12 upon user approval).
- [x] **STEP 12:** Validated complete 198-loop Version A bonus & 20-loop classroom datasets (`0` additional LLM calls), implemented `plot.py` generating 9 publication-quality 300-DPI figures (`results/figures/fig01`–`fig08` + canonical `results/noise-A.png`), and authored `results/version_A_analysis.md` (character vs. word noise, 27 high-cosine failures, primary vs. 3-refusal sensitivity analysis, Hebrew terminology drift, and audited 5,990,909-token telemetry).
- [x] **STEP 16 (Preparation Only — Zero Live LLM Calls):** Verified human rating SHA-256 hashes (`59b94183...`, byte-identical, preserved unmodified), created Version B structured Psychology-aware prompts (`versions/B/translator-{fr,he,en}.md` + `.agents/agents/translator-{fr,he,en}-b.md` + `agents/translator-{fr,he,en}-b.md`) and A/B Test 2 Judge Flash spec (`.agents/agents/judge-flash.md`, byte-identical rubric body to `versions/judge.md`), verified zero-LLM dry-runs (`66` bonus `seed=42` loops + `20` classroom loops), designed A/B Test 1 (`N = 66`, embedding `20/20` classroom pairs) and A/B Test 2 (`N = 48` human-evaluated pairs: Judge Pro vs. Judge Flash) in `docs/ab_experiment_design.md`, implemented & unit-tested `ab_test.py` (paired permutation `10,000` flips `seed=0`, Cohen's $d_z$, bootstrap 95% CI, paired $t$, Wilcoxon, McNemar, Holm–Bonferroni; `tests/test_ab_test.py`, `49/49` runnable offline tests passing), and estimated empirical token/time/quota requirements (`312` new calls, `~35–40 pp` out of `88%` Gemini quota available).
- [x] **STEP 17 — Live A/B Test 1 Execution (`Version B`, `N = 66` paired loops):** Executed all `66 / 66` Version B translation loops (`t1–t6 × 11 conditions × seed 42`, reusing matching Version A rows, embedding all `20 / 20` classroom pairs) across 9 bounded parallel batches (`workers = 4`, `0` failures, `2,044.28 s` wall time, Gemini quota `100% → 53%`), audited `66/66 VERIFIED` & `CLEAN_VERIFIED` (`264` unique CIDs, `0` overlap, `1,120,492` input / `52,691` cache / `1,311,500` output tokens in `results/B-audit.json` & backfilled `results/B.csv` + `results/classroom-B.csv`).
- [x] **STEP 17 — Live A/B Test 2 Execution (`Judge Flash`, `N = 48` human-rated pairs):** Executed all `48 / 48` independent Flash judge calls (`P01–P48`, reusing Pro judge results, strictly blinded from human labels) across 3 bounded parallel batches (`workers = 4`, `0` failures, `148.98 s` wall time, Gemini quota `53% → 42%`), audited `48/48 VERIFIED`, `CLEAN_VERIFIED`, & `BLINDED_VERIFIED` (`48` unique CIDs, `0` overlap, `236,472` input / `97,501` output tokens in `results/ab2-audit.json` & backfilled `results/ab2_judge_flash.csv`).

### Phase 6: Human Validation, Threshold Sweep & Statistical Analysis (STEPS 12–17 Complete)
- [x] Generated reproducible stratified 48-pair blinded human evaluation sheets (`results/human_rater_A.csv`, `results/human_rater_B.csv`, `seed=2026`, anonymous `P01`–`P48`, blank ratings, zero condition/score leakage), separate key (`results/human_eval_key.csv`), and protocol (`docs/human_rating_instructions.md`).
- [x] **STEP 13:** Verified all 198 Version A results, 20 classroom subset results, 10 PNG graphs, and 72 existing manifest evidence files remain intact; implemented offline generator `build_rating_forms.py` and created two independent, strictly blinded, 100% offline HTML rating forms (`human_eval/rater_A_form.html`, `human_eval/rater_B_form.html`) displaying one pair at a time with English LTR + Hebrew RTL rendering, Yes/No controls, optional notes, progress out of 48, isolated `localStorage` auto-save + portable JSON/CSV save-and-resume, cross-rater import blocking, and exact UTF-8 BOM CSV export matching `agreement.py` and `threshold.py`; verified via clearly marked synthetic fixtures and Node.js inline-JS runtime tests (`tests/test_rating_forms.py`).
- [x] Collected genuine blind `yes`/`no` ratings (`results/human_rater_A.csv`, `results/human_rater_B.csv`: `48/48` valid pairs each, byte-identical `SHA-256: 59b94183...`, preserved completely unmodified and documented transparently without assuming independent rater provenance).
- [x] Implemented and unit-tested `agreement.py` (inter-rater % agreement, Cohen's $\kappa$, human-vs-judge & human-vs-cosine confusion matrices + heatmap PNG; strictly refuses blank sheets) and `threshold.py` (cosine sweep `0.60..0.95`, FP/FN + Accuracy/Precision/Recall/F1 curves, asymmetric cost weighting; strictly refuses blank sheets).
- [x] **STEPS 14 & 15:** Executed `agreement.py`, `threshold.py`, and `plot_human_eval.py` on genuine completed human ratings (`N = 48`): observed `100.0%` inter-rater agreement (`13` Both Yes, `35` Both No, `0` disagreements, Cohen's $\kappa = 1.0000$), LLM Judge vs. Human `87.5%` accuracy / `68.4%` precision / `100.0%` recall / $\kappa = 0.7236$ (`TP=13, FP=6, FN=0, TN=29`, all 6 FPs having `judge_score=3` and `names_ok=False`), Baseline Cosine $\ge 0.85$ `68.8%` accuracy / `15` FP / $\kappa = 0.4194$, and calibrated Psychology cosine threshold `τ = 0.95` (`TP=10, FP=3, FN=3, TN=32`, `87.5%` accuracy, `76.9%` precision/recall/F1, $\kappa = 0.6835$, minimizing weighted cost across all tested FP:FN ratios `1:1`–`5:1`); generated `results/agreement.md`, `results/threshold.md`, `results/human_evaluation_analysis.md`, `results/confusion.png`, `results/threshold.png`, `results/human_inter_rater_confusion.png`, `results/human_vs_ai_confusion.png`, and `results/threshold_sensitivity.png`, and archived Step 14–15 evidence in `screenshots/evidence/step14_15/`.
- [x] **STEP 17 — Statistical Analysis, Graphs & Evidence:** Ran `ab_test.py` (`10,000` paired sign-flip permutations, `seed = 0`, Holm–Bonferroni correction) via `analyze_ab_experiments.py` and generated 300-DPI figures (`plot_ab_results.py` → `results/ab1_prompt_comparison.png`, `results/ab2_judge_comparison.png`), reports (`results/ab.md`, `results/ab_classroom.md`, `results/ab_test_2.md`, `results/ab_experiments_analysis.md`), and JSON summaries (`results/ab_test_1_n66.json`, `results/ab_test_1_classroom_n20.json`, `results/ab_test_2_n48.json`, `results/ab_step17_summary.json`):
  - **A/B Test 1 (`N = 66`):** Improvement **not proven** (`judge_score` diff `+0.0758`, 95% CI `[-0.0455, +0.2121]`, $d_z = +0.142$, one-sided $p = 0.1841$, Holm $p = 0.7363$; `meaning_preserved` `42.4%` vs `42.4%`; `+36.8%` output tokens). Nested classroom subset (`N = 20`, not independent): `+0.2500`, $d_z = +0.454$, $p = 0.0605$, Holm $p = 0.2420$ (still not proven).
  - **A/B Test 2 (`N = 48`):** **Statistically significant** strictly unidirectional upward bias in Judge Flash (`+0.3125`, 95% CI `[+0.1875, +0.4375]`, $d_z = +0.667$, two-sided $p = 0.0002$, Holm $p = 0.0006$; `15` higher / `33` tied / `0` lower), doubling false positives vs. humans (`6 → 12`, dropping human accuracy `87.5% → 75.0%` and $\kappa = 0.7236 → 0.5094$; exact McNemar $p = 0.03125$).
  - Passed `50 / 50` runnable offline unit tests and archived 14 sanitized Step 17 artifacts in `screenshots/evidence/step17/` (`111 / 111` total verified manifest files).

### Phase 7: Audit, Reporting, Screenshots & Final Packaging (Complete — Ready for Final User Approval)
- [x] Computed complete deduplicated **10/90 audit** (`compute_10_90_audit.py` → `results/audit_10_90.md`, `results/audit_10_90.json`: `1,118` unique verified calls, `4,703,756` input / `272,730` cache-read / `4,192,932` output = `8,896,688` non-cached tokens, `276.28` cumulative agent minutes; unforced Product vs. Eval ratios + codebase LOC audit).
- [x] Authored comprehensive root synthesis report **`evals.md`** linking all tables, 300-DPI figures, human validation, threshold calibration, both A/B experiments, 10/90 audit, approved Antigravity adaptation, and limitations.
- [x] Authored publication-ready **`README.md`** with architecture diagram, `uv`/Antigravity reproduction commands, embedded relative graphs, findings, 10/90 summary, and limitations.
- [x] Created item-by-item final assignment compliance audit in **`docs/final_submission_checklist.md`** (mapping every Classroom Part B & Bonus Part C requirement with honest status labels and manual GUI screenshot list).
- [x] Archived Phase 7 sanitized evidence in `screenshots/evidence/phase7/`, updated `screenshots/INDEX.md` and `screenshots/evidence_manifest.json`, scrubbed all remaining personal user-home paths across documentation, verified `0` broken links, `0` exposed credentials, `50/50` offline tests passing, and complete GitHub readiness (awaiting final user approval before `git push`).
- [ ] Initialize Git repository and push to new standalone GitHub repo `Evals-Bonus` (only upon explicit user instruction).

---

## 7. Permanent Evidence & Screenshot Collection Policy

Full specification: `docs/evidence_collection_policy.md` (enforced automatically across sessions via `.agents/rules/evidence-policy.md`).

For **every future step** of `Evals-Bonus`:
1. Automatically collect genuine screenshots (`screenshots/stepNN/`) and/or sanitized textual/JSON/Markdown fallback evidence (`screenshots/evidence/stepNN/`).
2. Update `screenshots/INDEX.md` and `screenshots/evidence_manifest.json` immediately and verify zero broken file references.
3. Preserve actual terminal outputs, experimental logs/CSVs, audited agent telemetry, generated Matplotlib graphs, and unit test outputs.
4. Record unavailable or unsupported screenshots transparently as `Missing evidence` — never fabricate screenshots or synthetic terminal renders, never rerun LLM experiments solely for screenshots, and never ask the student to capture screenshots manually.
5. Scrub all personal filesystem paths (`C:\Users\<user>\`), credentials, API keys, and unrelated chat data from all GitHub-bound artifacts, and prepare repository-relative Markdown paths for the final `README.md`.
