# Pilot Study Documentation — Steps 10A & 10B (`15 / 33` Loops Completed)

## 1. Pilot Objective
Validate Antigravity-native telemetry backfill, cross-process storage safety, live two-worker (`workers = 2`) parallel execution, empirical noise-degradation behavior on `texts/t1.txt`, and grounded resource projections before committing to the remaining `18` pilot loops and the `198`-loop bonus grid.

---

## 2. Experimental Design & Current Progress
- **Full `t1` Pilot Grid:** `1 text (t1) × 11 conditions (none 0.0, char 0.1–0.5, word 0.1–0.5) × 3 seeds (42, 43, 44) = 33 loops` (`132` agent calls), Version A prompts, `bonus` keys.
- **Completed (`15 / 33` loops = `60` live agent calls):**
  - **Step 10A (`5` sequential loops, `workers = 1`):** `none 0.0`, `char 0.2`, `char 0.4`, `word 0.2`, `word 0.4` (`seed 42`).
  - **Step 10B (`10` parallel loops across `5` two-worker batches, `workers = 2`):**
    - `task-621`: `char 0.1 (s42)` + `char 0.3 (s42)` (Part 4 live parallel validation)
    - `task-631`: `char 0.5 (s42)` + `word 0.1 (s42)`
    - `task-640`: `word 0.3 (s42)` + `word 0.5 (s42)` *(all 11 conditions for `seed 42` complete)*
    - `task-649`: `none 0.0 (s43)` + `char 0.1 (s43)`
    - `task-658`: `char 0.2 (s43)` + `char 0.3 (s43)`
- **Remaining (`18 / 33` loops):** `7` conditions for `seed 43` (`char 0.4–0.5`, `word 0.1–0.5`) and all `11` conditions for `seed 44`. The full 33-loop pilot is **not** marked complete.

---

## 3. Telemetry & Context Isolation Audit
- Audited via `orchestrator/telemetry.py` across all `10` workflow logs (`task-492` through `task-658`) without mutating raw `runs/log-pilot-A.jsonl`.
- **Results (`results/pilot-A-audit.json`):**
  - `15 / 15` runs **`VERIFIED`** (`0` unverified)
  - `15 / 15` runs **`CLEAN_VERIFIED`** (`60 / 60` unique agent conversation IDs, `["finish"]`-only tool calls, `0` workspace file-read/shell calls, zero cross-loop leakage during parallel execution)
  - `45 / 45` translator calls: `gemini-4-hydrogen-tiered-high`
  - `15 / 15` judge calls: `gemini-helium-tiered-xhigh` (`distinct_models_verified: true` for all 15 runs)
  - `15 / 15` judge JSON responses validated strictly within `tol = 1e-4` (`0` retries, `0` failures).

---

## 4. Key Findings & Preliminary Observations (`n = 15`, Descriptive Only)
Full tables, per-condition `mean ± SD` (`n >= 2` only), and batch breakdowns live in `results/pilot-summary.md`.
1. **Character vs. Word Noise Asymmetry:** `char 0.1–0.5` preserved meaning in `8 / 8` runs (`cos = 0.9623–0.9946`, `score = 3–5`), whereas `word 0.1–0.5` failed meaning preservation in `5 / 5` runs (`cos = 0.4415–0.7572`, `score = 1–2`) and corrupted statistical labels/units (`r`, `milliseconds`) in `5 / 5` runs.
2. **Non-Monotonicity Under Character Noise:** `char 0.1` (`mean cos = 0.9933`), `char 0.2` (`0.9934`), `char 0.3` (`0.9930`), and `char 0.4` (`0.9941`) all matched or slightly exceeded `none 0.0` (`0.9928`), showing LLM denoising plus stochastic paraphrase variance dominates below `char 0.5`.
3. **Compute Cost Scales With Noise Difficulty:** Output tokens rose from `6,757` (`none 0.0`) to `17,858` (`char 0.5`) and `15,943` (`word 0.3`).
4. **Surface Similarity vs. Semantic Validity:** `word 0.1` and `word 0.2` retained `levenshtein_sim > 0.75` despite failing `meaning_preserved` and `numbers_ok`, demonstrating why an independent LLM judge is essential.
5. **No Statistical Significance Claimed:** Observations are preliminary descriptive diagnostics on a single text (`t1`).

