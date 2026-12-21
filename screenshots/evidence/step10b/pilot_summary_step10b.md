# Pilot Study Summary — Version A (`15 / 33` Loops Completed: Steps 10A + 10B)

> **Data Authenticity Notice:** All **15 loops** (`60` live agent calls) recorded below are **genuine live Antigravity Dynamic Workflow executions** (`gemini-4-hydrogen-tiered-high` translators, `gemini-helium-tiered-xhigh` judge) audited against actual conversation transcripts (`results/pilot-A-audit.json`). Zero mocked fixtures appear in `runs/log-pilot-A.jsonl`, `results/pilot-A.csv`, or this summary.
>
> **Pilot Completion Status:** **`15 / 33` loops completed (`45.5%`)**, **`18` loops remaining** (all `11` conditions for `seed 42` complete; `4 / 11` for `seed 43` complete; `0 / 11` for `seed 44`). The full 33-loop pilot is **not** yet complete.

---

## 1. Per-Condition Aggregated Pilot Table (`t1`, Version A, `bonus` Keys)

*Note: Sample standard deviation (`SD`) is reported **only** for conditions with `n >= 2` completed observations; conditions with `n = 1` report `—` (not meaningful for a single observation).*

| Noise | Level | `n` (Seeds) | Cosine Sim (Mean ± SD) | Cosine Dist (Mean ± SD) | Levenshtein Sim (Mean ± SD) | Judge Score (Mean ± SD) | Meaning OK | Names OK | Numbers OK | Negation OK | Invented | Input Tok (Mean ± SD) | Cache Read (Mean) | Output Tok (Mean ± SD) | Loop Wall s (Mean ± SD) |
|---|---:|---:|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `none` | `0.0` | `2` (`42, 43`) | `0.9928 ± 0.0002` | `0.0072 ± 0.0002` | `0.8271 ± 0.0084` | `4.00 ± 0.00` | `2/2` | `2/2` | `2/2` | `2/2` | `0/2` | `16,952.5 ± 3.5` | `0` | `6,756.5 ± 327.4` | `43.31 ± 7.54` |
| `char` | `0.1` | `2` (`42, 43`) | `0.9933 ± 0.0018` | `0.0067 ± 0.0018` | `0.8843 ± 0.0273` | `4.50 ± 0.71` | `2/2` | `2/2` | `2/2` | `2/2` | `0/2` | `17,009.5 ± 3.5` | `0` | `7,872.5 ± 123.7` | `52.75 ± 14.25` |
| `char` | `0.2` | `2` (`42, 43`) | `0.9934 ± 0.0006` | `0.0066 ± 0.0006` | `0.8524 ± 0.0441` | `4.50 ± 0.71` | `2/2` | `2/2` | `2/2` | `2/2` | `0/2` | `16,382.0 ± 948.9` | `973` | `9,043.0 ± 124.5` | `47.45 ± 2.72` |
| `char` | `0.3` | `2` (`42, 43`) | `0.9930 ± 0.0010` | `0.0070 ± 0.0010` | `0.8680 ± 0.0174` | `4.50 ± 0.71` | `2/2` | `2/2` | `2/2` | `2/2` | `0/2` | `15,760.5 ± 65.8` | `1,945` | `11,064.0 ± 725.5` | `73.96 ± 10.44` |
| `char` | `0.4` | `1` (`42`) | `0.9941` (`—`) | `0.0059` (`—`) | `0.8362` (`—`) | `4.00` (`—`) | `1/1` | `1/1` | `1/1` | `1/1` | `0/1` | `15,567` (`—`) | `1,944` | `10,069` (`—`) | `52.14` (`—`) |
| `char` | `0.5` | `1` (`42`) | `0.9623` (`—`) | `0.0377` (`—`) | `0.8302` (`—`) | `3.00` (`—`) | `1/1` | `1/1` | `1/1` | `1/1` | `0/1` | `15,730` (`—`) | `1,938` | `17,858` (`—`) | `125.48` (`—`) |
| `word` | `0.1` | `1` (`42`) | `0.7572` (`—`) | `0.2428` (`—`) | `0.7528` (`—`) | `2.00` (`—`) | `0/1` | `1/1` | `0/1` | `1/1` | `1/1` | `16,980` (`—`) | `0` | `11,961` (`—`) | `110.58` (`—`) |
| `word` | `0.2` | `1` (`42`) | `0.6709` (`—`) | `0.3291` (`—`) | `0.7680` (`—`) | `1.00` (`—`) | `0/1` | `1/1` | `0/1` | `0/1` | `0/1` | `15,627` (`—`) | `1,944` | `11,282` (`—`) | `54.04` (`—`) |
| `word` | `0.3` | `1` (`42`) | `0.5895` (`—`) | `0.4105` (`—`) | `0.6418` (`—`) | `1.00` (`—`) | `0/1` | `1/1` | `0/1` | `0/1` | `0/1` | `17,603` (`—`) | `0` | `15,943` (`—`) | `100.41` (`—`) |
| `word` | `0.4` | `1` (`42`) | `0.4598` (`—`) | `0.5402` (`—`) | `0.5756` (`—`) | `1.00` (`—`) | `0/1` | `1/1` | `0/1` | `0/1` | `0/1` | `14,728` (`—`) | `3,886` | `13,343` (`—`) | `70.95` (`—`) |
| `word` | `0.5` | `1` (`42`) | `0.4415` (`—`) | `0.5585` (`—`) | `0.4965` (`—`) | `1.00` (`—`) | `0/1` | `1/1` | `0/1` | `0/1` | `0/1` | `14,898` (`—`) | `3,890` | `13,731` (`—`) | `96.89` (`—`) |

