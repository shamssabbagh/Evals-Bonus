# Evals-Bonus — Multi-Agent Translation Loop Evaluation (Psychology Domain)

> **Course:** *AI Agents and Vibe Coding* — Dr. Yoram Segal (*Evaluating AI Agents with the Translation Loop*, Classroom Part B + Bonus Part C)  
> **Domain:** Psychology (5 English + 1 Hebrew synthetic vignettes with factual, clinical, numerical, negation, and idiomatic hard cases)  
> **Platform (Lecturer-Approved Adaptation):** **Google Antigravity** native isolated subagents & dynamic workflows (`Gemini Flash` translators / `Gemini Pro` independent QA judge; zero Claude Code; zero paid external APIs)

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](#installation-uv)
[![uv Managed](https://img.shields.io/badge/Package%20Manager-uv-purple.svg)](#installation-uv)
[![Verified Calls](https://img.shields.io/badge/Verified%20Live%20Calls-1%2C118-brightgreen.svg)](#1090-resource-audit-summary)
[![Offline Unit Tests](https://img.shields.io/badge/Offline%20Tests-50%2F50%20Passing-success.svg)](#reproduction-instructions-google-antigravity--uv)

---

## 1. Project Overview & Main Research Questions

Because large language models sample probabilistically, a single clean translation run can look flawless while silent meaning-breaking errors (flipped negations, altered researcher/patient names, distorted clinical statistics, or hallucinations) slip past simple metrics. This repository implements and rigorously evaluates a **three-agent isolated round-trip translation loop** (`EN → FR → HE → EN` for English texts; `HE → EN → FR → HE` for Hebrew text) across **1,118 deduplicated, transcript-verified Antigravity subagent calls**.

**Main Research Questions:**
1. **Noise Sensitivity (RQ1):** How do controlled character-level vs. word-level input perturbations (`0%–50%`, `11` conditions × `3` seeds, `N = 198` Version A loops) degrade round-trip fidelity across English and Hebrew Psychology texts?
2. **Metric Validity & Threshold Calibration (RQ2):** How well do Levenshtein similarity, local multilingual Cosine similarity (`paraphrase-multilingual-MiniLM-L12-v2`), and an independent LLM Judge align with blinded human ratings (`N = 48` pairs), and what cosine threshold best matches Psychology error costs?
3. **A/B Test 1 — Translator Prompts (RQ3):** Do structured Psychology-aware prompts (`Version B`) outperform minimal baseline prompts (`Version A`) across `N = 66` matched loops (and the nested `N = 20` classroom subset)?
4. **A/B Test 2 — Judge Models (RQ4):** Does replacing the independent `Pro` judge with a same-tier `Flash` judge bias scores or degrade alignment with human judgment on `N = 48` identical pairs?
5. **10/90 Audit (RQ5):** What share of live calls, tokens, execution time, and engineering code goes into building the minimal product vs. evaluating it?

For the complete academic synthesis, see **[evals.md](evals.md)** and the full assignment mapping in **[docs/final_submission_checklist.md](docs/final_submission_checklist.md)**.

---

## 2. System Architecture

Each translation step and QA evaluation runs inside a **fresh, single-use Antigravity subagent conversation** (`EnableWriteTools=false`, `0` workspace file or shell tools verified across every transcript), preventing context leakage between source and target steps.

```mermaid
flowchart LR
    SRC["Source Text<br/>(t1–t5 EN / t6 HE)"] --> NOISE["noise.py<br/>(Deterministic seed 42/43/44;<br/>char or word 0%–50%)"]
    NOISE --> T1["Step 1 Translator<br/>(Isolated Flash Subagent)<br/>EN→FR or HE→EN"]
    T1 --> T2["Step 2 Translator<br/>(Isolated Flash Subagent)<br/>FR→HE or EN→FR"]
    T2 --> T3["Step 3 Translator<br/>(Isolated Flash Subagent)<br/>HE→EN or FR→HE"]
    SRC --> METRICS["judge_tools.py (Local CPU)<br/>RapidFuzz Levenshtein +<br/>MiniLM-L12-v2 Cosine"]
    T3 --> METRICS
    SRC --> JUDGE["Independent QA Judge<br/>(Isolated Pro Subagent)<br/>Closed 5-Check Rubric + 1–5"]
    T3 --> JUDGE
    METRICS --> JUDGE
    JUDGE --> VAL["judge_validation.py<br/>Strict JSON & Metric Check"]
    VAL --> LOGS["runs/log-*.jsonl + results/*.csv<br/>+ Transcript Telemetry Audit"]
```

### Agent Specifications (Antigravity-Native)
| Agent | Location | Model Tier (Verified Exact Model) | Role & Isolation Boundary |
|---|---|---|---|
| `translator-fr` / `translator-fr-b` | `.agents/agents/` & `agents/` | `flash` (`gemini-4-hydrogen-tiered-high`) | English → French (Version A basic / Version B structured). Sees only single input text. |
| `translator-he` / `translator-he-b` | `.agents/agents/` & `agents/` | `flash` (`gemini-4-hydrogen-tiered-high`) | French → Hebrew (Version A / Version B). Never sees original English or Step 3. |
| `translator-en` / `translator-en-b` | `.agents/agents/` & `agents/` | `flash` (`gemini-4-hydrogen-tiered-high`) | Hebrew → English (Version A / Version B). Never sees original source text. |
| `judge` | `.agents/agents/judge.md` | `pro` (`gemini-helium-tiered-xhigh`) | Independent QA Judge. Sees ONLY `ORIGINAL`, `FINAL`, and `judge_tools.py` metrics; never translates or sees intermediate steps. |
| `judge-flash` | `.agents/agents/judge-flash.md` | `flash` (`gemini-4-hydrogen-tiered-high`) | A/B Test 2 comparator judge. Byte-identical rubric to `versions/judge.md`; strictly blinded from human labels. |

---

## 3. Repository Structure

```text
Evals-Bonus/
├── evals.md                          # Unified final evaluation report (main academic deliverable)
├── README.md                         # Project overview, findings, graphs, and reproduction guide
├── PROJECT_PLAN.md                   # Complete phased execution checklist (Steps 1–17 + Phase 7)
├── pyproject.toml / uv.lock          # Reproducible Python 3.12 dependency specification
├── .agents/agents/ & agents/         # Antigravity-native translator & judge agent definitions
├── versions/
│   ├── A/                            # Baseline one-line translator prompts (preserved immutable)
│   ├── B/                            # Structured Psychology-aware translator prompts
│   └── judge.md                      # Closed 5-check QA judge rubric prompt
├── texts/                            # 6 synthetic Psychology texts (t1–t5 EN, t6 HE) + manifest.json
├── noise.py                          # Deterministic char/word noise injector (<=150 lines, stdlib)
├── judge_tools.py                    # Local RapidFuzz Levenshtein + MiniLM-L12-v2 Cosine (<=150 lines)
├── judge_validation.py               # Strict judge JSON & metric tolerance validator
├── run_loop.py & orchestrator/       # Grid scheduling, atomic JSONL/CSV storage, locking & transcript audits
├── workflows/                        # Native Antigravity run_workflow pipelines (A/B Test 1 & 2)
├── human_eval/ & build_rating_forms.py # Offline blinded HTML rating forms (EN LTR + HE RTL, save/resume)
├── agreement.py / threshold.py       # Human agreement (Cohen's kappa), confusion matrices & cosine sweep
├── ab_test.py / analyze_ab_experiments.py # Paired permutation tests (10,000, seed=0), d_z, CI, Holm-Bonferroni
├── plot.py / plot_human_eval.py / plot_ab_results.py # 300-DPI visualization scripts
├── compute_10_90_audit.py            # Deduplicated conversation_id 10/90 resource & codebase audit
├── runs/                             # Full raw intermediate JSONL logs & Step 5 t1-loop.md
├── results/                          # All CSV datasets, audit JSONs, Markdown reports & 300-DPI PNGs
├── docs/                             # Architecture, test set, noise, metrics, A/B design & compliance checklist
├── screenshots/                      # Evidence index, manifest JSON & sanitized step01–step17/phase7 archives
└── tests/                            # Offline unit test suites (8 modules; 50/50 runnable sandbox tests pass)
```

---

## 4. Installation (`uv`)

Requires **Python 3.12** and **[uv](https://docs.astral.sh/uv/)**:

```powershell
# 1. Create and sync the reproducible Python 3.12 virtual environment
uv sync --python 3.12

# 2. Pre-download and cache the local multilingual embedding model (~470 MB, 384-dim)
uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2'); print('MODEL READY')"
```

---

## 5. Reproduction Instructions (Google Antigravity + `uv`)

All offline analyses, graphs, statistical tests, and unit tests reproduce deterministically with **zero LLM calls**:

```powershell
# Inspect noise injection (deterministic, seed 42)
uv run noise.py texts/t4.txt --type char --level 0.2 --seed 42
uv run noise.py texts/t6.txt --type word --level 0.2 --seed 42

# Compute deterministic Levenshtein & local Cosine similarity on any two text files
uv run judge_tools.py texts/t1.txt texts/t1.txt

# Preview experiment schedules without invoking any live models
uv run python run_loop.py --version A --grid bonus --workers 4 --dry-run
uv run python run_loop.py --version B --grid bonus --seed 42 --workers 4 --dry-run
uv run python run_loop.py --version B --grid classroom --workers 4 --dry-run

# Regenerate all Version A graphs (results/noise-A.png & results/figures/fig01–fig08.png)
uv run python plot.py

# Re-run Human Agreement, Cosine Threshold Calibration (0.60–0.95) & Human-Eval plots
uv run python agreement.py --consensus-mode agreed_only
uv run python threshold.py --consensus-mode agreed_only
uv run python plot_human_eval.py

# Re-run Controlled A/B Test 1 (N=66 & nested N=20), A/B Test 2 (N=48), A/B graphs & 10/90 Audit
uv run python analyze_ab_experiments.py
uv run python plot_ab_results.py
uv run python compute_10_90_audit.py

# Run offline unit test suites
uv run python -m unittest tests.test_ab_test tests.test_rating_forms tests.test_agreement_and_threshold tests.test_judge_validation tests.test_noise tests.test_run_loop tests.test_telemetry -v
```

**Re-executing Live Multi-Agent Runs in Google Antigravity:**  
Live translation loops and judge evaluations execute natively inside Google Antigravity via `run_workflow` using [workflows/antigravity_workflow.py](workflows/antigravity_workflow.py) (with `args={"version": "A"|"B", "grid": "bonus"|"classroom", "workers": 4, "resume": True, "max_loops": 8}`) and [workflows/ab_test2_judge_workflow.py](workflows/ab_test2_judge_workflow.py) (for Judge Flash on `P01–P48`), after registering the subagents in `.agents/agents/`. Checkpoint/resume automatically skips already-completed keys in `runs/log-*.jsonl`.

---

## 6. Main Experimental Findings & Key Graphs

### 6.1 Version A Sensitivity (`N = 198` Bonus / `N = 20` Classroom)
- **Word noise destroys meaning immediately (`0.0%` preserved across all `90` word-noise runs, mean judge `1.10`)**, whereas character noise degrades gradually (`68.9%` preserved across `90` char runs, mean judge `2.91`).
- **27 High-Cosine Failures (`13.6%`):** Twenty-seven runs scored `cosine >= 0.85` yet failed independent Pro Judge `meaning_preserved`, mostly due to corrupted proper names (`81.5%`), invented claims (`51.9%`), and flipped negations (`33.3%`).
- **Hebrew `50%` Char Refusals:** All `3` seeds of `t6 char 50%` triggered explicit meta-refusals (`cosine = -0.0017` to `0.1271`); excluding them in sensitivity analysis lifts `char 50%` cosine from `0.7282` to `0.8618`.

![Version A Noise Sensitivity](results/noise-A.png)

### 6.2 Human Evaluation & Cosine Threshold Calibration (`N = 48` Blinded Pairs)
- **Human Sheets & Provenance Note:** Both [results/human_rater_A.csv](results/human_rater_A.csv) and [results/human_rater_B.csv](results/human_rater_B.csv) completed `48/48` pairs (`13` Yes / `35` No, `100.0%` agreement, Cohen's $\kappa = 1.0000$). Programmatic SHA-256 verification confirmed both CSVs are byte-identical (`59b94183...`); both are preserved unmodified and independent dual-rater provenance is **not** assumed.
- **Evaluator Alignment vs. Human Labels:**
  - **Independent Judge Pro:** **`87.5%` accuracy** (`TP=13, FP=6, FN=0, TN=29`, F1 `0.8125`, $\kappa = 0.7236$). All `6` FPs had `judge_score = 3` and `names_ok = False`.
  - **Baseline Cosine ($\ge 0.85$):** **`68.8%` accuracy** (`TP=13, FP=15, FN=0, TN=20`, F1 `0.634`, $\kappa = 0.4194$).
  - **Calibrated Psychology Cosine ($\tau = 0.95$, in-sample):** Cuts False Positives by **80%** (`15 → 3`), reaching **`87.5%` accuracy** (`TP=10, FP=3, FN=3, TN=32`, F1 `0.769`, $\kappa = 0.6835$) and minimizing weighted cost across all tested FP:FN ratios (`1:1`–`5:1`). Even above `0.95`, a direct negation flip (`P43`, `cos = 0.9919`) survives—proving cosine alone cannot replace rubric judging.

![Human vs AI Confusion Matrices](results/confusion.png)

![Cosine Threshold Sweep](results/threshold.png)

### 6.3 Controlled A/B Experiments (`10,000` Paired Permutations, `seed = 0`)
- **A/B Test 1 — Translator Prompts (Version A vs. Version B):**
  - **Extended (`N = 66`):** `judge_score` diff = `+0.0758` (`95% CI [-0.0455, +0.2121]`, $d_z = +0.142$, one-sided $p = 0.1841$, Holm $p = 0.7363$); `meaning_preserved` unchanged at `42.4%` (`28/66`) in both arms.
  - **Nested Classroom Subset (`N = 20`, not an independent replication):** `judge_score` diff = `+0.2500` ($d_z = +0.454$, one-sided $p = 0.0605$, Holm $p = 0.2420$); `meaning_preserved` unchanged at `55.0%` (`11/20`).
  - **Verdict:** **Improvement is not proven**, while Version B consumed **`+36.8%` more output tokens** and triggered `2` faithful refusals at `50%` char noise.

![A/B Test 1 Prompt Comparison](results/ab1_prompt_comparison.png)

- **A/B Test 2 — Judge Models (Judge Pro vs. Judge Flash, `N = 48`):**
  - **Primary Endpoint (`judge_score`):** Judge Flash scored **strictly higher than Judge Pro on `15/48` pairs, tied on `33/48`, and lower on `0/48`** — mean diff = **`+0.3125`** (`95% CI [+0.1875, +0.4375]`, $d_z = +0.667$, two-sided $p = 0.0002$, **Holm $p = 0.0006 < 0.05$** → **Reject $H_0$**).
  - **Secondary Human Alignment (`meaning_preserved` / `judge_match_human`):** Flash's `6` extra `True` calls (`19 → 25`) were all False Positives against humans, doubling FPs (`6 → 12`) and dropping human accuracy from `87.5%` ($\kappa = 0.7236$) to `75.0%` ($\kappa = 0.5094$). While raw permutation ($p = 0.0284 / 0.0316$) and exact McNemar ($p = 0.03125$) were $< 0.05$, these secondary differences **did not remain significant after Holm–Bonferroni correction (`p_holm = 0.0568`)**.

![A/B Test 2 Judge Model Comparison](results/ab2_judge_comparison.png)

---

## 7. 10/90 Resource Audit Summary

Across the entire project, **`1,118` unique deduplicated live Antigravity calls** (`850` Flash + `268` Pro) consumed **`4,703,756` input tokens**, **`272,730` cache-read tokens** (reported separately, never double-counted), **`4,192,932` output tokens** (`8,896,688` non-cached total), **`276.28` cumulative agent minutes** (`16,576.85 s`), and **`114.74` actual wall-clock minutes** (`6,884.68 s`, `2.41×` effective parallelism) under Antigravity's subscription Gemini quota (`$0` paid external APIs; per-token USD cost unavailable/not billed):

| Perspective (Unforced Measured Split) | Product Share | Evaluation Share |
|---|---:|---:|
| **Lecturer Sec. 15.13 Split** *(Single-seed V.A translators `198` calls vs. all testing `920` calls)* | `17.7%` calls (`16.5%` non-cached tokens) | **`82.3%` calls (`83.5%` non-cached tokens)** |
| **Clean `0%`-Noise Baseline Product** *(`18` calls vs. `1,100` eval calls)* | `1.6%` calls (`1.2%` non-cached tokens) | **`98.4%` calls (`98.8%` non-cached tokens)** |
| **Repository Codebase Engineering** *(Minimal translator agents vs. eval/test/analysis code)* | `0.7%` (`63` non-empty lines) | **`99.3%` (`8,703` non-empty lines)** |

Full breakdown: **[results/audit_10_90.md](results/audit_10_90.md)** and **[results/audit_10_90.json](results/audit_10_90.json)**.

---

## 8. Detailed Reports, Evidence & Screenshots

- **Primary Synthesis & Compliance:** [evals.md](evals.md) | [docs/final_submission_checklist.md](docs/final_submission_checklist.md) | [PROJECT_PLAN.md](PROJECT_PLAN.md)
- **Detailed Analytical Reports:** [results/version_A_analysis.md](results/version_A_analysis.md) | [results/human_evaluation_analysis.md](results/human_evaluation_analysis.md) | [results/ab_experiments_analysis.md](results/ab_experiments_analysis.md) | [results/audit_10_90.md](results/audit_10_90.md)
- **Design Documentation:** [docs/test_set.md](docs/test_set.md) | [docs/agent_architecture.md](docs/agent_architecture.md) | [docs/context_leakage_experiment.md](docs/context_leakage_experiment.md) | [docs/noise_design.md](docs/noise_design.md) | [docs/evaluation_metrics.md](docs/evaluation_metrics.md) | [docs/judge_design.md](docs/judge_design.md) | [docs/experiment_orchestrator.md](docs/experiment_orchestrator.md) | [docs/ab_experiment_design.md](docs/ab_experiment_design.md)
- **Evidence & Screenshots:** All **`120` verified evidence artifacts** (`2` genuine live OS terminal screenshots + `118` sanitized execution logs, transcript audits, JSON outputs, and 300-DPI graphs) are indexed in [screenshots/INDEX.md](screenshots/INDEX.md) and [screenshots/evidence_manifest.json](screenshots/evidence_manifest.json).

### Live Execution Run Screenshots

**Completed Experiment Runs & Saved Logs (Version A `198/198`, Version B `66/66`, Judge Flash `48/48`):**

![Completed Experiment Summaries and Saved Execution Logs](screenshots/manual/01_orchestrator_run.png)

**Final A/B Statistical Results & Deduplicated 10/90 Resource Audit:**

![Final A/B Statistical Results and 10/90 Audit](screenshots/manual/02_stats_and_audit_run.png)

---

## 9. Key Limitations

1. **Small Synthetic Corpus (`6` texts):** Results reflect `6` synthetic Psychology passages (`5` EN, `1` HE) repeated across synthetic noise conditions and cannot be generalized to clinical records or unsupervised psychological care.
2. **Human Rating Provenance:** `results/human_rater_A.csv` and `results/human_rater_B.csv` are byte-identical (`SHA-256: 59b94183...`); independent dual-rater reliability is therefore not claimed.
3. **In-Sample Threshold Calibration & Single-Seed A/B 1:** $\tau = 0.95$ was calibrated in-sample on `N = 48` pairs without an external holdout; A/B Test 1 used `seed = 42` with `N = 20` nested inside `N = 66`.
4. **Native GUI Screenshots:** Headless automation cannot capture Antigravity desktop UI windows without risking personal path exposure; genuine 300-DPI plots and verified transcript audits are archived in `screenshots/evidence/`.
