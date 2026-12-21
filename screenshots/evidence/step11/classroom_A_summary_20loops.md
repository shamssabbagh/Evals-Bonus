# Classroom Grid Summary — Version A (Reused From Bonus Grid With Provenance)

- **Subset Verification:** Programmatically verified via `orchestrator.grid.build_grid("classroom", "A")` vs. `build_grid("bonus", "A")` that all **20 classroom conditions** (`t1..t4 × {none 0.0, char 0.2, char 0.4, word 0.2, word 0.4} × seed 42`) are an **exact 100% subset** of the 198-loop Version A bonus grid (identical original texts, `noise.py` seed/level, Version A prompt hashes, translator/judge models, and judge rubric).
- **Reuse Policy:** Completed matching rows are extracted into `results/classroom-A.csv` with `source_provenance = reused_from_bonus_log_A` — **zero duplicate LLM inference calls**.
- **Current Coverage:** **`20 / 20` completed (`100%`)** across `t1, t2, t3, t4` (`seed 42`); **`0 / 20` pending**.

| Text | Noise | Level | Seed | Run ID (Reused From `runs/log-A.jsonl`) | Cosine Sim | Levenshtein Sim | Judge Score | Meaning Preserved | Isolation |
|---|---|---:|---:|---|---:|---:|---:|---|---|
| `t1` | `none` | `0.0` | `42` | `A-t1-none-0-s42-b15afb44` | `0.9930` | `0.8212` | `4` | `True` | `CLEAN_VERIFIED` |
| `t1` | `char` | `0.2` | `42` | `A-t1-char-20-s42-ef3a406c` | `0.9930` | `0.8212` | `4` | `True` | `CLEAN_VERIFIED` |
| `t1` | `char` | `0.4` | `42` | `A-t1-char-40-s42-524d9b14` | `0.9941` | `0.8362` | `4` | `True` | `CLEAN_VERIFIED` |
| `t1` | `word` | `0.2` | `42` | `A-t1-word-20-s42-0c5c8210` | `0.6709` | `0.7680` | `1` | `False` | `CLEAN_VERIFIED` |
| `t1` | `word` | `0.4` | `42` | `A-t1-word-40-s42-cbbcbf21` | `0.4598` | `0.5756` | `1` | `False` | `CLEAN_VERIFIED` |
| `t2` | `none` | `0.0` | `42` | `A-t2-none-0-s42-66809d9e` | `0.9522` | `0.7818` | `3` | `True` | `CLEAN_VERIFIED` |
| `t2` | `char` | `0.2` | `42` | `A-t2-char-20-s42-7a09c6db` | `0.8810` | `0.7969` | `3` | `True` | `CLEAN_VERIFIED` |
| `t2` | `char` | `0.4` | `42` | `A-t2-char-40-s42-f0542338` | `0.9215` | `0.8014` | `2` | `False` | `CLEAN_VERIFIED` |
| `t2` | `word` | `0.2` | `42` | `A-t2-word-20-s42-c4417007` | `0.6197` | `0.6815` | `1` | `False` | `CLEAN_VERIFIED` |
| `t2` | `word` | `0.4` | `42` | `A-t2-word-40-s42-6cde295b` | `0.5771` | `0.6026` | `1` | `False` | `CLEAN_VERIFIED` |
| `t3` | `none` | `0.0` | `42` | `A-t3-none-0-s42-6319aaee` | `0.8260` | `0.6938` | `4` | `True` | `CLEAN_VERIFIED` |
| `t3` | `char` | `0.2` | `42` | `A-t3-char-20-s42-a0da2c19` | `0.9298` | `0.8116` | `4` | `True` | `CLEAN_VERIFIED` |
| `t3` | `char` | `0.4` | `42` | `A-t3-char-40-s42-c6d26501` | `0.9015` | `0.7679` | `3` | `True` | `CLEAN_VERIFIED` |
| `t3` | `word` | `0.2` | `42` | `A-t3-word-20-s42-b77f3e0a` | `0.5981` | `0.7145` | `1` | `False` | `CLEAN_VERIFIED` |
| `t3` | `word` | `0.4` | `42` | `A-t3-word-40-s42-f71da93b` | `0.5231` | `0.5122` | `1` | `False` | `CLEAN_VERIFIED` |
| `t4` | `none` | `0.0` | `42` | `A-t4-none-0-s42-b17054db` | `0.9934` | `0.9168` | `4` | `True` | `CLEAN_VERIFIED` |
| `t4` | `char` | `0.2` | `42` | `A-t4-char-20-s42-bc40cfde` | `0.9919` | `0.8992` | `3` | `True` | `CLEAN_VERIFIED` |
| `t4` | `char` | `0.4` | `42` | `A-t4-char-40-s42-daed99aa` | `0.9452` | `0.8789` | `3` | `True` | `CLEAN_VERIFIED` |
| `t4` | `word` | `0.2` | `42` | `A-t4-word-20-s42-9e2c0a53` | `0.5717` | `0.6860` | `1` | `False` | `CLEAN_VERIFIED` |
| `t4` | `word` | `0.4` | `42` | `A-t4-word-40-s42-5ca22aea` | `0.4868` | `0.5827` | `1` | `False` | `CLEAN_VERIFIED` |