---

## 2. Complete 15-Run Pilot Table (All Verified Runs)

| # | Run ID | Task | `w` | Noise | Lvl | Seed | Cos Sim | Cos Dist | Lev Sim | Score | Meaning | Num | Neg | Inv | In Tok | Cache | Out Tok | Loop s | Agent s | Isolation |
|---:|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | `A-t1-none-0-s42-b15afb44` | `task-492` | `1` | `none` | `0.0` | `42` | `0.9930` | `0.0070` | `0.8212` | `4` | `True` | `True` | `True` | `False` | `16,950` | `0` | `6,525` | `37.98` | `28.16` | `CLEAN_VERIFIED` |
| 2 | `A-t1-char-20-s42-ef3a406c` | `task-511` | `1` | `char` | `0.2` | `42` | `0.9930` | `0.0070` | `0.8212` | `4` | `True` | `True` | `True` | `False` | `17,053` | `0` | `8,955` | `45.53` | `35.57` | `CLEAN_VERIFIED` |
| 3 | `A-t1-char-40-s42-524d9b14` | `task-523` | `1` | `char` | `0.4` | `42` | `0.9941` | `0.0059` | `0.8362` | `4` | `True` | `True` | `True` | `False` | `15,567` | `1,944` | `10,069` | `52.14` | `42.16` | `CLEAN_VERIFIED` |
| 4 | `A-t1-word-20-s42-0c5c8210` | `task-535` | `1` | `word` | `0.2` | `42` | `0.6709` | `0.3291` | `0.7680` | `1` | `False` | `False` | `False` | `False` | `15,627` | `1,944` | `11,282` | `54.04` | `43.73` | `CLEAN_VERIFIED` |
| 5 | `A-t1-word-40-s42-cbbcbf21` | `task-547` | `1` | `word` | `0.4` | `42` | `0.4598` | `0.5402` | `0.5756` | `1` | `False` | `False` | `False` | `False` | `14,728` | `3,886` | `13,343` | `70.95` | `60.79` | `CLEAN_VERIFIED` |
| 6 | `A-t1-char-10-s42-35458efb` | `task-621` | `2` | `char` | `0.1` | `42` | `0.9946` | `0.0054` | `0.9037` | `5` | `True` | `True` | `True` | `False` | `17,007` | `0` | `7,785` | `62.83` | `34.96` | `CLEAN_VERIFIED` |
| 7 | `A-t1-char-30-s42-d24d3297` | `task-621` | `2` | `char` | `0.3` | `42` | `0.9937` | `0.0063` | `0.8557` | `5` | `True` | `True` | `True` | `False` | `15,714` | `1,945` | `10,551` | `81.34` | `71.49` | `CLEAN_VERIFIED` |
| 8 | `A-t1-char-50-s42-7c11b205` | `task-631` | `2` | `char` | `0.5` | `42` | `0.9623` | `0.0377` | `0.8302` | `3` | `True` | `True` | `True` | `False` | `15,730` | `1,938` | `17,858` | `125.48` | `94.08` | `CLEAN_VERIFIED` |
| 9 | `A-t1-word-10-s42-37f62e9d` | `task-631` | `2` | `word` | `0.1` | `42` | `0.7572` | `0.2428` | `0.7528` | `2` | `False` | `False` | `True` | `True` | `16,980` | `0` | `11,961` | `110.58` | `76.07` | `CLEAN_VERIFIED` |
| 10 | `A-t1-word-30-s42-22196252` | `task-640` | `2` | `word` | `0.3` | `42` | `0.5895` | `0.4105` | `0.6418` | `1` | `False` | `False` | `False` | `False` | `17,603` | `0` | `15,943` | `100.41` | `79.68` | `CLEAN_VERIFIED` |
| 11 | `A-t1-word-50-s42-6c9ddfdc` | `task-640` | `2` | `word` | `0.5` | `42` | `0.4415` | `0.5585` | `0.4965` | `1` | `False` | `False` | `False` | `False` | `14,898` | `3,890` | `13,731` | `96.89` | `74.47` | `CLEAN_VERIFIED` |
| 12 | `A-t1-none-0-s43-d78b9cc6` | `task-649` | `2` | `none` | `0.0` | `43` | `0.9927` | `0.0073` | `0.8331` | `4` | `True` | `True` | `True` | `False` | `16,955` | `0` | `6,988` | `48.64` | `34.18` | `CLEAN_VERIFIED` |
| 13 | `A-t1-char-10-s43-ae2218a1` | `task-649` | `2` | `char` | `0.1` | `43` | `0.9921` | `0.0079` | `0.8650` | `4` | `True` | `True` | `True` | `False` | `17,012` | `0` | `7,960` | `42.68` | `36.21` | `CLEAN_VERIFIED` |
| 14 | `A-t1-char-20-s43-47112af4` | `task-658` | `2` | `char` | `0.2` | `43` | `0.9938` | `0.0062` | `0.8835` | `5` | `True` | `True` | `True` | `False` | `15,711` | `1,946` | `9,131` | `49.37` | `37.04` | `CLEAN_VERIFIED` |
| 15 | `A-t1-char-30-s43-8c514aa3` | `task-658` | `2` | `char` | `0.3` | `43` | `0.9923` | `0.0077` | `0.8803` | `4` | `True` | `True` | `True` | `False` | `15,807` | `1,945` | `11,577` | `66.58` | `58.49` | `CLEAN_VERIFIED` |
| **Total / Mean** | **15 runs** | — | — | — | — | — | — | — | — | — | `10/15` | `10/15` | `11/15` | `1/15` | **243,342** (`16,223`) | **19,438** (`1,296`) | **163,659** (`10,911`) | **1,045.4 s** (`69.7 s`) | **807.1 s** (`53.8 s`) | **15/15 CLEAN** |