---

## 5. Live Parallel Performance & Concurrency Findings (`workers = 2`)
- **Genuine Overlap Proven:** All `5` two-worker batches exhibited verified overlapping loop and agent intervals totaling **`362.35 s`** (`task-621`: `62.83 s`, `task-631`: `110.58 s`, `task-640`: `96.89 s`, `task-649`: `42.68 s`, `task-658`: `49.37 s`), while every individual loop preserved strict sequential `Step 1 -> Step 2 -> Step 3 -> Judge` ordering.
- **Observed Throughput & Speedup:** `1.359 loops/min` (`44.15 s/loop` wall across `10` parallel loops) vs. `1.078 loops/min` (`55.68 s/loop` across `5` sequential loops) = **`1.26×`** overall throughput ratio (`1.58×` on comparable easy conditions; `1.78×` internal ratio against sum of individual loop walls).
- **Identified Engineering Bottleneck (Why < 2.0×):** `_call_venv("metrics", ...)` in `workflows/antigravity_workflow.py` runs synchronous `subprocess.run(...)` inside `async def _run_one_job`, pausing the asyncio event loop for ~10–25 s while MiniLM loads. Wrapping `_call_venv` in `asyncio.to_thread(...)` (or caching metrics in a persistent helper) is recommended before scaling to `workers = 4` on the 198-loop grid.
- **Storage Safety:** Zero duplicate keys, zero corrupted JSONL lines, and `15/15` CSV rows match JSONL verbatim.

---

## 6. Quota Status & Updated Resource Projections
- **Step 10B Live Quota:** Started at **`53%`**, ended at **`48%`** (`-5 pp` for `10` loops / `40` live calls; resets `2026-12-19T18:29:31Z`).
- **Updated Estimates (see `results/pilot-summary.md` Section 5):**
  - Remaining `18` pilot loops: `~292k` input, `~196k` output, `~13.2 min` (`w=2`), `~14–22 pp` quota (`0–1` reset window).
  - Classroom `20` loops: `~14.7 min` (`w=2`), `~16–24 pp` quota.
  - Full `198`-loop Version A: `~3.21M` input, `~2.16M` output, `~2.43 hr` (`w=2`), `~158–238 pp` quota (`~3–4` reset windows at `60 pp` usable/window).
  - Combined `396`-loop A + B: `~6.42M` input, `~4.32M` output, `~4.86 hr` (`w=2`), `~317–475 pp` quota (`~6–8` reset windows).
- **Zero USD costs fabricated.**

---

## 7. Recommendations Before Completing Pilot / Full Execution
1. **Finish Remaining `18` Pilot Loops (`t1`, `seed 43` tail + `seed 44`):** Can complete comfortably right after the `18:29:31Z` quota reset (or in 1–2 small `w=2` batches while staying above `40%`), yielding full `n = 3` (`mean ± SD`) across all 11 conditions for `t1`.
2. **Optional Async Optimization Before `198`-Loop Grid:** Wrapping `_call_venv` in `asyncio.to_thread` in `workflows/antigravity_workflow.py` will eliminate event-loop blocking during MiniLM evaluation without altering any experimental logic or outputs.

---

## 8. Evidence & Screenshot Collection Status
- **Policy:** `docs/evidence_collection_policy.md`.
- **Step 10B Directory:** `screenshots/step10b/` created (0 fake PNGs) and genuine sanitized execution evidence exported to `screenshots/evidence/step10b/`, fully indexed in `screenshots/INDEX.md` and `screenshots/evidence_manifest.json` with zero broken links and zero personal filesystem paths.
