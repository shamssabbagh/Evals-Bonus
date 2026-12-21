# Deterministic Noise Injection Design — `noise.py`

**Specification Reference:** `evals-translation-loop-summary.pdf` (Part A Sec. 9, Part B Sec. 15.6, Part C Sec. 16.2)  
**Implementation:** [`noise.py`](../noise.py) (149 lines, Python standard library only, UTF-8 I/O)  
**Test Suite:** [`tests/test_noise.py`](../tests/test_noise.py) (10 `unittest` test methods)  
**Generated Examples:** [`results/noise_examples.md`](../results/noise_examples.md)

---

## 1. Purpose: Controlled Stress Testing Before Step 1 Only

In the Translation Loop evaluation, controlled synthetic noise tests how gracefully the translation pipeline degrades under realistic input corruption (typos, OCR glitches, or lexical corruption).

**Why noise is injected ONLY before the first translation agent:**
1. **Clean Independent Variable:** Injecting noise once at entry (`Original -> Noisy Input -> Translator 1 -> Translator 2 -> Translator 3 -> Final`) tests whether the pipeline can recover meaning from a single known input perturbation.
2. **Preventing Confounded Multi-Stage Noise:** Adding extra noise between intermediate languages (`FR -> HE` or `HE -> EN`) would confound input robustness with artificial channel corruption and make English (`EN -> FR -> HE -> EN`) and Hebrew (`HE -> EN -> FR -> HE`) loops harder to compare cleanly.
3. **Exact Pairing Across Versions:** Applying deterministic noise once at entry guarantees that Version A, Version B, and A/B Test #2 receive the **exact same corrupted input string** for every `(text, noise_type, level, seed)` tuple.

---

## 2. Noise Mechanisms & Exact Operation Formulas

### 2.1 Noise Level Validation
- Supported range: **`0.0 <= level <= 0.5`** (`validate_level`).
- Rejects negative numbers, values above `0.5`, `NaN`, `±inf`, booleans, and non-numeric inputs with `ValueError`.
- At **`level == 0.0`** (or on empty / non-alphabetic input), both `char_noise` and `word_noise` return the original text **unchanged**.

### 2.2 Character-Level Noise — `char_noise(text, level, seed)`
- **Eligible letters:** Indices `i` where `text[i].isalpha()` is `True` (covering English `A–Z`/`a–z` and Hebrew `\u05D0–\u05EA`). Whitespace, punctuation, and numeric digits (`0–9`) are excluded from eligibility.
- **Number of operations:**
  $$\text{count} = \min\Big(|\text{eligible}|,\;\max\big(1,\;\text{round}(|\text{eligible}| \times \text{level})\big)\Big)$$
  for `level > 0.0` (and `0` when `level == 0.0`).
- **Sampling & Index Safety:** `count` distinct eligible indices are sampled without replacement using `rng.sample(eligible, count)` and processed in **descending index order** (`sorted(..., reverse=True)`) so deletions never shift remaining lower target indices.
- **Operations (uniform random choice per target letter):**
  1. **Keyboard-neighbor replace:** Replaces the letter with an adjacent key from either the **English QWERTY layout** (`EN_ROWS`) or the **Israeli Standard SI-1452 Hebrew layout** (`HE_ROWS`), preserving uppercase/lowercase in English.
  2. **Delete:** Removes the letter at `idx`.
  3. **Adjacent swap:** Swaps `chars[idx]` and `chars[idx + 1]` **only when** `idx + 1 < len(chars)` and `chars[idx + 1].isalpha()`. If the next character is whitespace, punctuation, or a digit, the operation falls back to keyboard-neighbor replacement so non-letter tokens are never displaced.
- **Preservation guarantee:** Every punctuation mark and digit sequence in the original text is preserved in exact order.

### 2.3 Word-Level Noise — `word_noise(text, level, seed)`
- **Eligible words:** Regex spans matching `WORD_RE = re.compile(r"[A-Za-z]+|[\u05D0-\u05EA]+")`. Numeric tokens (`19`, `2026`, `37%`), punctuation (`.`, `,`, `-`, `"`), and surrounding whitespace remain outside matched spans and are preserved verbatim.
- **Number of replaced words:**
  $$\text{count} = \min\Big(|\text{words}|,\;\max\big(1,\;\text{round}(|\text{words}| \times \text{level})\big)\Big)$$
  for `level > 0.0` (and `0` when `level == 0.0`).
- **Replacement Vocabularies:**
  - **English (`EN_WORDS`):** 30 fixed Psychology-unrelated concrete nouns (e.g., `banana`, `spaceship`, `violin`, `umbrella`, `cactus`, `submarine`, `teapot`, `pineapple`, ...).
  - **Hebrew (`HE_WORDS` — Bonus Extension):** 30 fixed Psychology-unrelated Hebrew concrete nouns (e.g., `בננה`, `חללית`, `כינור`, `מטרייה`, `קקטוס`, `צוללת`, ...), chosen without geresh/punctuation marks so punctuation counts remain invariant.
  - Per-word script detection automatically selects `HE_WORDS` for Hebrew words and `EN_WORDS` for English words, avoiding accidental self-replacement.

