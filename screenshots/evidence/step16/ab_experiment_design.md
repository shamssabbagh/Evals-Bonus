# Controlled A/B Experiment Design Specification (`Evals-Bonus` — Step 16)

> **Status:** Design & software preparation complete — **NO live A/B experiments executed yet** (awaiting explicit approval).  
> **Assignment Authority:** `evals-translation-loop-summary.pdf` — Part A Sec. 12 & 14.4–14.5 (pp. 27–32), Part B Sec. 15.12 (p. 42), Part C Sec. 16.2–16.3 (pp. 45–46).

---

## 1. Lecturer Assignment Compliance Check

Inspecting the original assignment PDF confirms the exact mandatory A/B requirements:
1. **A/B Test 1 (Part B Sec. 15.12, p. 42):**
   - Create `versions/B/translator-fr.md`, `versions/B/translator-he.md`, and `versions/B/translator-en.md` using structured `ROLE` / `TASK` (silent entity/fact checklist & self-verification) / `FORMAT` (translation only; never print the internal list).
   - Change **only** translator prompts; hold models, judge rubric, texts, noise, seeds, and isolation constant.
   - Pair `A.csv` and `B.csv` by `(text, noise, level[, seed])`.
   - Test $H_0$: *"version B is not better than version A"* using a **paired permutation test** (`10,000` random sign flips, `seed = 0`, one-sided $p$) on `judge_score` and `cosine_sim`, reporting means, mean difference, $p$, effect size (`mean_diff / sd_diff`), and a disciplined conclusion sentence (`p >= 0.05` → *"improvement not proven"*, never *"B is worse"*).
   - **Sample-size requirement:** The classroom baseline uses `20` paired loops (`4 texts × 5 conditions × seed 42`). Section 14.4 (Table 4, p. 31) notes that `n = 20` is small (`±23%` at `n = 10`, `±11%` at `n = 40`). Section 16 (Table 7, p. 45) scales the main experiment to `198` Version A loops (`6 texts × 11 conditions × 3 seeds` — already 100% completed) and adds **one second single-variable A/B test**, **without requiring an unnecessary 198-loop full-grid rerun for Version B**.
2. **A/B Test 2 (Part C Sec. 16.2, Table 7, p. 45):**
   - Conduct a **second single-variable A/B test** with `ab_test.py` — the PDF's explicit example is **comparing two judge models** (e.g., lightweight vs. strong judge: `haiku` vs. `sonnet` in Claude Code → adapted natively in Antigravity to **`Gemini Flash` vs. `Gemini Pro`**).
3. **Multiple-Comparison Discipline (Part A Sec. 14.5, p. 31):**
   - Pre-specify primary vs. secondary endpoints before running live experiments, report **all** tests (significant or not), apply Holm–Bonferroni correction across secondary/family tests, and report effect sizes and confidence intervals alongside $p$-values.

---

## 2. A/B Test 1 Design — Translator Prompt Engineering (`Version A` vs. `Version B`)

| Design Element | Specification |
|---|---|
| **Single Manipulated Variable** | Translator system prompt ONLY (`versions/A/translator-{fr,he,en}.md` vs. `versions/B/translator-{fr,he,en}.md`) |
| **Held Strictly Constant** | Translator model (`flash` → `gemini-4-hydrogen-tiered-high`), Judge model (`pro` → `gemini-helium-tiered-xhigh`), `versions/judge.md` rubric (`sha256: 4231d11c28734d27`), source texts (`texts/t1.txt`–`t6.txt`), deterministic `noise.py`, identical seeds, `judge_tools.py`, and fresh per-step isolated contexts |
| **Recommended Paired Sample (`N = 66`)** | **All 6 Psychology texts (`t1–t5` English + `t6` Hebrew) × all 11 bonus noise conditions (`none 0.0`, `char 0.1–0.5`, `word 0.1–0.5`) × `seed = 42`** |
| **Version A Reuse** | **100% reused** from existing `results/A.csv` (`66` matching `seed = 42` rows already verified; **0 Version A reruns**) |
| **Classroom Grid Coverage** | Contains **100% (`20 / 20`) of the exact Classroom Section 15.12 grid** (`t1–t4 × [none 0, char 0.2/0.4, word 0.2/0.4] × seed 42`) as an exact nested subset — enabling both Bonus (`N = 66`) and Classroom (`N = 20`) reporting with zero extra calls |
| **Primary Endpoint** | `judge_score` (`1–5` rubric scale): $H_0: \mu_{B-A} \le 0$ vs. $H_1: \mu_{B-A} > 0$ (one-sided paired permutation test, `10,000` sign flips, `seed = 0`, $\alpha = 0.05$; two-sided $p$ also reported) |
| **Secondary Endpoints (Holm–Bonferroni adjusted)** | (1) `cosine_sim`, (2) `levenshtein_sim`, (3) `meaning_preserved` (binary `0/1` paired difference & exact McNemar test), plus rubric sub-checks (`names_ok`, `numbers_ok`, `negation_ok`, `invented`) reported descriptively |
| **Alternative Smaller Option (if lower quota desired)** | `N = 30` (`6 texts × 5 classroom conditions × seed 42`, ~`13.5 pp` quota, `120` calls); full `N = 198` (`~89 pp`, `792` calls) is **not recommended** as it exceeds the current single-window usable quota (`78 pp`) and is not mandated by the PDF |