*Note: `names_ok = True` across all 15 runs because `texts/t1.txt` contains no proper person names. `cost_usd = null` for all runs.*

---

## 3. Investigation of Preliminary Observations (Descriptive Only — No Statistical Significance Claimed)

1. **Character noise appears far more recoverable than word noise:** Across `char 0.1` through `char 0.5` (`8` runs), `meaning_preserved = True` in `8 / 8` runs (`cosine_sim = 0.9623–0.9946`, Judge `score = 3–5`). Even at `char 0.5`, only the opening clause lost *"working memory and"* → *"models of"* and *"span tasks"* → *"spatial tasks"*, while all findings, statistics, and causal negations survived. By contrast, across `word 0.1` through `word 0.5` (`5` runs), `meaning_preserved = False` in `5 / 5` runs (`score = 2` at `word 0.1` and `score = 1` from `word 0.2–0.5`).
2. **Higher character noise does not necessarily produce lower similarity:** On `seed 42`, `char 0.1` (`cos = 0.9946, lev = 0.9037, score = 5`), `char 0.3` (`0.9937, 0.8557, score = 5`), and `char 0.4` (`0.9941, 0.8362, score = 4`) all exceeded `none 0.0` (`0.9930, 0.8212, score = 4`) on both Cosine and Levenshtein similarity. Only at `char 0.5` did a clear semantic drop emerge (`cos = 0.9623, score = 3`).
3. **Word substitutions destroy psychological terminology and statistical meaning:** Even at the lowest word-noise level (`word 0.1`), *"cognitive"* became *"violin"* and correlation symbol `r` became *"crepe"*. At `word 0.2–0.5`, *"milliseconds"* became *"compasses"*, `r` became *"lantern" / "pretzel" / "tornado"*, and negations (*"without proving"*, *"do not establish"*, *"rather than"*) were erased — causing `numbers_ok = False` in `5 / 5` word-noise runs even when raw digits (`148`, `-0.42`, `0.003`, `115`) survived.
4. **More difficult conditions consume substantially more output tokens and execution time:** Output tokens (which include hidden chain-of-thought reasoning) rose steadily with character-noise difficulty: `none 0.0` averaged `6,757` output tokens (`43.3 s` loop wall), `char 0.1` averaged `7,873`, `char 0.2` averaged `9,043`, `char 0.3` averaged `11,064`, and `char 0.5` spiked to **`17,858`** output tokens (`125.5 s` loop wall, `94.1 s` cumulative agent time). Word-noise runs similarly averaged `13,252` output tokens (`11,282–15,943`).
5. **High lexical similarity does not guarantee meaning preservation:** At `word 0.1` (`lev = 0.7528, cos = 0.7572`) and `word 0.2` (`lev = 0.7680, cos = 0.6709`), Levenshtein similarity stayed above `0.75`, yet Judge correctly failed both (`score = 2` and `score = 1`, `meaning_preserved = False`) because statistical labels (`r`) and negation structure had collapsed.

