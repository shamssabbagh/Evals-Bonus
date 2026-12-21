# Psychology Evaluation Test Set — `Evals-Bonus`

**Domain:** Psychology  
**Specification Reference:** `evals-translation-loop-summary.pdf` (Part B, Section 15.3 & Part C, Section 16.2)  
**Manifest:** [`texts/manifest.json`](../texts/manifest.json)  
**Encoding:** UTF-8 (no BOM), plain text only (no headings or embedded metadata)

---

## 1. Rationale for Using Synthetic Data

All six evaluation texts (`t1.txt`–`t6.txt`) are **100% original and synthetic**:

1. **Privacy & Ethics Compliance:** Following Section 15 of the course specification (*"Use fictitious names only. No real private data"*), no real clinical patients, university students, institutional records, or personally identifiable information are used.
2. **Academic Integrity (No Fabricated Citations):** No invented journal references, DOIs, or claims of real published studies are included. Synthetic/fictional framing is explicitly used so experimental inputs cannot be mistaken for real research.
3. **Controlled Hard-Case Density:** Synthetic authoring guarantees balanced coverage of the four core LLM translation failure modes highlighted in Part A (Section 2.3): **altered names**, **dropped or flipped negations**, **mutated numbers/dates**, and **hallucinated details**—all within the strict **60–100 word** constraint.
4. **Fixed Reproducible Inputs:** Once approved, `t1.txt`–`t6.txt` remain immutable experimental inputs across all noise levels, seeds (`42, 43, 44`), prompt versions (`A`, `B`), and A/B experiments.

---

## 2. Translation Routes

- **`t1.txt` – `t5.txt` (English):** `English -> French -> Hebrew -> English` (`EN -> FR -> HE -> EN`)
- **`t6.txt` (Hebrew):** `Hebrew -> English -> French -> Hebrew` (`HE -> EN -> FR -> HE`)

Including a Hebrew-origin loop (`t6.txt`) directly tests bidirectional asymmetry, right-to-left (RTL) script preservation, Hebrew-to-Latin-to-Hebrew proper-name transliteration stability, and multilingual semantic similarity (`paraphrase-multilingual-MiniLM-L12-v2`).

---

## 3. Detailed Specification of Each Text

### `texts/t1.txt` — Academic Abstract (Working Memory & Attention)
- **Language / Word Count:** English / **92 words**
- **Purpose:** Evaluates preservation of dense quantitative psychology reporting and causal reasoning under scientific prose.
- **Why This Genre Was Selected:** Academic abstracts pack statistical notation (`r`, `p`), directional signs (`-0.42`), and methodological caveats into compact sentences where small lexical shifts invert scientific validity.
- **Expected Translation Challenges:**
  - Dropping the minus sign on `r = -0.42` (inverting a negative correlation into a positive one).
  - Turning `"do not establish causation"` into a causal claim after passing through French (`ne prouvent pas`) and Hebrew (`אינם מוכיחים`).
  - Preserving technical terminology (`attentional capture`, `upper quartile`, `computerized span tasks`).
- **Exact Elements to Preserve:**
  - **Numbers / Statistics:** `148`, `r = -0.42`, `p = 0.003`, `115 milliseconds`
  - **Negations / Distinctions:** `"do not establish causation"`, `"without proving"`, `"observational rather than experimental"` (correlation vs. causation)
  - **Psychology Terms:** `working memory`, `selective attention`, `computerized span tasks`, `visual distraction paradigm`, `attentional capture`, `upper quartile`, `baseline processing speed`, `attentional control`

### `texts/t2.txt` — Short Fictional News Article (University Student Anxiety)
- **Language / Word Count:** English / **81 words**
- **Purpose:** Evaluates factual fidelity in journalistic psychology reporting with multiple dates, percentages, and named entities.
- **Why This Genre Was Selected:** News items combine proper nouns, comparative percentages across two dates, and direct attribution—exposing digit transposition, entity drift, and hallucinated attribution.
- **Expected Translation Challenges:**
  - Keeping all four distinct percentages (`41%`, `29%`, `54%`, `18%`) attached to their correct subgroups without swapping them.
  - Preserving exact transliteration of fictitious Israeli/English names (`Dr. Maya Barak`, `Daniel Oren`, `Northvale College`) across French and Hebrew scripts.
  - Preserving `"cannot replace"` so the clinician's warning is not softened or reversed.
- **Exact Elements to Preserve:**
  - **Names:** `Dr. Maya Barak`, `Daniel Oren`, `Northvale College`
  - **Dates:** `14 October 2025`, `November 2023`
  - **Numbers / Percentages:** `620`, `41%`, `29%`, `54%`, `18%`, `12 points`, `100-point scale`
  - **Negations:** `"cannot replace"`
  - **Psychology Terms:** `exam anxiety`, `sleep disruption`, `campus counseling`, `stress-management workshops`, `self-reported tension`, `ongoing psychological care`

