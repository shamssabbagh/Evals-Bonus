# Automated Experiment Orchestrator — Design & Verification

**Specification Reference:** `evals-translation-loop-summary.pdf` (Part B Sec. 15.9, Part C Sec. 16.2)  
**Main Entry Point:** [`run_loop.py`](../run_loop.py) (139 lines, strictly $\le 150$)  
**Supporting Modules:** [`orchestrator/grid.py`](../orchestrator/grid.py), [`orchestrator/storage.py`](../orchestrator/storage.py), [`orchestrator/runner.py`](../orchestrator/runner.py), [`orchestrator/workflow_cli.py`](../orchestrator/workflow_cli.py)  
**Antigravity Native Workflow:** [`workflows/antigravity_workflow.py`](../workflows/antigravity_workflow.py)  
**Offline Tests:** [`tests/test_run_loop.py`](../tests/test_run_loop.py)  
**Live Integration Test:** [`runs/integration-test-t4-word40.jsonl`](../runs/integration-test-t4-word40.jsonl), [`results/integration-test-t4-word40.csv`](../results/integration-test-t4-word40.csv), [`results/integration-test-t4-word40-audit.json`](../results/integration-test-t4-word40-audit.json)

---

## 1. Experiment Architecture & Actual Antigravity Execution Mechanism

### 1.1 Empirical Runtime Discovery (Part 1)
- **Antigravity Dynamic Workflows (`run_workflow`)** was empirically verified to run natively on this Windows machine without modifying system configuration or security policies:
  - Although `python3.exe` on `PATH` points to the broken Windows Store alias, Antigravity's `run_workflow` host automatically discovered standalone Python 3.14.5 (`<USER_HOME>/AppData\Local\Programs\Python\Python314\python.exe`).
  - From inside `workflows/antigravity_workflow.py`, deterministic Python 3.12 tasks (`noise.py`, `judge_tools.py`, `judge_validation.py`, `ExperimentStore`) execute cleanly by invoking our locked virtual environment directly: `.venv/Scripts/python.exe -m orchestrator.workflow_cli <prepare|metrics|finalize>` (`CPython 3.12.16`, zero downloads).
  - Live isolated Gemini agents execute natively through Antigravity's `agent(prompt, schema, role, type_name, model)` and `parallel(batch, fn)` primitives (`model="flash"` for translators, `model="pro"` for judge).
- **Standalone Python Boundary (No Invented Bridge):**
  - `uv run python run_loop.py ... --dry-run` validates prompts, builds grids, inspects resume checkpoints, and prints the exact execution plan and `workflow_args` with zero inference calls.
  - Standalone `run_loop.py` **cannot** call Antigravity agents directly outside the Antigravity host; invoking it without `--dry-run` prints the exact `run_workflow` invocation arguments rather than fabricating a CLI/API bridge or using external paid APIs.

---

## 2. Experimental Grids & Language Routes

### 2.1 Classroom Grid (`--grid classroom` — Exact `20` Loops)
- **Texts (`4`):** `t1`, `t2`, `t3`, `t4` (all English)
- **Conditions (`5`):** `none 0.0`, `char 0.2`, `char 0.4`, `word 0.2`, `word 0.4`
- **Seeds (`1`):** `42`
- **Total:** `4 × 5 × 1 = 20` unique experimental keys.

### 2.2 Bonus Grid (`--grid bonus` — Exact `198` Loops)
- **Texts (`6`):** `t1`–`t5` (English) and `t6` (Hebrew)
- **Conditions (`11`):** `1` shared `none 0.0` + `5` `char` (`0.1, 0.2, 0.3, 0.4, 0.5`) + `5` `word` (`0.1, 0.2, 0.3, 0.4, 0.5`)
- **Seeds (`3`):** `42, 43, 44`
- **Total:** `6 × 11 × 3 = 198` unique experimental keys (zero duplicates enforced by `build_grid`).

### 2.3 Translation Routes & Noise Placement
- **English (`t1`–`t5`):** `translator-fr` (`EN -> FR`) → `translator-he` (`FR -> HE`) → `translator-en` (`HE -> EN`).
- **Hebrew (`t6`):** `translator-en` (`HE -> EN`) → `translator-fr` (`EN -> FR`) → `translator-he` (`FR -> HE`).
- Noise (`noise.py`) is applied **exactly once** before Step 1; `judge_tools.py` and the `judge` always compare the **clean original text** against the final translation.
- Version B (`--version B`) is cleanly rejected (`exit code 2`) until `versions/B/translator-{fr,he,en}.md` exist and are non-empty.

---

## 3. Logging (`runs/log-<V>.jsonl`) & CSV (`results/<V>.csv`) Schemas

### 3.1 Complete JSONL Schema
Every loop attempt appends one UTF-8 JSON line containing:
`run_id`, `experiment_key`, `grid`, `version`, `text`, `language`, `route`, `noise`, `level`, `seed`, `original_text`, `noisy_input`, `intermediate_translations` (all 3 steps with outputs, durations, and available telemetry), `final_translation`, `prompt_hashes`, `translator_model`, `judge_model`, `conversation_ids`, `judge_raw_response`, `judge_validated`, `cosine_sim`, `cosine_dist`, `levenshtein_sim`, `tokens` (`input_tokens`, `cache_read_tokens`, `output_tokens` — `null` when unavailable), `timestamps` (`started_at_utc`, `completed_at_utc`), `duration_seconds` (`loop_wall_seconds` vs. `cumulative_agent_seconds`), `quota_observation`, `cost_usd` (`null` under Antigravity subscription), `isolation_audit_status`, `status` (`completed`/`failed`/`contaminated`), and `errors_and_retries`.

