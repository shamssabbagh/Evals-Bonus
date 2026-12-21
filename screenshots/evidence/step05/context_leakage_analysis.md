# Step 5 Experiment Report: First Translation Loop & Context Leakage Comparison

**Text Tested:** `texts/t1.txt` (English Psychology academic abstract — working memory & selective attention, 92 words, `0%` noise)  
**Specification Reference:** `evals-translation-loop-summary.pdf` (Part A Sec. 6, Part B Sec. 15.5)  
**Platform & Model:** Google Antigravity native subagents — Gemini `flash` tier (`gemini-4-hydrogen-tiered-high` across all calls)  
**Run Artifacts:** [`runs/t1-loop.md`](../runs/t1-loop.md), [`runs/t1-loop-metadata.json`](../runs/t1-loop-metadata.json)

---

## 1. Experimental Objective

1. Execute the first end-to-end **blind round-trip translation loop** (`EN -> FR -> HE -> EN`) on `texts/t1.txt` using three genuinely independent Antigravity subagent contexts (`translator-fr`, `translator-he`, `translator-en`).
2. Audit every subagent's `transcript.jsonl` to empirically verify whether **zero** workspace file-reading tools were invoked and whether exact token and model telemetry are recorded.
3. Run a controlled **same-session context-aware comparison** on the exact same Gemini model (`gemini-4-hydrogen-tiered-high`) and exact same Hebrew intermediate output to observe how prior exposure to the original English text affects back-translation.

---

## 2. Experimental Design & Variables

- **Independent Variable:** Prior exposure to the original English text in the Hebrew-to-English translator's active context window:
  - **Condition 1 — Blind Translation Loop (Isolated):** Three separate subagent conversations (`23b5fdd6-...`, `a4aa3be4-...`, `44c12f2c-...`). `translator-he` received only the French text; `translator-en` received only the Hebrew text.
  - **Condition 2 — Context-Aware Comparison (Same Session):** A single multi-turn subagent (`same-session-translator`, conversation `f511a8b5-...`) running on the exact same `flash` tier (`gemini-4-hydrogen-tiered-high`). Turn 1 translated the Original English text to French (genuinely placing the original English into the session history). Turn 2 received the exact Version A `HE -> EN` instruction (`Translate the text you receive from Hebrew to English. Output only the translation.`) plus the **exact same Hebrew text** produced by Blind Step 2 via `send_message`.
- **Dependent Variables:**
  1. **Semantic Similarity:** Normalized Cosine similarity via local `paraphrase-multilingual-MiniLM-L12-v2` (384-dim).
  2. **Surface Character Similarity:** Normalized Levenshtein similarity ($1 - \frac{d}{\max(|a|,|b|)}$) via `rapidfuzz 4.0.1`.
  3. **Qualitative Fidelity Audit:** Exact diff across names, numbers, statistical values, negations, psychological terminology, correlation vs. causation, missing/added info, meaning changes, and harmless wording shifts.
- **Controlled Variables:**
  - Exact same Gemini model (`gemini-4-hydrogen-tiered-high`, requested via `Model: "flash"`).
  - Exact same Hebrew intermediate text (`translator-he` output from Blind Step 2).
  - Exact same Version A `HE -> EN` instruction wording.
  - Same disabled tool flags (`EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false`).
  - Zero noise (`0%`) on `texts/t1.txt`.

---

## 3. Transcript Audit & Telemetry Evidence

Direct inspection of all four `transcript.jsonl` files verified:

| Step / Condition | Agent | Conversation ID | Verified Model ID | Tool Calls | Workspace Read Tools | Duration | Input Tokens | Cache Read Tokens | Output Tokens | Isolation Verdict |
|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Blind Step 1 (`EN -> FR`) | `translator-fr` | `23b5fdd6-1bd3-4737-92c5-e57c41b310bd` | `gemini-4-hydrogen-tiered-high` | `send_message` | **None (0)** | `5s` | 7,928 | 2,086 | 1,339 | **CLEAN_VERIFIED** |
| Blind Step 2 (`FR -> HE`) | `translator-he` | `a4aa3be4-b141-4e31-bc10-6d0bf9586a76` | `gemini-4-hydrogen-tiered-high` | `send_message` | **None (0)** | `9s` | 6,531 | 4,437 | 2,242 | **CLEAN_VERIFIED** |
| Blind Step 3 (`HE -> EN`) | `translator-en` | `44c12f2c-9ed1-46ad-9a47-0676af7de207` | `gemini-4-hydrogen-tiered-high` | `send_message` | **None (0)** | `4s` | 7,910 | 2,086 | 985 | **CLEAN_VERIFIED** |
| Same-Session Turn 1 (`EN -> FR`) | `same-session-translator` | `f511a8b5-6f68-4191-8ac4-54d3d44ddd14` | `gemini-4-hydrogen-tiered-high` | `send_message` | **None (0)** | `6s` | 8,221 | 2,091 | 1,585 | **CONTEXT_EXPOSED** |
| Same-Session Turn 2 (`HE -> EN`) | `same-session-translator` | `f511a8b5-6f68-4191-8ac4-54d3d44ddd14` | `gemini-4-hydrogen-tiered-high` | `send_message` | **None (0)** | `4s` | 5,751 | 8,282 | 1,058 | **SAME_SESSION_VERIFIED** |

- **Account Quota Delta:** Rolling Gemini quota moved from `89%` (pre-run) to `86%` (post-run), a `-3%` combined delta including both subagent turns and parent coordinator turns (`cost_usd`: unavailable/N/A under Antigravity subscription quota).
- **Proof of Same-Session Context Presence:** In Turn 2 of `f511a8b5-...`, `cache_read_tokens = 4,141` on each planner step directly confirms that Turn 1 (containing the original English text) remained live in the model's context window.

---

## 4. Actual Quantitative & Qualitative Results

### 4.1 Measured Similarity Scores

| Comparison | Cosine Similarity (`MiniLM-L12-v2`) | Cosine Distance | Normalized Levenshtein Similarity | Edit Distance / Max Len |
|---|---:|---:|---:|---:|
| **Original vs. Blind Final** | **`0.992940`** | `0.007060` | **`0.862881`** | `99 / 722` |
| **Original vs. Context-Aware Final** | **`0.990708`** | `0.009292` | **`0.852941`** | `105 / 714` |
| **Blind Final vs. Context-Aware Final** | `0.996434` | `0.003566` | `0.948753` | `37 / 722` |

### 4.2 Detailed Difference Audit (Both Finals vs. Original)

| Category | Original (`texts/t1.txt`) | Blind Final (`translator-en`) | Context-Aware Final (`same-session`, Turn 2) | Assessment |
|---|---|---|---|---|
| **Names** | None in `t1.txt` | None | None | Preserved (N/A) |
| **Numbers** | `148`, `115 milliseconds` | `148`, `115 milliseconds` | `148`, `115 milliseconds` | Preserved verbatim in both |
| **Statistical values** | `r = -0.42, p = 0.003` (French used commas `-0,42`, `0,003`; Hebrew restored periods) | `r = -0.42, p = 0.003` | `r = -0.42, p = 0.003` | Preserved verbatim in both (including negative sign) |
| **Negations** | `do not establish causation`, `without proving` | `do not establish a causal relationship`, `without proving` | `do not establish a causal relationship`, `without proving` | Preserved in both |
| **Psychological terminology** | `working memory`, `selective attention`, `computerized span tasks`, `visual distraction paradigm`, `attentional capture`, `baseline processing speed`, `attentional control` | All 7 core terms preserved verbatim (`upper quartile` -> `top quartile`) | All 7 core terms + `upper quartile` preserved verbatim | Preserved in both |
| **Correlation vs. causation** | Observational rather than experimental; does not establish causation; baseline speed may account for correlation without proving direct cause | Preserved intact (`protocol was observational rather than experimental`, `do not establish a causal relationship`, `without proving`) | Preserved intact (`protocol was observational rather than experimental`, `do not establish a causal relationship`, `without proving`) | Preserved in both |
| **Missing information** | — | None | None | Zero omissions |
| **Added information** | — | None (no hallucinations) | None (no hallucinations) | Zero hallucinations |
| **Changes in meaning** | — | None (`stronger` -> `more efficient` is a minor nuance shift traced from FR `plus performante` -> HE `יעיל יותר`) | None (same minor nuance shift `more efficient`) | Meaning preserved in both |
| **Harmless wording changes** | `examining`, `completed`, `correlated significantly`, `upper quartile`, `design`, `findings`, `causation`, `account for`, `stronger`, `directly causes improved` | `examining` (kept), `performed`, `was found to be significantly correlated`, `top quartile`, `protocol`, `results`, `a causal relationship`, `explain`, `more efficient`, `directly leads to better` | `focusing on`, `performed`, `was significantly correlated`, `upper quartile` (kept), `protocol`, `results`, `a causal relationship`, `explain`, `more efficient`, `leads directly to better` | Minor surface paraphrases only |