---

## 3. Deterministic Randomness & Seed Reproducibility

- Every call instantiates a **local `rng = random.Random(seed)`** rather than using Python's process-global `random` module.
- This guarantees **thread-safe and order-independent determinism**: identical `(text, noise_type, level, seed)` inputs always produce byte-for-byte identical outputs even under parallel loop execution, while distinct seeds (`42`, `43`, `44`) produce distinct corruptions to measure stochastic variance across repeats.

---

## 4. Requested Noise Level vs. Measured Edit Distance

The requested `level` parameter specifies the **fraction of eligible letters or words targeted**, which is **not** identical to the resulting character-level normalized Levenshtein edit rate (`d / max_len`):

| Factor | Effect on Measured Edit Distance vs. Requested `level` |
|---|---|
| **Non-eligible characters (spaces, punctuation, digits)** | Roughly ~18–22% of characters in academic texts are spaces, digits, and punctuation (never mutated), pulling character-level edit rates slightly **below** `level`. |
| **Adjacent swaps & overlapping targets** | A single adjacent swap has Levenshtein edit distance `2` (1 substitution + 1 shift, or 1 insertion + 1 deletion), whereas overlapping adjacent operations can partially cancel or merge edits. |
| **Word-length mismatch in `word_noise`** | Replacing a short word (`"on"`, 2 chars) with `"teapot"` (6 chars) changes more characters than replacing `"participants"` (12 chars) with `"cactus"` (6 chars), and `max_len` can grow (`616 -> 655` at 40% word noise on `t4.txt`). |

Measured values from `results/noise_examples.md` (`seed = 42`):
- `t4.txt` char `20%` → normalized edit rate **`0.1932`** (`d = 119 / 616`)
- `t4.txt` char `40%` → normalized edit rate **`0.3490`** (`d = 215 / 616`)
- `t4.txt` word `20%` → normalized edit rate **`0.2013`** (`d = 124 / 616`)
- `t4.txt` word `40%` → normalized edit rate **`0.3420`** (`d = 224 / 655`)
- `t6.txt` (Hebrew) char `20%` → normalized edit rate **`0.1859`** (`d = 92 / 495`)
- `t6.txt` (Hebrew) word `20%` → normalized edit rate **`0.1787`** (`d = 89 / 498`)

---

## 5. The 11 Experimental Noise Conditions (Bonus Design)

Across `6` texts (`t1`–`t6`) and `3` seeds (`42, 43, 44`), `noise.py` generates all **11 experimental conditions** (`6 × 11 × 3 = 198` loops per full experimental version):

1. **Shared Baseline (`1` condition):** `none` at `0%` (`level = 0.0`)
2. **Character Noise (`5` conditions):** `char` at `10%, 20%, 30%, 40%, 50%` (`0.1, 0.2, 0.3, 0.4, 0.5`)
3. **Word Noise (`5` conditions):** `word` at `10%, 20%, 30%, 40%, 50%` (`0.1, 0.2, 0.3, 0.4, 0.5`)

---

## 6. Extensions Beyond the Lecturer's Classroom Example & Methodological Limitations

### Bonus Extensions Implemented
- **Full Hebrew Support (`t6.txt`):** Israeli Standard SI-1452 Hebrew keyboard adjacency map (`HE_ROWS`) for `char_noise` and a 30-word Hebrew unrelated vocabulary (`HE_WORDS`) for `word_noise`.
- **Strict `[0.0, 0.5]` Validation & `--type none` Dispatch:** Clean programmatic API (`apply_noise`) ready for `run_loop.py` and the 11-condition bonus grid.
- **Explicit UTF-8 Console Handling:** `sys.stdout.reconfigure(encoding="utf-8")` prevents Hebrew mojibake on Windows PowerShell.

### Methodological Limitations
1. **Digits Are Never Corrupted:** Because `isalpha()` and `WORD_RE` exclude digits (`0–9`), numerical distortion in the translation loop can only arise from LLM translation errors or surrounding lexical/context corruption—not direct digit-level typos.
2. **Hebrew Abbreviations & Prefixes:** Splitting on `[\u05D0-\u05EA]+` treats Hebrew `ד"ר` as two short alphabetic spans (`ד` and `ר`) separated by `"`, and treats prefixed words (`ב-12`) with the prefix `ב` as a 1-letter alphabetic span; this preserves punctuation strictly while slightly increasing the number of short Hebrew spans eligible for word replacement.
3. **Uniform Replacement Vocabulary:** Replacing words with concrete nouns regardless of part-of-speech creates high-salience semantic anomalies (matching Dr. Segal's specification) rather than subtle plausible-word substitutions.
4. **Reverse-Order Adjacent Swaps:** When two consecutive indices `idx` and `idx + 1` are both selected in `char_noise`, applying operations in reverse order can cascade across a 3-letter window; this is deterministic and documented, though it causes actual character edit counts to deviate slightly from `round(N * level)`.