### `texts/t3.txt` — Informal Idiom-Rich Paragraph (Coping with Stress)
- **Language / Word Count:** English / **86 words**
- **Purpose:** Tests semantic vs. literal translation where surface character overlap (Levenshtein) diverges sharply from true meaning preservation (Cosine & LLM Judge).
- **Why This Genre Was Selected:** Idioms rarely survive round-trip translation verbatim; a good translator conveys figurative meaning rather than literal words, exposing how Levenshtein penalizes valid paraphrases while checking whether figurative sense survives `EN -> FR -> HE -> EN`.
- **Expected Translation Challenges:**
  - Literal translation of idioms into nonsensical French/Hebrew metaphors (e.g., `"piece of cake"`, `"skating on thin ice"`, `"burning the midnight oil"`).
  - Double-negative or dropped-negation distortion in `"never a piece of cake"`, `"could not keep pushing"`, and `"did not magically solve"`.
- **Exact Elements to Preserve:**
  - **Names / Numbers:** `Ari`, `two`
  - **Idioms (7 included; $\ge 3$ required):** `"a piece of cake"`, `"skating on thin ice"`, `"burning the midnight oil"`, `"hitting a wall"`, `"biting off more than he could chew"`, `"take a breather"`, `"get back on track"`
  - **Negations:** `"never"`, `"could not"`, `"did not"`
  - **Psychology Terms:** `coping with daily stress`, `counselor`

### `texts/t4.txt` — Factual-Style Fictional Research Report (Social Psychology Experiment)
- **Language / Word Count:** English / **88 words**
- **Purpose:** Stress-tests high-density factual precision—matching the classroom's `t4` hard-case benchmark (names + numbers + date + explicit negation).
- **Why This Genre Was Selected:** Factual reports contain discrete verifiable facts where a single altered surname, shifted percentage, or lost negation immediately breaks truthfulness.
- **Expected Translation Challenges:**
  - Preserving `"confederates"` in its social-psychology sense (experimental accomplices) rather than historical/political meanings across French and Hebrew.
  - Preserving both person names (`Dr. Eitan Shalev`, `Dr. Hannah Keller`) and exact date (`19 March 2026`) through Hebrew transliteration and back to English.
  - Maintaining both explicit negations (`"did not eliminate"`, `"never noticed"`).
- **Exact Elements to Preserve:**
  - **Names:** `Dr. Eitan Shalev`, `Dr. Hannah Keller`
  - **Date:** `19 March 2026`
  - **Numbers:** `96`, `4`, `37%`, `6%`, `22`
  - **Negations:** `"did not eliminate"`, `"never noticed"`
  - **Psychology Terms:** `social psychology experiment`, `group conformity`, `ambiguous visual patterns`, `confederates`, `peer pressure`, `group consensus`, `social cues`

### `texts/t5.txt` — Fictional Clinical Case Description (Cognitive Behavioral Therapy)
- **Language / Word Count:** English / **88 words**
- **Purpose:** Evaluates clinical psychology terminology accuracy and high-stakes negation preservation (medication status and adherence).
- **Why This Genre Was Selected:** In clinical psychology, a **False Positive** (passing a corrupted translation that flips `"did not use psychiatric medication"` into `"used psychiatric medication"` or alters symptom severity `24/30 -> 9`) represents a critical domain error—directly informing our Psychology threshold analysis in Part C.
- **Expected Translation Challenges:**
  - Distinguishing clinical CBT terms (`cognitive restructuring`, `behavioral experiments`, `graded exposure`, `catastrophic thinking`, `maladaptive automatic thoughts`) across three languages without losing clinical precision.
  - Preserving medication negation (`"did not use psychiatric medication"`) and adherence negation (`"never missed"`).
  - Preserving exact clinical numbers (`28-year-old`, `12`, `24 out of 30`, `5`, `9`).
- **Exact Elements to Preserve:**
  - **Name:** `Noga`
  - **Numbers:** `28-year-old`, `12`, `24 out of 30`, `5`, `session 12`, `9`
  - **Negations:** `"did not use"`, `"never missed"`
  - **Psychology Terms:** `cognitive behavioral therapy`, `social avoidance`, `catastrophic thinking`, `baseline anxiety score`, `panic episodes`, `cognitive restructuring`, `behavioral experiments`, `graded exposure`, `maladaptive automatic thoughts`, `psychiatric medication`, `functional improvement`

