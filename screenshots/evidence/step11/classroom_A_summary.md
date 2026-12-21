# Classroom Grid Summary — Version A (Reused From Bonus Grid With Provenance)

- **Subset Verification:** Programmatically verified via `orchestrator.grid.build_grid("classroom", "A")` vs. `build_grid("bonus", "A")` that all **20 classroom conditions** (`t1..t4 × {none 0.0, char 0.2, char 0.4, word 0.2, word 0.4} × seed 42`) are an **exact 100% subset** of the 198-loop Version A bonus grid (identical original texts, `noise.py` seed/level, Version A prompt hashes, translator/judge models, and judge rubric).
- **Reuse Policy:** Completed matching rows are extracted into `results/classroom-A.csv` with `source_provenance = reused_from_bonus_log_A` — **zero duplicate LLM inference calls**.
- **Current Coverage:** **`5 / 20` completed** (`t1`, `seed 42`); **`15 / 20` pending** (`t2`, `t3`, `t4`, `seed 42`, will populate automatically as the remaining 165 Version A bonus loops complete).

| Text | Noise | Level | Seed | Run ID (Reused From `runs/log-A.jsonl`) | Cosine Sim | Levenshtein Sim | Judge Score | Meaning Preserved | Isolation |
|---|---|---:|---:|---|---:|---:|---:|---|---|
| `t1` | `none` | `0.0` | `42` | `A-t1-none-0-s42-b15afb44` | `0.9930` | `0.8212` | `4` | `True` | `CLEAN_VERIFIED` |
| `t1` | `char` | `0.2` | `42` | `A-t1-char-20-s42-ef3a406c` | `0.9930` | `0.8212` | `4` | `True` | `CLEAN_VERIFIED` |
| `t1` | `char` | `0.4` | `42` | `A-t1-char-40-s42-524d9b14` | `0.9941` | `0.8362` | `4` | `True` | `CLEAN_VERIFIED` |
| `t1` | `word` | `0.2` | `42` | `A-t1-word-20-s42-0c5c8210` | `0.6709` | `0.7680` | `1` | `False` | `CLEAN_VERIFIED` |
| `t1` | `word` | `0.4` | `42` | `A-t1-word-40-s42-cbbcbf21` | `0.4598` | `0.5756` | `1` | `False` | `CLEAN_VERIFIED` |
