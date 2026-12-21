# Independent LLM-as-a-Judge Benchmark Results (Step 8)

**Judge Agent:** `judge` (Antigravity-native subagent, Gemini `pro` tier)  
**Verified Exact Judge Model ID:** `gemini-helium-tiered-xhigh` *(distinct from translators' `gemini-4-hydrogen-tiered-high`)*  
**Metric Integration:** Precomputed locally by coordinator via `judge_tools.py` (`paraphrase-multilingual-MiniLM-L12-v2` + `rapidfuzz 4.0.1`) and validated against judge output (`tol = 1e-4`).  
**Machine-Readable JSON:** [`results/judge_benchmarks.json`](judge_benchmarks.json)

---

## 1. Comparison Table Across All Three Independent Evaluations

| Evaluation | Conversation ID | Model ID | Score (1–5) | `meaning_preserved` | `names_ok` | `numbers_ok` | `negation_ok` | `invented` | `cosine_sim` | `levenshtein_sim` | JSON Valid | Isolation Audit |
|---|---|---|---:|---|---|---|---|---|---:|---:|---|---|
| **1. Lecturer `ORIG vs. R3`** | `013df7cd-...` | `gemini-helium-tiered-xhigh` | **1** | `false` | `false` | `true` | `false` | `false` | `0.684515` | `0.759494` | **PASS** | **CLEAN (0 file/shell tools)** |
| **2. `t1` Original vs. Blind Final** | `c9fc29bc-...` | `gemini-helium-tiered-xhigh` | **4** | `true` | `true` | `true` | `true` | `false` | `0.992940` | `0.862881` | **PASS** | **CLEAN (0 file/shell tools)** |
| **3. `t1` Original vs. Context-Aware Final** | `2f86ac63-...` | `gemini-helium-tiered-xhigh` | **4** | `true` | `true` | `true` | `true` | `false` | `0.990708` | `0.852941` | **PASS** | **CLEAN (0 file/shell tools)** |

---

## 2. Raw Unedited Judge Responses

### Evaluation 1 — Lecturer Benchmark (`ORIGINAL` vs. `R3`)
```json
{"score": 1, "meaning_preserved": false, "names_ok": false, "numbers_ok": true, "negation_ok": false, "invented": false, "cosine_sim": 0.684515, "levenshtein_sim": 0.759494, "reason": "The core meaning is reversed by dropping the negation and changing 'because' to 'although', and 'Dr. Cohen' is altered to 'Dr. Kahn', while '2025' is preserved."}
```
- **Comparison vs. Lecturer PDF Section 15.8 Illustrative Output:** Matches every single discrete field (`score: 1`, `meaning_preserved: false`, `names_ok: false`, `numbers_ok: true`, `negation_ok: false`, `invented: false`) and independently detected all four target features: reversed negation, altered surname (`Dr. Cohen` → `Dr. Kahn`), flipped causal relation (`because` → `although`), and preserved year (`2025`).

### Evaluation 2 — Step 5 `t1.txt` Original vs. Blind Final (Blinded)
```json
{"score": 4, "meaning_preserved": true, "names_ok": true, "numbers_ok": true, "negation_ok": true, "invented": false, "cosine_sim": 0.992940, "levenshtein_sim": 0.862881, "reason": "Core meaning, all statistics, and all negations are preserved accurately, with only minor wording shifts such as 'more efficient' for 'stronger' and 'protocol' for 'design'."}
```

### Evaluation 3 — Step 5 `t1.txt` Original vs. Context-Aware Final (Blinded)
```json
{"score": 4, "meaning_preserved": true, "names_ok": true, "numbers_ok": true, "negation_ok": true, "invented": false, "cosine_sim": 0.990708, "levenshtein_sim": 0.852941, "reason": "Core meaning, all statistics, and both causal negations are preserved, with only minor wording shifts such as 'completed' to 'performed', 'design' to 'protocol', and 'stronger' to 'more efficient'."}
```

---

## 3. Token, Timing & Quota Summary

| Evaluation | Duration | Input Tokens | Cache Read Tokens | Output Tokens |
|---|---:|---:|---:|---:|
| 1. Lecturer `ORIG vs. R3` | `7.0s` | `6,301` | `3,907` | `1,921` |
| 2. `t1` Blind Final | `10.0s` | `7,050` | `4,365` | `2,702` |
| 3. `t1` Context-Aware Final | `10.0s` | `7,296` | `4,366` | `2,949` |
| **Total (3 calls; parallel wall-clock `10.0s`)** | **`27.0s`** | **`20,647`** | **`12,638`** | **`7,572`** |

- **Observed Gemini Quota Delta:** `76%` → `74%` (`-2%` combined across the 3 `pro` judge calls + coordinator turn; resets `2026-12-19T18:29:31Z`; `cost_usd = N/A`).
