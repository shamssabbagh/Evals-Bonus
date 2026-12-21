# Deterministic Evaluation Metrics — `judge_tools.py`

**Specification Reference:** `evals-translation-loop-summary.pdf` (Part A Sec. 10, Part B Sec. 15.7)  
**Implementation:** [`judge_tools.py`](../judge_tools.py) (93 lines, inline PEP 723 metadata, UTF-8 I/O)  
**Test Suite:** [`tests/test_judge_tools.py`](../tests/test_judge_tools.py)  
**Benchmarks:** [`results/metric_benchmarks.json`](../results/metric_benchmarks.json), [`results/metric_benchmarks.md`](../results/metric_benchmarks.md)

---

## 1. Metric Definitions & Mathematical Formulas

### 1.1 Normalized Levenshtein Similarity (`levenshtein_sim`)
Measures surface character-level overlap using RapidFuzz's `Levenshtein.distance(a, b)` (minimum single-character substitutions, insertions, and deletions required to transform string $a$ into string $b$):

$$\text{sim}_{\text{Lev}}(a, b) = 1 - \frac{d_{\text{Lev}}(a, b)}{\max(|a|, |b|)} \in [0, 1]$$

- **Empty-string rule:** If both $a$ and $b$ are empty (`""`), `levenshtein_sim("", "") = 1.0`. If exactly one string is empty, $d_{\text{Lev}} = \max(|a|, |b|)$, returning `0.0`.
- **Interpretation:** `1.0` means byte-identical characters; `0.0` means zero shared character alignment. Fast, deterministic, and model-free—but completely blind to meaning.

### 1.2 Multilingual Cosine Similarity (`cosine_sim`)
Maps each text to a 384-dimensional unit-normalized dense embedding vector $\vec{u}, \vec{v} \in \mathbb{R}^{384}$ (`normalize_embeddings=True`) using `paraphrase-multilingual-MiniLM-L12-v2`, then computes their dot product:

$$\cos(\vec{u}, \vec{v}) = \frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|\,\|\vec{v}\|} = \vec{u} \cdot \vec{v} \in [-1, 1]$$

- **No artificial `[0, 1]` clamping:** Negative cosine similarities (e.g., `-0.059590` between unrelated anxiety and weather sentences) are preserved faithfully; only floating-point rounding past `±1.0` is clamped to `[-1.0, 1.0]`.
- **Empty-string policy:** Because transformer encoders map empty strings to non-zero special-token (`[CLS]/[SEP]`) vectors, `judge_tools.py` explicitly defines:
  - `cosine_sim("", "") = 1.0` (`cosine_dist = 0.0`) — identical empty inputs.
  - `cosine_sim("", x) = cosine_sim(x, "") = 0.0` (`cosine_dist = 1.0`) for any non-empty `x` — zero semantic overlap and exact symmetry.

### 1.3 Cosine Distance (`cosine_dist`)

$$d_{\cos}(a, b) = 1 - \cos(\vec{u}, \vec{v}) \in [0, 2]$$

- `0.0` indicates identical embedding direction; `1.0` indicates orthogonality; values `> 1.0` indicate negative cosine similarity.

### 1.4 Combined Evaluation & Single-Load Efficiency (`evaluate`)
- `get_model()` uses `@functools.lru_cache(maxsize=1)` with `local_files_only=True` so the cached model is loaded **once per process** and never triggers network downloads.
- `evaluate(a, b)` encodes `[a, b]` in a single call to `model.encode` and computes `cosine_distance = 1.0 - cosine_similarity`, avoiding redundant embedding passes.

---

## 2. Embedding Model Specifications & CLI Usage

- **Model:** `paraphrase-multilingual-MiniLM-L12-v2` (12-layer multilingual MiniLM, trained on 50+ languages including English, French, and Hebrew).
- **Output Dimension:** `384` float32 dimensions, L2-normalized.
- **Local Cache:** `<USER_HOME>/.cache\huggingface\hub\models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2`.
- **CLI Usage:**
  ```powershell
  # Using the project's locked Python 3.12 virtual environment (zero downloads):
  uv run python judge_tools.py FILE_A FILE_B

  # Or via PEP 723 inline script metadata in offline cache mode:
  uv run --offline judge_tools.py FILE_A FILE_B
  ```
  Both commands read `FILE_A` and `FILE_B` as UTF-8 (stripping leading/trailing whitespace so EOF newlines do not add spurious edit distance) and print valid JSON containing `levenshtein_similarity`, `cosine_similarity`, and `cosine_distance`.