### 3.2 Authoritative CSV Schema (25 UTF-8 Columns)
All 11 lecturer-required columns plus 14 extended columns:
`run_id, grid, version, text, language, noise, level, seed, cosine_sim, cosine_dist, levenshtein_sim, judge_score, meaning_preserved, names_ok, numbers_ok, negation_ok, invented, reason, input_tokens, output_tokens, cost_usd, seconds, status, translator_model, judge_model`.

- **Timing Distinction:** CSV `seconds` records each loop's wall-clock duration (`loop_wall_seconds`); JSONL separately preserves per-step `duration_seconds` and `cumulative_agent_seconds`; the run summary separately reports total `experiment_wall_seconds` (which is smaller than the sum of loop times when `workers > 1`).

---

## 4. Checkpoint, Safe Resume, Parallelism & Quota Control

- **Unique Experimental Key:** `f"{grid}|{version}|{text}|{noise}|{level:.1f}|{seed}"`.
- **Incremental Atomic Persistence:** `ExperimentStore` uses a `threading.Lock`, line-by-line JSONL append with `flush()` + `os.fsync()`, and atomic temp-file replacement (`os.replace()`) for regenerating `results/<V>.csv` **exclusively** from validated `status == "completed"` records.
- **Failure & Corruption Resilience:** Failed or malformed attempts are preserved in JSONL (`status="failed"`) and excluded from CSV; corrupted/truncated JSONL lines are counted in `corrupted_jsonl_lines` without crashing resume.
- **Drift & Conflict Protection:** `load_checkpoint` raises `CheckpointConflictError` if prompt SHA-256 hashes change on an existing log, and `runner.py` halts scheduling on `ModelDriftError`, `IsolationViolationError`, `QuotaExceededError`, or `RateLimitError`.
- **Bounded Concurrency:** `workers` is restricted to `1..4`. Loops run in parallel batches of `workers`, while the 3 translation steps inside each individual loop remain strictly sequential. Retries are bounded (`--max-retries`, default `1`, max `3`).

---

## 5. Context Isolation & Live Integration Test Findings (Part 9)

A live 1-loop integration test (`t4`, `word 0.4`, `seed 42`, `Version A`, `workers 1`, `max_retries 0`) ran end-to-end via `run_workflow` (`task-437`):
- **Verified Models:** All 3 translators ran on **`gemini-4-hydrogen-tiered-high`** (`flash`); judge ran on **`gemini-helium-tiered-xhigh`** (`pro`).
- **Verified Isolation:** All 4 workflow agent transcripts (`4ad906b6-...`, `fa52b2bf-...`, `f44c5fb7-...`, `d0a44b16-...`) called **only** `finish` (`0` workspace file-read or shell tools).
- **Efficiency Gain Over `invoke_subagent`:** Workflow agents execute in a **single planner turn** per call (`16,986` total input tokens across all 4 agents, vs. `~22.4k` for 3 `invoke_subagent` translators alone), consuming only **`-2%`** Gemini quota (`69%` → `67%`) for the complete 4-agent loop (`45.85s` cumulative agent time; `56.43s` loop wall time; `60.10s` total workflow wall time).
- **Broken Telephone Trace (`t4`, 40% word noise):** `noise.py` corrupted `Dr. Eitan Shalev` → `Dr. lighthouse trumpet`, `did not eliminate` → `windmill not eliminate`, and `never noticed` → `boomerang noticed`. All three translators translated faithfully without hallucinating recovery from the clean file (`teapot` → `théière` → `קומקום` → `Kettle`; `Dr. Hannah Keller` and all numbers/date survived). `judge_tools.py` measured `cosine_sim = 0.455532`, `levenshtein_sim = 0.615156`, and the independent `pro` judge returned validated `score = 1`, `meaning_preserved = false`, `names_ok = false`, `numbers_ok = true`, `negation_ok = false`, `invented = false`.

---

## 6. Differences From the Lecturer's Claude Implementation & Known Limitations

| Dimension | Lecturer PDF (`claude -p`) | Antigravity Implementation (`run_workflow`) |
|---|---|---|
| **Process / Agent Host** | Standalone Python invoking `claude -p` subprocesses | Antigravity `run_workflow` calling native `agent()` / `parallel()`, delegating deterministic Python 3.12 work to `.venv/Scripts/python.exe` |
| **Models** | `haiku` (translators) / `sonnet` (judge) | `flash` → `gemini-4-hydrogen-tiered-high` / `pro` → `gemini-helium-tiered-xhigh` |
| **Per-Call Telemetry Inside Script** | Returned inline in `claude -p --output-format json` | `await agent(...)` returns only the `finish` result string; `conversation_id`, exact `model_id`, tokens, and tool calls are recorded in Antigravity's workflow log + `transcript.jsonl` and audited post-run (`null` in live JSONL unless backfilled—never fabricated) |
| **Cost Reporting** | USD per call | Rolling Gemini quota percentage (`-2%` per full loop); `cost_usd = null` (N/A under subscription) |

### Known Limitations
1. **Inline Workflow Telemetry Gap:** Inside `workflows/antigravity_workflow.py`, `await agent(...)` returns only the schema output string—not `conversation_id`, `model_id`, or token counts—so live JSONL leaves those fields `null` and marks `isolation_audit_status = "UNVERIFIED_NO_TRANSCRIPT_ID"` until post-run transcript auditing (`results/*-audit.json`).
2. **Quota Budgeting for 198 Loops:** At ~`1–2%` rolling Gemini quota per loop, running 198 loops (`~792` calls per version) will require chunked `--max-loops` + `--resume` batches across multiple rolling quota windows (starting with a 1-text / 33-loop pilot).
3. **Standalone Terminal Limitation:** Running live loops requires Antigravity's `run_workflow` host; standalone `uv run python run_loop.py` supports full validation and `--dry-run` planning only.
