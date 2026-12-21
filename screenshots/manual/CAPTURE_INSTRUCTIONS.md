# Manual Screenshot Capture Guide (`screenshots/manual/`)

## Assignment PDF Basis (Minimum Necessary Screenshots Only)
Dr. Yoram Segal's handbook requires:
- **Part B Sec. 15.1 (p. 33) & Sec. 15.13 (p. 43):** `README` with screenshots of *(1) the sensitivity graph, (2) the confusion matrix, and (3) a run of the manager/orchestrator agent*.
- **Part C Sec. 16.3 (p. 46):** Add screenshots of **the graphs** and **the runs** to `README.md`.

### Already Complete (Zero Manual Capture Needed)
All required high-resolution (300-DPI) graphs and confusion matrices are already genuine PNGs embedded directly in `README.md`:
- `results/noise-A.png` (Version A `mean ± SD` noise sensitivity)
- `results/confusion.png` (Human vs. Judge Pro & Cosine $\ge 0.85$ confusion matrices)
- `results/threshold.png` (Cosine `0.60–0.95` FP/FN & F1 threshold sweep)
- `results/ab1_prompt_comparison.png` (A/B Test 1 Version A vs. Version B)
- `results/ab2_judge_comparison.png` (A/B Test 2 Judge Pro vs. Judge Flash)

---

## Minimum Required Manual Screenshots (2 Essential Captures)

Capture ONLY the **2 genuine run screenshots** below using Windows Snipping Tool (`Win + Shift + S`, **Window Snip** mode so personal taskbar/desktop items are excluded), and save them in this exact folder (`screenshots/manual/`):

### 1. `screenshots/manual/01_orchestrator_run.png` *(Required — Sec. 15.13 & Sec. 16.3)*
- **What it proves:** Genuine Antigravity/CLI execution of the isolated multi-agent translation loop orchestrator (`run_loop.py`) and completed `198`-loop / `66`-loop datasets.
- **How to capture (zero LLM calls):**
  1. Open PowerShell 7 in `Evals-Bonus` (or Antigravity's integrated terminal).
  2. Run:
     ```powershell
     uv run python run_loop.py --version A --grid bonus --workers 4 --dry-run
     uv run python run_loop.py --version B --grid bonus --seed 42 --workers 4 --dry-run
     ```
  3. Capture the window showing `completed_already: 198`, `pending: 0` (Version A) and `completed_already: 66`, `pending: 0` (Version B) — or capture your Antigravity workflow completion pane showing a completed batch run.

### 2. `screenshots/manual/02_stats_and_audit_run.png` *(Required — Sec. 16.3 Bonus Runs)*
- **What it proves:** Genuine execution of the bonus statistical A/B analysis (`ab_test.py` via `analyze_ab_experiments.py`) and the deduplicated 10/90 audit (`compute_10_90_audit.py`).
- **How to capture (zero LLM calls):**
  1. In PowerShell 7 inside `Evals-Bonus`, run:
     ```powershell
     uv run python analyze_ab_experiments.py
     uv run python compute_10_90_audit.py
     ```
  2. Capture the terminal output showing the A/B Test 1 (`p = 0.1841`) & A/B Test 2 (`p = 0.0002`, `Holm p = 0.0006`) conclusions and the `1,118` unique verified calls / `114.74 min` wall-clock 10/90 summary.

---

## Optional Third Screenshot (Only If Desired — Not Mandatory)
- **`screenshots/manual/03_human_rating_form.png`** *(Optional)*: Open `human_eval/rater_A_form.html` locally in Chrome/Edge (hide bookmarks bar with `Ctrl + Shift + B`) showing one blinded pair to illustrate the bilingual EN/HE offline evaluation interface.

---

## Privacy Checklist Before Saving
- Crop tightly to the application/terminal window only.
- Ensure no personal browser bookmarks, email notifications, API keys, or unrelated desktop icons appear.
- Once saved, optionally link `screenshots/manual/01_orchestrator_run.png` and `screenshots/manual/02_stats_and_audit_run.png` in Section 8 of `README.md` before pushing via GitHub Desktop.