---

## 3. Benchmark Analysis

### 3.1 Lecturer's Benchmark (PDF Section 15.7)
- **`ORIGINAL vs. R1`:** `levenshtein = 0.7342`, `cosine = 0.9838`, `cosine_dist = 0.0162` (matches PDF illustrative values `0.73 / 0.98 / 0.02` to 2 decimal places).
- **`ORIGINAL vs. R3`:** `levenshtein = 0.7595`, `cosine = 0.6845`, `cosine_dist = 0.3155` (matches PDF illustrative values `0.76 / 0.68 / 0.32` to 2 decimal places).
- **Key Lesson:** R1 preserves the researcher (`Dr. Cohen`), year (`2025`), negation (`did not approve`), and causal link (`because`). R3 mutates the name (`Dr. Cohen` → `Dr. Kahn`), flips the negation (`did not approve` → `approved`), and changes `because` → `although`. Yet Levenshtein rates R3 **higher** than R1 (`0.7595 > 0.7342`) purely because R3 kept `"the budget for 2025,"` and `"the report arrived late."` intact verbatim.

### 3.2 Step 5 Metric Reproduction (`runs/t1-loop.md`)
`judge_tools.evaluate()` reproduced both Step 5 comparisons (`Original vs. Blind Final` = `0.992940 / 0.862881` and `Original vs. Context-Aware Final` = `0.990708 / 0.852941`) identically to all 6 recorded decimal places (`abs_diff < 3e-7` solely from JSON 6-digit rounding).

### 3.3 English & Hebrew Noise Benchmarks (`seed = 42`)
Comparing raw corrupted inputs directly against originals reveals an informative lexical-vs-semantic split:
- On English `texts/t4.txt`, **40% character noise** drops Cosine sharply to `0.2481` (subword tokenization shatters misspelled words into unfamiliar fragments), whereas **40% word noise** leaves Cosine at `0.4720` (the uncorrupted 60% of words still yield intact domain subwords)—even though both show nearly identical Levenshtein similarity (`0.6510` vs. `0.6580`).
- On Hebrew `texts/t6.txt` at 20% noise, character typos drop Cosine more sharply (`0.4870`) than word replacements (`0.6980`), reflecting Hebrew's dense consonantal root morphology where a single character mutation turns a valid root into an unrecognized token.

---

## 4. Limitations & Why an Independent Evaluation Judge Is Required

Neither Levenshtein nor Cosine is sufficient on its own for Psychology evaluations:
1. **Negation Blindness:** A single dropped `"not"` or `"never"` (e.g., `"did not use psychiatric medication"` → `"used psychiatric medication"`, or `"do not establish causation"` → `"establish causation"`) alters only 3–4 characters and often retains **Cosine > 0.85** and **Levenshtein > 0.90**, even though the clinical or scientific meaning is completely inverted.
2. **Proper Names & Numbers:** Swapping `Dr. Eitan Shalev` → `Dr. Eitan Cohen`, changing `37%` → `73%`, or flipping `r = -0.42` → `r = 0.42` produces tiny embedding shifts that can easily clear a static cosine threshold.
3. **Hallucinations & Factual Fabrications:** Adding an invented clause or citation can stay topically aligned in embedding space while breaking factual faithfulness.
4. **Threshold Dependence:** Cosine yields a continuous score requiring a domain-calibrated threshold (which we will sweep in Part C via `threshold.py`), and even an optimal threshold trades off False Positives against False Negatives.

Therefore, as designed in Part A (Section 10.4) and Part B (Section 15.8), **an independent LLM-as-a-Judge** equipped with a closed 5-check rubric (meaning, names, numbers/dates, negations, inventions) AND validated against blind human labels is required alongside `judge_tools.py`.