---

## 3. A/B Test 2 Design — Independent Judge Model Comparison (`Gemini Pro` vs. `Gemini Flash`)

| Design Element | Specification |
|---|---|
| **Single Manipulated Variable** | Independent Judge model ONLY: **Judge A (`pro` tier → `gemini-helium-tiered-xhigh`)** vs. **Judge B (`flash` tier → `gemini-4-hydrogen-tiered-high`)** |
| **Held Strictly Constant** | Exact same `(ORIGINAL, FINAL)` text pairs, exact same precomputed `judge_tools.py` metrics (`cosine_sim`, `levenshtein_sim`, `cosine_dist`), byte-identical rubric body (`versions/judge.md` == `.agents/agents/judge.md` == `.agents/agents/judge-flash.md`, hash `4231d11c28734d27`), zero intermediate translation exposure, and fresh isolated context per judgment |
| **Recommended Paired Sample (`N = 48`)** | **Exact 48 stratified Version A pairs (`P01`–`P48`) already rated blindly by both human raters (`40` EN + `8` HE across all 6 texts and 11 noise conditions)** |
| **Judge A Reuse** | **100% reused** from existing verified `results/A.csv` / `results/human_eval_key.csv` (`0` Pro judge calls, `0` translator calls) |
| **Why `N = 48` Human-Evaluated Pairs Is Ideal** | Directly enables **both** (a) a paired two-sided A/B test comparing Judge Pro vs. Judge Flash scoring/strictness & self-preference bias (since Flash is the same tier as the translators!) **and** (b) direct accuracy / F1 / Cohen's $\kappa$ validation of both judges against genuine blind human ground truth on identical pairs |
| **Primary Hypotheses** | Two-sided paired comparison (no directional bias assumed): $H_0: \mu_{\text{Flash} - \text{Pro}} = 0$ vs. $H_1: \mu_{\text{Flash} - \text{Pro}} \ne 0$ on `judge_score` (paired permutation test, `10,000` flips, `seed = 0`, $\alpha = 0.05$) |
| **Secondary Endpoints (Holm–Bonferroni adjusted)** | (1) `meaning_preserved` pass-rate difference & McNemar test, (2) **Human-Agreement Accuracy** (`judge_match_human`, `0/1` paired comparison against the 48 genuine human labels), (3) inter-judge Cohen's $\kappa$ (`Pro` vs. `Flash`) |

---

## 4. Empirical Resource, Time, Token & Quota Estimates

Derived strictly from audited Version A telemetry (`198` verified loops in `results/A-audit.json` and `165` `workers=4` Step 11 loops in `step11_complete_batch_summary.json`):
- **Audited Version A rates:** `30,257` total tokens/loop (`16,462` in / `13,795` out), `21.45 s/loop` effective wall time at `workers = 4`, `0.4485 pp` Gemini quota per 4-call loop; standalone Judge Pro call averages `8,476` total tokens (`28.0%` of loop tokens), `14.89 s/call` (`~4–5 s/pair` at `workers = 4`), `~0.12–0.13 pp/call`.
- **Live Gemini Quota Observed (`2026-12-20 22:17` via `swarm(action="models")`):** **`88%` remaining** (resets `2026-12-21T00:33:12Z`; **`78 pp` usable** above the `10%` safety floor).

| Experiment | Paired Sample ($N$) | New LLM Calls | Est. Total Tokens | Est. Wall Time (`workers=4`) | Est. Gemini Quota | Fits Current `88%` Quota? |
|---|---:|---:|---:|---:|---:|---|
| **A/B Test 1** (Version B `seed=42`, all 6 texts × 11 conds) | `66` (incl. `20/20` classroom) | `264` (`198` trans + `66` judge) | `~2.00M–2.20M` | `~24–28 min` | `~30–33 pp` | **Yes** (leaves `~55–58%`) |
| **A/B Test 2** (Judge Flash on `P01`–`P48`) | `48` (all human-rated pairs) | `48` (`0` trans + `48` judge) | `~0.35M–0.41M` | `~3–5 min` | `~5–7 pp` | **Yes** |
| **Combined Recommended Plan** | **`66` + `48`** | **`312`** | **`~2.35M–2.61M`** | **`~27–33 min`** | **`~35–40 pp`** | **Yes (leaves `~48–53%`, well above `10%` floor)** |
| *Reference: Full 198-loop Version B (Not Recommended)* | `198` | `792` | `~6.0M–6.6M` | `~71–80 min` | `~89–98 pp` | **No** (exceeds `78 pp` usable quota) |