---

## 4. Sequential (`workers = 1`) vs. Parallel (`workers = 2`) Performance Analysis

| Mode | Workflow Tasks | Loops | Total Workflow Wall (s) | Sum of Loop Walls (s) | Cumulative Agent (s) | Verified Overlap (s) | Wall s / Loop | Loops / Min | Total Input Tok | Total Output Tok | Quota Consumed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Sequential (`w=1`, Step 10A)** | `task-492, 511, 523, 535, 547` | `5` | `278.38` | `260.64` | `210.40` | `0.00` | `55.68` | `1.078` | `79,925` (`+7,774` cache) | `50,174` | `65%→58%` (`-7 pp`) |
| **Parallel (`w=2`, Step 10B)** | `task-621, 631, 640, 649, 658` | `10` | `441.46` | `784.80` | `596.67` | `362.35` | `44.15` | `1.359` | `163,417` (`+11,664` cache) | `113,485` | `53%→48%` (`-5 pp`) |

### Per-Batch Parallel Overlap Breakdown (`workers = 2`)
| Batch Task | Paired Conditions | Workflow Wall (s) | Sum Loop Walls (s) | Cumul Agent (s) | Verified Overlap (s) | Internal Ratio (`SumWall / WfWall`) | Quota (Pre→Post) |
|---|---|---:|---:|---:|---:|---:|---|
| `task-621` | `char 0.1 (s42)` + `char 0.3 (s42)` | `84.75` | `144.17` | `106.45` | `62.83` | `1.70×` | `53%→53%` (`0 pp`) |
| `task-631` | `char 0.5 (s42)` + `word 0.1 (s42)` | `129.27` | `236.06` | `170.15` | `110.58` | `1.83×` | `53%→51%` (`-2 pp`) |
| `task-640` | `word 0.3 (s42)` + `word 0.5 (s42)` | `104.54` | `197.30` | `154.15` | `96.89` | `1.89×` | `51%→51%` (`0 pp`) |
| `task-649` | `none 0.0 (s43)` + `char 0.1 (s43)` | `52.74` | `91.31` | `70.39` | `42.68` | `1.73×` | `51%→51%` (`0 pp`) |
| `task-658` | `char 0.2 (s43)` + `char 0.3 (s43)` | `70.16` | `115.95` | `95.53` | `49.37` | `1.65×` | `51%→48%` (`-3 pp`) |

