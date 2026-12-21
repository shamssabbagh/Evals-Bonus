# Deterministic Metric Benchmarks — `judge_tools.py`

**Embedding Model:** `paraphrase-multilingual-MiniLM-L12-v2` (384-dim, loaded offline via `local_files_only=True`)  
**Lexical Library:** `rapidfuzz 4.0.1` (`Levenshtein.distance`)  
**Machine-Readable JSON:** [`results/metric_benchmarks.json`](metric_benchmarks.json)

---

## 1. Lecturer's Calibration Benchmark (PDF Section 15.7 & Table 2)

- **ORIGINAL:** `Dr. Cohen did not approve the budget for 2025, because the report arrived late.`
- **R1:** `Dr. Cohen did not approve the 2025 budget because the report came late.`
- **R3:** `Dr. Kahn approved the budget for 2025, although the report arrived late.`

| Pair | Metric | Actual Measured Value | Rounded (2 dp) | PDF Illustrative Value | Match |
|---|---|---:|---:|---:|---|
| **ORIGINAL vs. R1** | `levenshtein_similarity` | `0.734177` | `0.73` | `0.73` | Exact (2 dp) |
| **ORIGINAL vs. R1** | `cosine_similarity` | `0.983826` | `0.98` | `0.98` | Exact (2 dp) |
| **ORIGINAL vs. R1** | `cosine_distance` | `0.016174` | `0.02` | `0.02` | Exact (2 dp) |
| **ORIGINAL vs. R3** | `levenshtein_similarity` | `0.759494` | `0.76` | `0.76` | Exact (2 dp) |
| **ORIGINAL vs. R3** | `cosine_similarity` | `0.684515` | `0.68` | `0.68` | Exact (2 dp) |
| **ORIGINAL vs. R3** | `cosine_distance` | `0.315485` | `0.32` | `0.32` | Exact (2 dp) |

- **Why R1 preserves meaning while R3 breaks it:** R1 keeps the exact person (`Dr. Cohen`), year (`2025`), negation (`did not approve`), and causal relation (`because the report came late`), changing only harmless word order and `arrived` → `came`. R3 alters the person name (`Dr. Cohen` → `Dr. Kahn`), **reverses the negation** (`did not approve` → `approved`), and flips the conjunction (`because` → `although`).
- **Metric disagreement:** Levenshtein mistakenly scores broken R3 (`0.7595`) **higher** than valid R1 (`0.7342`) because R3 shares more verbatim character sequences. Cosine correctly ranks R1 (`0.9838`) far above R3 (`0.6845`).

---

## 2. Step 5 Metric Reproduction (`runs/t1-loop.md`)

| Comparison | Metric | Step 7 (`judge_tools.py`) | Step 5 Recorded (`t1-loop-metadata.json`) | Absolute Diff | Reproduction |
|---|---|---:|---:|---:|---|
| **Original vs. Blind Final** | `levenshtein_similarity` | `0.862881` (`0.862880886`) | `0.862881` | `1.14e-07` | **Exact (6 dp)** |
| **Original vs. Blind Final** | `cosine_similarity` | `0.992940` (`0.992939711`) | `0.992940` | `2.89e-07` | **Exact (6 dp)** |
| **Original vs. Blind Final** | `cosine_distance` | `0.007060` (`0.007060289`) | `0.007060` | `2.89e-07` | **Exact (6 dp)** |
| **Original vs. Context-Aware Final** | `levenshtein_similarity` | `0.852941` (`0.852941176`) | `0.852941` | `1.76e-07` | **Exact (6 dp)** |
| **Original vs. Context-Aware Final** | `cosine_similarity` | `0.990708` (`0.990708232`) | `0.990708` | `2.32e-07` | **Exact (6 dp)** |
| **Original vs. Context-Aware Final** | `cosine_distance` | `0.009292` (`0.009291768`) | `0.009292` | `2.32e-07` | **Exact (6 dp)** |

*(The `~1e-7` absolute differences are solely due to 6-decimal rounding in `runs/t1-loop-metadata.json`; unrounded values are identical.)*

---

## 3. English & Hebrew Noise Benchmarks (`noise.py`, `seed = 42`)

Measured directly between each original text and its deterministically corrupted version (before any LLM translation):

| Text | Language | Noise Condition (`seed = 42`) | `levenshtein_similarity` | `cosine_similarity` | `cosine_distance` |
|---|---|---|---:|---:|---:|
| `texts/t4.txt` | English | `char 20%` | `0.806818` | `0.600370` | `0.399630` |
| `texts/t4.txt` | English | `char 40%` | `0.650974` | `0.248145` | `0.751855` |
| `texts/t4.txt` | English | `word 20%` | `0.798701` | `0.582865` | `0.417135` |
| `texts/t4.txt` | English | `word 40%` | `0.658015` | `0.472002` | `0.527998` |
| `texts/t6.txt` | Hebrew | `char 20%` | `0.814141` | `0.486980` | `0.513020` |
| `texts/t6.txt` | Hebrew | `word 20%` | `0.821285` | `0.697984` | `0.302016` |