### `texts/t6.txt` — Academic Psychology Paragraph in Hebrew (Emotion Regulation)
- **Language / Word Count:** Hebrew / **81 words**
- **Purpose:** Satisfies the Part C bonus requirement for a Hebrew-origin translation loop (`HE -> EN -> FR -> HE`) and tests RTL script + Hebrew morphology + transliteration robustness.
- **Why This Genre Was Selected:** Academic Hebrew psychology combines specialized cognitive-affective constructs with strict gender/number agreement and formal negation (`לא נרשם`, `מעולם לא דיווחו`, `אינו מבטל`).
- **Expected Translation Challenges:**
  - Round-trip Hebrew name spelling drift: `ד"ר נעם גלעד` (could drift to `נועם` / `גילעד`) and `ד"ר תמר לביא` through English and French.
  - Distinguishing `הערכה מחדש קוגניטיבית` (cognitive reappraisal) from `הדחקה רגשית` (emotional suppression) without conflating the two experimental arms.
  - Preserving all three negations (`לא נרשם`, `מעולם לא דיווחו`, `אינו מבטל`) and the contrast clause (`אינו מבטל ... אלא מאפשר`).
- **Exact Elements to Preserve:**
  - **Names:** `ד"ר נעם גלעד`, `ד"ר תמר לביא`
  - **Date:** `12 בפברואר 2026`
  - **Numbers:** `130`, `שתי` (2), `6`, `34%`
  - **Negations:** `לא נרשם`, `מעולם לא דיווחו`, `אינו מבטל`
  - **Psychology Terms:** `וויסות רגשי`, `הערכה מחדש קוגניטיבית`, `הדחקה רגשית`, `המצוקה הפיזיולוגית`, `שיפור מובהק`, `השליטה העצמית`

---

## 4. Independent Quality Assurance Review

A separate automated and structural QA verification was executed over all files in `texts/` and `texts/manifest.json` (zero paid LLM calls):

| File | Language | Genre | Word Count | Key Hard Cases Verified | Validation Status |
|---|---|---|---:|---|---|
| `texts/t1.txt` | English | Academic abstract | 92 | `148`, `r = -0.42`, `p = 0.003`, `115 milliseconds`, `do not establish causation`, `without proving`, correlation vs. causation | **PASS** |
| `texts/t2.txt` | English | Short fictional news article | 81 | `Dr. Maya Barak`, `Daniel Oren`, `Northvale College`, `14 October 2025`, `November 2023`, `620`, `41%`, `29%`, `54%`, `18%`, `12`, `100-point`, `cannot replace` | **PASS** |
| `texts/t3.txt` | English | Informal idiom-rich paragraph | 86 | `Ari`, `two`, 7 idioms (`piece of cake`, `skating on thin ice`, `burning the midnight oil`, `hitting a wall`, `biting off more than he could chew`, `take a breather`, `get back on track`), `never`, `could not`, `did not` | **PASS** |
| `texts/t4.txt` | English | Factual-style fictional research report | 88 | `Dr. Eitan Shalev`, `Dr. Hannah Keller`, `19 March 2026`, `96`, `4`, `37%`, `6%`, `22`, `did not eliminate`, `never noticed` | **PASS** |
| `texts/t5.txt` | English | Fictional clinical case description | 88 | `Noga`, CBT terminology (`cognitive restructuring`, `graded exposure`, `catastrophic thinking`, etc.), `28-year-old`, `12`, `24 out of 30`, `5`, `9`, `did not use`, `never missed` | **PASS** |
| `texts/t6.txt` | Hebrew | Academic psychology paragraph | 81 | `ד"ר נעם גלעד`, `ד"ר תמר לביא`, `12 בפברואר 2026`, `130`, `שתי`, `6`, `34%`, `לא נרשם`, `מעולם לא דיווחו`, `אינו מבטל`, emotion regulation terms | **PASS** |

### QA Criteria Checklist
- [x] Exactly 6 experimental text files (`t1.txt`–`t6.txt`) exist in `texts/`.
- [x] Exactly 5 texts are in English (`t1`–`t5`) and 1 text is in Hebrew (`t6`).
- [x] Every text is strictly within **60–100 words** (range: **81–92 words**).
- [x] Every required hard case in `texts/manifest.json` is verified verbatim inside its corresponding text file.
- [x] All files are valid **UTF-8 without BOM** and contain zero headings or embedded metadata.
- [x] All names, institutions, studies, and clinical details are 100% fictional/synthetic with zero real patient data and zero fabricated academic citations.
- [x] Translation routes match the specification (`EN -> FR -> HE -> EN` for `t1`–`t5`; `HE -> EN -> FR -> HE` for `t6`).