---

## 5. Context Leakage Observations & Relevance to Evaluation Validity

1. **Empirical Outcome on Clean (`0%` Noise) `t1.txt`:**  
   Contrary to the naive expectation that a context-aware translator always scores strictly higher, here the **blind final scored slightly higher than the context-aware final** on both Cosine (`0.992940` vs. `0.990708`) and Levenshtein (`0.862881` vs. `0.852941`), while both achieved >`0.99` semantic similarity and preserved 100% of numbers, statistics, negations, and causal distinctions.
2. **Subtle Lexical Anchoring Still Visible:**  
   In Turn 2, the context-aware session reproduced the exact original term **`upper quartile`** (where the blind translator drifted to **`top quartile`**) and produced the tighter phrasing **`was significantly correlated`** (closer to original `correlated significantly` than blind's `was found to be significantly correlated`). However, because the context-aware agent still translated Hebrew `שעסק` as `focusing on` (while the blind agent happened to choose `examining`) and swapped `directly leads` -> `leads directly`, its overall surface edit distance was 6 characters larger (`105` vs. `99`).
3. **Why Context Isolation Remains Essential for Evaluation Validity:**  
   - On clean `0%` noise academic prose with a capable model, the intermediate French and Hebrew translations did not lose any factual content—so there was almost no corruption left for context leakage to mask.
   - Once **controlled noise (`10%–50%`)** corrupts letters or replaces words in later steps, a shared-session translator holding the clean original can silently "repair" destroyed numbers, names, or negations from memory, invalidating robustness measurements.
   - Furthermore, per Section 15.5 of the lecture booklet, observing near-identical outputs on a single clean text is itself a completely valid result—and reinforces why **no statistical claim can be drawn from $n = 1$**.

---

## 6. Methodological Limitations

1. **Sample Size $n = 1$, Clean Input Only (`0%` Noise):** This single-text smoke experiment cannot establish statistical significance or measure leakage magnitude under noisy degradation.
2. **Prompt-Placement Nuance in Part 2:** Blind Step 3 placed the `HE -> EN` Version A instruction inside its system prompt, whereas `same-session-translator` used a generic translator system prompt and passed the verbatim Version A `HE -> EN` instruction inside Turn 2's user message so Turn 1 (`EN -> FR`) and Turn 2 (`HE -> EN`) could share one genuine session on the exact same `flash` model.
3. **Subagent Transcript Overhead:** Each Antigravity subagent invocation performs two planner steps (one to invoke `send_message` and one closing reply), increasing raw `input_tokens` (~6.5k–8.2k per call including system scaffolding) relative to a bare single-turn completion call.
4. **Quota vs. USD Cost:** Antigravity Desktop reports rolling percentage quota (`89% -> 86%`) rather than per-call USD billing, and that `-3%` delta includes parent coordinator turns.
5. **Audit-Based vs. OS-Blocked Read Isolation:** While `transcript.jsonl` proved **zero** workspace file-reading tools were called across all 4 conversations, read-only codebase tools remain present on Antigravity subagents by platform design, requiring ongoing transcript verification.
