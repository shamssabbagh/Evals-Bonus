# Environment Setup & Verification — Evals-Bonus

**Date:** 2026-12-19  
**Workspace:** `<USER_HOME>/OneDrive\Desktop\Evals-Bonus`  
**Reference:** `evals-translation-loop-summary.pdf` (Part B, Section 15.2)

---

## 1. Runtime & Package Manager Versions

| Component | Verified Version | Path / Details |
|---|---|---|
| **`uv`** | `0.13.9 (6b2d39dcc 2026-11-17 x86_64-pc-windows-msvc)` | `<USER_HOME>/.local\bin\uv.exe` |
| **Python (project `.venv`)** | `CPython 3.12.16` | `<USER_HOME>/OneDrive\Desktop\Evals-Bonus\.venv\Scripts\python.exe` |
| **Python Pin** | `3.12` (`.python-version`) / `>=3.12,<3.13` (`pyproject.toml`) | Explicitly avoids broken Windows Store `python` alias |
| **Lockfile** | `uv.lock` | 79 packages resolved, 58 packages installed in `.venv` |

---

## 2. Installed Project Dependencies & Verified Versions

All required project libraries were installed via `uv sync --python 3.12` and verified via direct Python imports inside the `.venv`:

| Package | Installed Version | Import Verification |
|---|---|---|
| `sentence-transformers` | `6.3.0` | Passed |
| `rapidfuzz` | `4.0.1` | Passed |
| `numpy` | `2.5.5` | Passed |
| `pandas` | `3.1.2` | Passed |
| `matplotlib` | `3.11.2` | Passed |
| `scipy` | `1.18.1` | Passed |
| `scikit-learn` | `1.8.0` *(pinned in `pyproject.toml`)* | Passed |

Key transitive ML dependencies installed alongside `sentence-transformers`:
- `torch`: `2.16.0+cpu`
- `transformers`: `5.27.1`
- `huggingface-hub`: `2.8.0`
- `safetensors`: `0.8.0`
- `tokenizers`: `0.23.3`

---

## 3. Multilingual Embedding Model Verification

| Property | Verified Value |
|---|---|
| **Model Name** | `paraphrase-multilingual-MiniLM-L12-v2` |
| **Local Cache Location** | `<USER_HOME>/.cache\huggingface\hub\models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2` |
| **Offline Load Check (`local_files_only=True`)** | Passed (loaded cleanly with no network access) |
| **Embedding Dimension** | `384` (`model.get_embedding_dimension() == 384`) |
| **Output Matrix Shape (3 sentences)** | `(3, 384)` |

---

## 4. Semantic Similarity Smoke Test (Actual Results)

Three synthetic Psychology test sentences were encoded with `normalize_embeddings=True`, and cosine similarity was computed as the dot product of unit vectors:

- **Sentence A:** `"The patient experienced severe anxiety."`
- **Sentence B:** `"The patient suffered from intense anxiety."`
- **Sentence C:** `"The weather was sunny yesterday."`

| Pair | Cosine Similarity | Expected Behavior | Result |
|---|---:|---|---|
| **A – B** (semantically equivalent) | **`0.990587`** | High similarity (near `1.0`) | **PASS** |
| **A – C** (unrelated topic) | **`-0.059590`** | Low similarity (near `0.0`) | **PASS** |
| **Comparison (`A-B > A-C`)** | Margin = **`+1.050177`** | `Cosine(A, B) > Cosine(A, C)` | **PASSED** |

---

## 5. Reproduction Setup Commands

All commands use `uv` with Python 3.12 (never the Windows Store `python` alias):

```powershell
# 1. Sync reproducible Python 3.12 environment from pyproject.toml and uv.lock
uv sync --python 3.12

# 2. Download and cache the multilingual embedding model (requires internet once)
uv run python -c "from sentence_transformers import SentenceTransformer; m = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2'); print('MODEL_LOADED', m.get_embedding_dimension())"

# 3. Verify all library imports and run the offline semantic similarity smoke test
uv run python -c "
import sys, numpy as np, pandas as pd, matplotlib, scipy, sklearn, rapidfuzz, sentence_transformers
from sentence_transformers import SentenceTransformer

print('Python:', sys.version.split()[0], '| Executable:', sys.executable)
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2', local_files_only=True)
dim = model.get_embedding_dimension()
sentences = [
    'The patient experienced severe anxiety.',
    'The patient suffered from intense anxiety.',
    'The weather was sunny yesterday.',
]
emb = model.encode(sentences, normalize_embeddings=True)
sim_ab = float(np.dot(emb[0], emb[1]))
sim_ac = float(np.dot(emb[0], emb[2]))
assert dim == 384 and emb.shape == (3, 384) and sim_ab > sim_ac
print(f'dim={dim}, Cosine(A,B)={sim_ab:.6f}, Cosine(A,C)={sim_ac:.6f}')
"
```

---

## 6. Errors & Warnings Encountered and Their Solutions

1. **Windows Application Control blocked `scikit-learn==1.10.0` (`_isfinite` DLL):**
   - *Symptom:* Initial `uv sync` resolved the newest `scikit-learn==1.10.0`, which raised `ImportError: DLL load failed while importing _isfinite: An Application Control policy has blocked this file` during both `import sklearn` and `import sentence_transformers` (while `numpy`, `scipy`, `pandas`, `matplotlib`, `rapidfuzz`, `torch`, and `transformers` all loaded cleanly).
   - *Solution:* Tested and pinned an established PyPI release (`scikit-learn==1.8.0`) in `pyproject.toml`, regenerated `uv.lock`, and re-ran `uv sync --python 3.12`. Both `sklearn` and `sentence_transformers` then imported and executed cleanly without modifying any OS security policies.
2. **Broken Windows Store `python` alias:**
   - *Symptom:* Running bare `python` invokes `<USER_HOME>/AppData\Local\Microsoft\WindowsApps\python.exe` and fails with `ResourceUnavailable`.
   - *Solution:* Pinned `.python-version` to `3.12` and `requires-python = ">=3.12,<3.13"` in `pyproject.toml`, and execute all project commands through `uv run python ...`.
3. **OneDrive Hardlink Fallback Warning (`uv sync`):**
   - *Symptom:* `warning: Failed to hardlink files; falling back to full copy` because the workspace resides inside OneDrive while `uv`'s cache is on a separate directory/filesystem boundary.
   - *Solution:* Non-fatal (`uv` automatically copies files safely). Setting `UV_LINK_MODE=copy` or passing `--link-mode=copy` suppresses the warning if desired.
4. **Hugging Face Windows Symlink Warning:**
   - *Symptom:* `UserWarning: huggingface_hub cache-system uses symlinks by default ... your machine does not support them`.
   - *Solution:* Non-fatal; model files cache normally under `<USER_HOME>/.cache\huggingface\hub`. Setting `HF_HUB_DISABLE_SYMLINKS_WARNING=1` suppresses the warning.
5. **`sentence-transformers` v6 Method Rename (`FutureWarning`):**
   - *Symptom:* `get_sentence_embedding_dimension()` emits a `FutureWarning` in `sentence-transformers==6.3.0`.
   - *Solution:* Use `model.get_embedding_dimension()` in project scripts going forward.
