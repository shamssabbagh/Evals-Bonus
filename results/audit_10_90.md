# Final 10/90 Resource & Telemetry Audit (`Evals-Bonus`)

## 1. Audit Principles & Deduplication Verification

- **Assignment Reference:** Dr. Yoram Segal, *Evaluating AI Agents with the Translation Loop* — Sec. 3 (p. 12, *The 10/90 Rule*), Sec. 15.13 (p. 42), and Sec. 16.2 Table 7 (p. 45: *tokens and minutes, product vs. testing*).
- **Total Unique Verified Live LLM Calls:** **`1,118`** unique Antigravity subagent `conversation_id`s across the entire project.
- **Zero Double-Counting:** `60` pilot CIDs imported into `A-audit.json` were deduplicated; `66` Version A loops reused in A/B Test 1 and `48` Pro judge calls reused in A/B Test 2 were never recounted.
- **Cache Accounting:** `cache_read_tokens` are reported in their own column and **never** added into `input_tokens` or `total_non_cached_tokens`.
- **Cost & Unavailable Telemetry Disclosure:** All live calls executed under Google Antigravity's subscription Gemini quota (`$0` paid external APIs; no per-token USD billing). USD costs are therefore reported transparently as **Unavailable / Subscription Quota** (never invented). Human labeling wall-clock time was not instrumentally timed and is not fabricated.

## 2. Complete Project Live Call Breakdown (Measured from Verified Transcripts)

| Project Component / Stage | Unique Calls | Input Tokens | Cache-Read Tokens | Output Tokens | Non-Cached Total | Cum. Agent Min |
|---|---:|---:|---:|---:|---:|---:|
| Step 5: Context-Leakage Diagnostic (Blind Loop) | 3 | 22,369 | 8,609 | 4,566 | 26,935 | 0.30 |
| Step 5: Context-Leakage Diagnostic (Same-Session) | 1 | 13,972 | 10,373 | 2,643 | 16,615 | 0.17 |
| Step 8: Judge Calibration Benchmarks | 3 | 20,647 | 12,638 | 7,572 | 28,219 | 0.45 |
| Step 9: Orchestrator Integration Test (1 loop) | 4 | 16,986 | 0 | 11,081 | 28,067 | 0.76 |
| Steps 10–11: Version A Clean Baseline Translators (6 texts, 0% noise, s42) | 18 | 76,565 | 0 | 29,796 | 106,361 | 2.03 |
| Steps 10–11: Version A Pro Judge Calls (198 loops) | 198 | 835,463 | 0 | 842,783 | 1,678,246 | 49.15 |
| Steps 10–11: Version A Noisy Translators (60 noisy conditions, s42) | 180 | 728,664 | 62,150 | 630,525 | 1,359,189 | 44.08 |
| Steps 10–11: Version A Repeat-Seed Translators (seeds 43 & 44, 132 loops) | 396 | 1,618,729 | 126,269 | 1,228,384 | 2,847,113 | 85.83 |
| Steps 10–11: Version A Retried Failed Attempt | 3 | 13,397 | 0 | 26,581 | 39,978 | 1.88 |
| Step 17 A/B Test 1: Version B Structured Translators (66 loops) | 198 | 841,466 | 52,691 | 1,029,788 | 1,871,254 | 67.50 |
| Step 17 A/B Test 1: Version B Pro Judge Calls (66 loops) | 66 | 279,026 | 0 | 281,712 | 560,738 | 17.08 |
| Step 17 A/B Test 2: Judge Flash Calls (48 human-rated pairs) | 48 | 236,472 | 0 | 97,501 | 333,973 | 7.03 |
| **GRAND TOTAL (Deduplicated)** | **1,118** | **4,703,756** | **272,730** | **4,192,932** | **8,896,688** | **276.28** |

## 3. Product vs. Evaluation Resource Split (Three Transparent Definitions — Unforced)

| Definition / Perspective | Product Calls (%) | Eval Calls (%) | Product Non-Cached Tokens (%) | Eval Non-Cached Tokens (%) | Product Agent Min (%) | Eval Agent Min (%) |
|---|---:|---:|---:|---:|---:|---:|
| **Clean Product Baseline vs. Full Evaluation Suite** | 18 (1.6%) | 1,100 (98.4%) | 106,361 (1.2%) | 8,790,327 (98.8%) | 2.03 (0.7%) | 274.25 (99.3%) |
| **Lecturer Sec. 15.13 Split (Single-Seed Version A Translators vs. Testing Calls)** | 198 (17.7%) | 920 (82.3%) | 1,465,550 (16.5%) | 7,431,138 (83.5%) | 46.12 (16.7%) | 230.16 (83.3%) |
| **Functional Role Split (All Translator Agents vs. All Judge Agents)** | 802 (71.7%) | 316 (28.3%) | 6,288,010 (70.7%) | 2,608,678 (29.3%) | 202.37 (73.2%) | 73.91 (26.8%) |