- **Why Observed Throughput Speedup Was `1.26×` Overall (Not `2.0×`):**
  1. **Condition Difficulty Confound:** Step 10B included the hardest noise conditions (`char 0.5`, `word 0.3`, `word 0.5`), raising mean cumulative agent time per loop from `42.08 s` (Step 10A) to `59.67 s` (Step 10B, `+41.8%`). On matched low-noise conditions (`task-649`: `none 0.0 + char 0.1` = `26.37 s/loop` vs. Step 10A `none 0.0` = `41.56 s/loop`), effective speedup reached **`1.58×`**.
  2. **Synchronous Subprocess Blocking in `antigravity_workflow.py`:** `_call_venv("metrics", ...)` executes synchronous `subprocess.run(...)` inside `async def _run_one_job`, pausing the Python asyncio event loop while MiniLM loads in the subprocess (`~10–25 s`), which prevented full overlap between Step 3 and Judge of paired loops. (Moving `_call_venv` to `asyncio.to_thread` in a future optimization step would unlock even cleaner overlap.)
  3. **Concurrency Integrity:** Zero race conditions, zero duplicate keys, zero corrupted JSONL lines, and `100% CLEAN_VERIFIED` isolation across all 5 parallel batches.

---

## 5. Updated Resource Projections (Strictly Labeled as Estimates — Measured vs. Estimated)

- **Measured Baselines (`n = 15` completed `t1` loops, `60` live calls):**
  - Non-cached input tokens: `mean = 16,223 / loop` (`+1,296` cache read)
  - Output tokens: `mean = 10,911 / loop`
  - Sequential wall time (`w = 1`, `n = 5` measured): `55.68 s / loop` (adjusted to `~68–72 s / loop` for full difficulty mix including `0.5` levels)
  - Two-worker wall time (`w = 2`, `n = 10` measured): `44.15 s / loop` (`1.359 loops/min`, including hard `0.5` conditions)
  - Measured rolling quota consumption across workflow loops: `12 pp / 15 loops = 0.80 pp / loop` (planning range **`0.80 – 1.20 pp / loop`**; usable budget `~60 pp` per window to keep a `40%` floor -> **`~50–75 loops / rolling window`**).
- **No USD costs are estimated or fabricated.**

| Scope *(Estimates)* | Loops | Agent Calls | Est. Input Tokens | Est. Output Tokens | Est. Sequential (`w=1`, `~60 s/loop`) | Est. Two-Worker (`w=2`, `~44.1 s/loop`) | Est. Quota (`0.8–1.2 pp/loop`) | Est. Reset Windows (`60 pp/win`) |
|---|---:|---:|---:|---:|---|---|---|---|
| **Remaining Pilot (`t1`, Ver. A)** | `18` | `72` | `~292k` | `~196k` | `~18.0 min` | `~13.2 min` | `~14 – 22 pp` | `0 – 1` window |
| **Classroom Grid (Ver. A)** | `20` | `80` | `~324k` | `~218k` | `~20.0 min` | `~14.7 min` | `~16 – 24 pp` | `1` window |
| **Full Bonus — Ver. A (`198` total)** | `198` | `792` | `~3.21M` | `~2.16M` | `~3.30 hr` | `~2.43 hr` | `~158 – 238 pp` | `3 – 4` windows |
| **Full Bonus — Ver. A (importing 15 pilot: `183` left)** | `183` | `732` | `~2.97M` | `~2.00M` | `~3.05 hr` | `~2.24 hr` | `~146 – 220 pp` | `3 – 4` windows |
| **Potential Ver. B — Targeted Subset (`66` loops, 1 seed)** | `66` | `264` | `~1.07M` | `~720k` | `~1.10 hr` | `~48.5 min` | `~53 – 79 pp` | `1 – 2` windows |
| **Potential Ver. B — Full Grid (`198` loops)** | `198` | `792` | `~3.21M` | `~2.16M` | `~3.30 hr` | `~2.43 hr` | `~158 – 238 pp` | `3 – 4` windows |
| **Combined Full A + B (`396` loops)** | `396` | `1,584` | `~6.42M` | `~4.32M` | `~6.60 hr` | `~4.86 hr` | `~317 – 475 pp` | `6 – 8` windows |
