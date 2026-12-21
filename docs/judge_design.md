# Independent LLM-as-a-Judge Design — `judge`

**Specification Reference:** `evals-translation-loop-summary.pdf` (Part A Sec. 5 & 10.4, Part B Sec. 15.8 & 15.9)  
**Agent Files:** [`.agents/agents/judge.md`](../.agents/agents/judge.md), [`agents/judge.md`](../agents/judge.md), [`versions/judge.md`](../versions/judge.md)  
**Validator & Tests:** [`judge_validation.py`](../judge_validation.py), [`tests/test_judge_validation.py`](../tests/test_judge_validation.py)  
**Live Benchmarks:** [`results/judge_benchmarks.json`](../results/judge_benchmarks.json), [`results/judge_benchmarks.md`](../results/judge_benchmarks.md)

---

## 1. Separation of Duties & Model Independence

Following the course's core QA principle (*"Whoever wrote does not evaluate themselves"*, Section 5) and bias-mitigation guidelines (Section 14.1):
- **Role Isolation:** The `judge` subagent never translates, never sees intermediate French or Hebrew drafts, and never sees noise types, noise levels, prompt versions (`A` vs. `B`), translator identity, expected benchmark answers, or human labels.
- **Fresh Context Per Evaluation:** Every evaluation invokes `judge` in a brand-new conversation (`conversationId`) with zero prior judge history.
- **Verified Model Separation:**
  - **Translators (`Model: "flash"`):** `gemini-4-hydrogen-tiered-high`
  - **QA Judge (`Model: "pro"`):** `gemini-helium-tiered-xhigh`
  Using a distinct, higher-reasoning Gemini model family mitigates self-preference bias.

---

## 2. Scoring Rubric & Feature-Absence Rules

### 2.1 Integer Quality Scale (`1`–`5`)
- **5:** Meaning and all important facts preserved.
- **4:** Minor wording differences without substantive factual or semantic errors.
- **3:** Partial meaning preservation with noticeable omissions or inaccuracies.
- **2:** Major semantic or factual errors.
- **1:** Core meaning reversed or severely corrupted.

### 2.2 Decision Rules
- A reversed or dropped negation affecting the central meaning **must** receive `meaning_preserved: false` and `negation_ok: false`.
- The overall `score` must **never** be determined solely by `cosine_sim`.

### 2.3 Absent-Feature Interpretation Rules
When `ORIGINAL` does not contain a given rubric feature:
- **`names_ok`:** `true` if `ORIGINAL` contains no person/entity names *unless* `FINAL` invents a spurious name (`false`).
- **`numbers_ok`:** `true` if `ORIGINAL` contains no numbers, statistics, or dates *unless* `FINAL` invents one (`false`).
- **`negation_ok`:** `true` if `ORIGINAL` contains no negations *unless* `FINAL` introduces an unwarranted negation (`false`).
- **`invented`:** `false` if no substantive fact, claim, entity, number, or source absent from `ORIGINAL` was added; `true` otherwise.

---

## 3. Metric Integration & Documented Deviation from Section 15.8

- **PDF Section 15.8 vs. Antigravity Runtime Constraints:** Section 15.8's interactive Claude Code example grants the judge `Bash` access to run `judge_tools.py` directly. In Antigravity's `define_subagent`, enabling shell commands (`EnableWriteTools=true`) grants unrestricted file writes and arbitrary command execution—it cannot be scoped solely to `judge_tools.py`.
- **Implemented Architecture (Aligned with Section 15.9):**
  1. Register `judge` with `EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false` (and `tools: []` in YAML).
  2. Compute exact metrics locally in Python via `judge_tools.evaluate(original.strip(), final.strip())` (consistent preprocessing).
  3. Supply **only** `ORIGINAL`, `FINAL`, and the exact precomputed `cosine_sim`, `levenshtein_sim`, and `cosine_dist` values to the judge.
  4. Never claim the judge directly executed `judge_tools.py`; instead, verify via `judge_validation.py` that the judge echoed the exact precomputed metrics within `tol = 1e-4`.

---

## 4. Strict JSON Validation (`judge_validation.py`)

`judge_validation.parse_and_validate()` enforces:
- Raw valid JSON object only (rejects malformed JSON, markdown fences, arrays, prose wrappers, missing or extra keys).
- Exact field names: `score`, `meaning_preserved`, `names_ok`, `numbers_ok`, `negation_ok`, `invented`, `cosine_sim`, `levenshtein_sim`, `reason`.
- Strict Python types: `type(score) is int` in `[1, 5]`; strict `bool` for all 5 boolean flags; finite numeric `cosine_sim` in `[-1.0, 1.0]` and `levenshtein_sim` in `[0.0, 1.0]`; non-empty concise single-line `reason` (`<= 400` chars).
- Exact metric cross-check against `judge_tools.py` within `METRIC_TOLERANCE = 1e-4`.
- **Zero silent semantic repair:** Invalid responses raise `JudgeValidationError` rather than guessing or mutating judgments.

---

## 5. Live Benchmark Findings & Limitations

- **Lecturer Benchmark (`ORIG vs. R3`):** Independently scored `1`, flagged `meaning_preserved: false`, `names_ok: false`, `numbers_ok: true`, `negation_ok: false`, `invented: false`, and explicitly identified the dropped negation, `because` → `although` shift, `Dr. Cohen` → `Dr. Kahn`, and preserved `2025`.
- **Step 5 `t1.txt` Benchmarks (Blinded):** Both Blind Final and Context-Aware Final independently received `score: 4`, `meaning_preserved: true`, all factual flags `true`, `invented: false`, demonstrating principled rubric calibration (assigning `4` for minor wording shifts like `stronger` → `more efficient` and `design` → `protocol` rather than defaulting to `5` on `0.99` cosine).
- **Limitations:**
  1. Read-only codebase tools remain present on Antigravity subagents by design; isolation is verified post-hoc via `transcript.jsonl` (`0` file-read or shell calls across all 3 runs).
  2. Three clean/calibration evaluations do not yet establish the judge's empirical Accuracy, Precision, Recall, or False Positive rate against blind human labels (to be measured in later steps via `confusion.py` and `agreement.py`).
  3. Antigravity subagents run 2 planner turns per invocation (`~6.3k–7.3k` input tokens each) against rolling account quotas rather than per-call USD billing.