## 4. Codebase & Engineering Scope (Product vs. Evaluation Infrastructure)

| Repository Component | Files | Total Lines | Non-Empty Lines | Share of Non-Empty Lines |
|---|---:|---:|---:|---:|
| **Product Implementation** (3 translator agent specs + Version A prompts) | 9 | 63 | 63 | 0.7% |
| Evaluation Orchestration, Noise, Metrics, Judge & Version B Agents | 27 | 2,873 | 2,540 | 28.8% |
| Human Evaluation Forms, Agreement & Threshold Calibration | 4 | 2,506 | 2,209 | 25.1% |
| Statistical A/B Testing, Plotting & 10/90 Audit Scripts | 5 | 2,448 | 2,210 | 25.1% |
| Automated Offline Unit Test Suites (`tests/`) | 8 | 2,047 | 1,795 | 20.4% |
| **Product vs. Evaluation Engineering Total** | **53** | — | **8,817** | **Product 0.7% vs. Eval 99.3%** |

## 5. Model-Tier Breakdown & Measured Workflow Wall Times

| Exact Verified Gemini Model | Calls | Input Tokens | Cache-Read Tokens | Output Tokens | Non-Cached Total | Cum. Agent Min |
|---|---:|---:|---:|---:|---:|---:|
| `gemini-4-hydrogen-tiered-high` | 850 | 3,564,432 | 260,092 | 3,057,551 | 6,621,983 | 209.41 |
| `gemini-helium-tiered-xhigh` | 268 | 1,139,324 | 12,638 | 1,135,381 | 2,274,705 | 66.87 |

## 6. Cumulative Agent Time vs. Actual Wall-Clock Time (Measured Across All 8 Live Phases)

> **Metric Distinction:** *Cumulative Agent Time* sums individual subagent transcript durations across all `1,118` calls (`276.28 min`), whereas *Actual Wall-Clock Time* measures elapsed end-to-end execution across all 8 live phases (`114.74 min`, `2.41×` effective parallelism), reflecting concurrent worker execution (`workers = 2..4`) and minor local Python orchestration overhead on sequential loops.

| Live Execution Phase | Workers | Cumulative Agent Time (s / min) | Actual Wall-Clock Time (s / min) | Effective Speedup |
|---|---:|---:|---:|---:|
| Step 5 — Blind Loop + Context-Leakage (4 calls, sequential) | 1 | 28.00 s (0.47 m) | 28.00 s (0.47 m) | 1.00× |
| Step 8 — Judge Calibration Benchmarks (3 calls, parallel) | 3 | 27.00 s (0.45 m) | 10.00 s (0.17 m) | 2.70× |
| Step 9 — Orchestrator Live Integration Test (1 loop / 4 calls) | 1 | 45.85 s (0.76 m) | 60.10 s (1.00 m) | 0.76× |
| Step 10A — Version A Sequential Pilot (5 loops / 20 calls) | 1 | 203.00 s (3.38 m) | 260.64 s (4.34 m) | 0.78× |
| Step 10B — Version A Parallel Pilot (10 loops / 40 calls) | 2 | 455.00 s (7.58 m) | 422.45 s (7.04 m) | 1.08× |
| Step 11 — Version A Full Bonus Remainder (183 loops + 1 retry / 735 calls) | 4 | 10,321.00 s (172.02 m) | 3,910.23 s (65.17 m) | 2.64× |
| Step 17 A/B Test 1 — Version B Structured (66 loops / 264 calls) | 4 (2 final) | 5,075.00 s (84.58 m) | 2,044.28 s (34.07 m) | 2.48× |
| Step 17 A/B Test 2 — Judge Flash (48 pairs / 48 calls) | 4 | 422.00 s (7.03 m) | 148.98 s (2.48 m) | 2.83× |
| **ALL LIVE PHASES TOTAL** | **1–4** | **16,576.85 s (276.28 m)** | **6,884.68 s (114.74 m)** | **2.41×** |

- **Empirical Interpretation (Unforced Ratio):** Under the lecturer's Sec. 15.13 definition (*single-seed Version A baseline translators vs. all testing/evaluation calls*), the measured live compute split is **`17.71%` Product vs. `82.29%` Evaluation by call count** (`16.47%` vs. `83.53%` by non-cached tokens; `16.69%` vs. `83.31%` by cumulative agent minutes). Under the clean `0%`-noise baseline product definition (`18` calls), evaluation consumes **`98.39%` of calls (`98.80%` of non-cached tokens)**. By engineering codebase scope, the minimal product translator agents represent **`0.71%` of non-empty lines** (`63` lines) while evaluation infrastructure, tests, human-eval tooling, and statistical scripts represent **`99.29%`** (`8,754` lines). Rather than forcing an exact 10/90 figure, the measured telemetry empirically confirms the qualitative core of the 10/90 rule: building the minimal translator product is a small fraction of the compute and engineering work needed to rigorously measure whether it holds up.
