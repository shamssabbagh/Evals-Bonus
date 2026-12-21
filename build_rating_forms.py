"""Generate offline, strictly blinded HTML human-rating forms for Rater A and Rater B.

Reads ONLY the blinded CSV sheets (`results/human_rater_A.csv` and `results/human_rater_B.csv`)
and NEVER accesses `human_eval_key.csv`, `results/A.csv`, `runs/log-A.jsonl`, or any AI scores.
Produces two self-contained, zero-network HTML forms (`human_eval/rater_A_form.html` and
`human_eval/rater_B_form.html`) that export CSV files in the exact schema required by
`agreement.py` and `threshold.py`.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import pathlib
import sys
from typing import Any

ALLOWED_BLINDED_COLUMNS = ["pair_id", "original_text", "final_text", "human_kept", "notes"]

RATER_THEMES: dict[str, dict[str, str]] = {
    "A": {
        "label": "Rater A",
        "export_filename": "human_rater_A.csv",
        "progress_filename": "rater_A_progress.json",
        "storage_key": "evals_bonus_blind_human_eval_v1_rater_A",
        "accent": "#3730a3",
        "accent_hover": "#312e81",
        "accent_soft": "#eef2ff",
        "accent_border": "#c7d2fe",
        "badge_text": "#312e81",
    },
    "B": {
        "label": "Rater B",
        "export_filename": "human_rater_B.csv",
        "progress_filename": "rater_B_progress.json",
        "storage_key": "evals_bonus_blind_human_eval_v1_rater_B",
        "accent": "#0f766e",
        "accent_hover": "#115e59",
        "accent_soft": "#f0fdfa",
        "accent_border": "#99f6e4",
        "badge_text": "#115e59",
    },
}


def load_blinded_pairs(csv_path: pathlib.Path, *, require_blank: bool = True) -> list[dict[str, str]]:
    """Load anonymized pairs from a blinded rater CSV while enforcing strict schema blinding."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"Blinded rater CSV not found: {csv_path}")

    pairs: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != ALLOWED_BLINDED_COLUMNS:
            raise ValueError(
                f"Refusing to load {csv_path}: expected exact blinded columns "
                f"{ALLOWED_BLINDED_COLUMNS}, got {reader.fieldnames}."
            )
        for row in reader:
            pid = (row.get("pair_id") or "").strip()
            if not pid:
                continue
            if pid in seen_ids:
                raise ValueError(f"Duplicate pair_id {pid!r} in {csv_path}")
            seen_ids.add(pid)

            orig = row.get("original_text") or ""
            fin = row.get("final_text") or ""
            kept = (row.get("human_kept") or "").strip().lower()
            notes = (row.get("notes") or "").strip()

            if require_blank and (kept or notes):
                raise ValueError(
                    f"Source sheet {csv_path} already contains non-blank values at {pid}; "
                    "pass require_blank=False only for synthetic tests."
                )

            pairs.append({
                "pair_id": pid,
                "original_text": orig,
                "final_text": fin,
            })

    if not pairs:
        raise ValueError(f"No blinded pairs found in {csv_path}")
    return pairs


def _safe_inline_json(obj: Any) -> str:
    """Serialize JSON safely for embedding inside an HTML <script> block."""
    raw = json.dumps(obj, ensure_ascii=False)
    return (
        raw.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def build_form_html(
    rater_id: str,
    pairs: list[dict[str, str]],
    *,
    is_synthetic: bool = False,
) -> str:
    """Render a standalone offline HTML rating form for Rater A or Rater B."""
    rid = rater_id.strip().upper()
    if rid not in RATER_THEMES:
        raise ValueError(f"Unsupported rater_id {rater_id!r}; expected 'A' or 'B'.")
    if not pairs:
        raise ValueError("Cannot build rating form with zero pairs.")

    theme = dict(RATER_THEMES[rid])
    if is_synthetic:
        theme["export_filename"] = f"synthetic_human_rater_{rid}.csv"
        theme["progress_filename"] = f"synthetic_rater_{rid}_progress.json"
        theme["storage_key"] = f"evals_bonus_SYNTHETIC_fixture_v1_rater_{rid}"

    config_payload = {
        "raterId": rid,
        "raterLabel": theme["label"],
        "exportFilename": theme["export_filename"],
        "progressFilename": theme["progress_filename"],
        "storageKey": theme["storage_key"],
        "isSynthetic": bool(is_synthetic),
        "totalPairs": len(pairs),
    }

    synthetic_banner = ""
    if is_synthetic:
        synthetic_banner = (
            '<div class="synthetic-banner" role="alert">'
            "SYNTHETIC TEST FIXTURE — FOR AUTOMATED / UI TESTING ONLY (NOT REAL HUMAN RATINGS)"
            "</div>"
        )

    title_prefix = "[SYNTHETIC FIXTURE] " if is_synthetic else ""
    page_title = f"{title_prefix}Evals-Bonus — Blind Human Evaluation ({theme['label']})"

    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title)}</title>
<style>
  :root {{
    --bg: #f4f6f9;
    --surface: #ffffff;
    --surface-muted: #f8fafc;
    --border: #d8e0ea;
    --border-strong: #b6c3d4;
    --text: #0f172a;
    --text-muted: #475569;
    --accent: {theme["accent"]};
    --accent-hover: {theme["accent_hover"]};
    --accent-soft: {theme["accent_soft"]};
    --accent-border: {theme["accent_border"]};
    --badge-text: {theme["badge_text"]};
    --yes-bg: #ecfdf5;
    --yes-border: #10b981;
    --yes-text: #065f46;
    --yes-solid: #059669;
    --no-bg: #fef2f2;
    --no-border: #ef4444;
    --no-text: #991b1b;
    --no-solid: #dc2626;
    --warn-bg: #fffbeb;
    --warn-border: #f59e0b;
    --warn-text: #92400e;
    --shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
    --radius: 12px;
  }}

  * {{
    box-sizing: border-box;
  }}

  body {{
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--text);
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, "Noto Sans Hebrew", sans-serif;
    line-height: 1.55;
  }}

  .synthetic-banner {{
    background: #b45309;
    color: #ffffff;
    text-align: center;
    padding: 10px 16px;
    font-weight: 700;
    font-size: 0.9rem;
    letter-spacing: 0.04em;
  }}

  .app-shell {{
    max-width: 1120px;
    margin: 0 auto;
    padding: 20px 18px 48px;
  }}

  .top-header {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 5px solid var(--accent);
    border-radius: var(--radius);
    padding: 18px 22px;
    box-shadow: var(--shadow);
    margin-bottom: 16px;
  }}

  .header-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }}

  .title-block h1 {{
    margin: 0 0 4px;
    font-size: 1.38rem;
    font-weight: 700;
    color: var(--text);
  }}

  .title-block p {{
    margin: 0;
    color: var(--text-muted);
    font-size: 0.92rem;
  }}

  .rater-badge {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--accent-soft);
    color: var(--badge-text);
    border: 1px solid var(--accent-border);
    border-radius: 999px;
    padding: 7px 14px;
    font-weight: 700;
    font-size: 0.88rem;
    white-space: nowrap;
  }}

  .rater-dot {{
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--accent);
    display: inline-block;
  }}

  .progress-section {{
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
  }}

  .progress-meta {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    font-size: 0.9rem;
    margin-bottom: 8px;
  }}

  .progress-stats {{
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    align-items: center;
  }}

  .stat-pill {{
    font-weight: 600;
  }}

  .stat-yes {{
    color: var(--yes-text);
  }}

  .stat-no {{
    color: var(--no-text);
  }}

  .save-indicator {{
    font-size: 0.84rem;
    color: var(--text-muted);
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 3px 10px;
  }}

  .progress-track {{
    width: 100%;
    height: 11px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
  }}

  .progress-fill {{
    height: 100%;
    width: 0%;
    background: var(--accent);
    border-radius: 999px;
    transition: width 0.2s ease;
  }}

  details.instructions-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 14px 20px;
    box-shadow: var(--shadow);
    margin-bottom: 16px;
  }}

  details.instructions-card summary {{
    cursor: pointer;
    font-weight: 700;
    font-size: 0.98rem;
    color: var(--text);
    list-style: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
    user-select: none;
  }}

  details.instructions-card summary::-webkit-details-marker {{
    display: none;
  }}

  .summary-hint {{
    font-size: 0.82rem;
    font-weight: 500;
    color: var(--text-muted);
  }}

  .instructions-body {{
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
    font-size: 0.91rem;
  }}

  .blinding-notice {{
    background: var(--accent-soft);
    border-left: 4px solid var(--accent);
    border-radius: 6px;
    padding: 10px 14px;
    margin-bottom: 12px;
    color: var(--text);
  }}

  .rubric-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }}

  .rubric-box {{
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    background: var(--surface-muted);
  }}

  .rubric-box.yes-box {{
    border-color: #a7f3d0;
    background: #f0fdf8;
  }}

  .rubric-box.no-box {{
    border-color: #fecaca;
    background: #fff5f5;
  }}

  .rubric-box h3 {{
    margin: 0 0 8px;
    font-size: 0.93rem;
  }}

  .rubric-box ul {{
    margin: 0;
    padding-left: 18px;
  }}

  .rubric-box li {{
    margin-bottom: 5px;
  }}

  .pair-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px 22px;
    box-shadow: var(--shadow);
    margin-bottom: 16px;
  }}

  .pair-header {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding-bottom: 14px;
    margin-bottom: 16px;
    border-bottom: 1px solid var(--border);
  }}

  .pair-meta {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
  }}

  .pair-counter {{
    font-size: 1.08rem;
    font-weight: 700;
  }}

  .pill {{
    display: inline-flex;
    align-items: center;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
    border: 1px solid var(--border);
    background: var(--surface-muted);
    color: var(--text-muted);
  }}

  .pill-id {{
    background: var(--accent-soft);
    border-color: var(--accent-border);
    color: var(--badge-text);
  }}

  .pill-status-yes {{
    background: var(--yes-bg);
    border-color: var(--yes-border);
    color: var(--yes-text);
  }}

  .pill-status-no {{
    background: var(--no-bg);
    border-color: var(--no-border);
    color: var(--no-text);
  }}

  .texts-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 20px;
  }}

  .text-panel {{
    display: flex;
    flex-direction: column;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--surface-muted);
    overflow: hidden;
  }}

  .text-panel-header {{
    padding: 9px 14px;
    background: #eef2f6;
    border-bottom: 1px solid var(--border);
    font-size: 0.84rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: var(--text-muted);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}

  .text-content {{
    padding: 16px 18px;
    font-size: 1.04rem;
    line-height: 1.72;
    color: var(--text);
    white-space: pre-wrap;
    word-wrap: break-word;
    flex: 1;
    min-height: 170px;
  }}

  .text-ltr {{
    direction: ltr;
    text-align: left;
    unicode-bidi: plaintext;
  }}

  .text-rtl {{
    direction: rtl;
    text-align: right;
    unicode-bidi: plaintext;
    font-family: "Segoe UI", "Arial Hebrew", "David Libre", Arial, sans-serif;
    font-size: 1.1rem;
    line-height: 1.85;
  }}

  .decision-panel {{
    border-top: 1px solid var(--border);
    padding-top: 16px;
  }}

  .decision-prompt {{
    font-weight: 700;
    font-size: 1rem;
    margin: 0 0 12px;
  }}

  .choice-row {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 14px;
  }}

  .choice-btn {{
    appearance: none;
    border: 2px solid var(--border-strong);
    background: var(--surface);
    color: var(--text);
    border-radius: 10px;
    padding: 14px 16px;
    font-size: 1rem;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 3px;
    transition: all 0.15s ease;
  }}

  .choice-btn small {{
    font-size: 0.8rem;
    font-weight: 500;
    color: var(--text-muted);
  }}

  .choice-btn.btn-yes:hover {{
    border-color: var(--yes-border);
    background: var(--yes-bg);
  }}

  .choice-btn.btn-no:hover {{
    border-color: var(--no-border);
    background: var(--no-bg);
  }}

  .choice-btn.btn-yes.active {{
    border-color: var(--yes-solid);
    background: var(--yes-solid);
    color: #ffffff;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.22);
  }}

  .choice-btn.btn-yes.active small {{
    color: #d1fae5;
  }}

  .choice-btn.btn-no.active {{
    border-color: var(--no-solid);
    background: var(--no-solid);
    color: #ffffff;
    box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.22);
  }}

  .choice-btn.btn-no.active small {{
    color: #fee2e2;
  }}

  .notes-block {{
    margin-bottom: 16px;
  }}

  .notes-block label {{
    display: block;
    font-size: 0.86rem;
    font-weight: 600;
    color: var(--text-muted);
    margin-bottom: 5px;
  }}

  .notes-input {{
    width: 100%;
    padding: 10px 12px;
    border: 1px solid var(--border-strong);
    border-radius: 8px;
    font-size: 0.94rem;
    font-family: inherit;
    color: var(--text);
    background: var(--surface);
  }}

  .notes-input:focus {{
    outline: 2px solid var(--accent);
    outline-offset: 1px;
    border-color: var(--accent);
  }}

  .nav-bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
  }}

  .nav-buttons {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }}

  .btn {{
    appearance: none;
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--text);
    border-radius: 8px;
    padding: 9px 14px;
    font-size: 0.9rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease;
  }}

  .btn:hover:not(:disabled) {{
    background: #f1f5f9;
    border-color: #94a3b8;
  }}

  .btn:disabled {{
    opacity: 0.45;
    cursor: not-allowed;
  }}

  .btn-primary {{
    background: var(--accent);
    border-color: var(--accent);
    color: #ffffff;
  }}

  .btn-primary:hover:not(:disabled) {{
    background: var(--accent-hover);
    border-color: var(--accent-hover);
  }}

  .btn-danger {{
    color: var(--no-text);
    border-color: #fecaca;
    background: #fff5f5;
  }}

  .btn-danger:hover:not(:disabled) {{
    background: #fee2e2;
    border-color: #f87171;
  }}

  .auto-advance-label {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.85rem;
    color: var(--text-muted);
    cursor: pointer;
    user-select: none;
  }}

  .shortcut-hint {{
    margin-top: 8px;
    font-size: 0.8rem;
    color: var(--text-muted);
  }}

  .navigator-card,
  .actions-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 20px;
    box-shadow: var(--shadow);
    margin-bottom: 16px;
  }}

  .section-title {{
    margin: 0 0 10px;
    font-size: 0.95rem;
    font-weight: 700;
    color: var(--text);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }}

  .legend-row {{
    display: flex;
    gap: 12px;
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--text-muted);
  }}

  .legend-dot {{
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 3px;
    margin-right: 4px;
    vertical-align: middle;
  }}

  .pair-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(54px, 1fr));
    gap: 6px;
  }}

  .grid-cell {{
    appearance: none;
    border: 1px solid var(--border);
    background: var(--surface-muted);
    color: var(--text-muted);
    border-radius: 6px;
    padding: 6px 4px;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
    text-align: center;
  }}

  .grid-cell.rated-yes {{
    background: var(--yes-bg);
    border-color: var(--yes-border);
    color: var(--yes-text);
  }}

  .grid-cell.rated-no {{
    background: var(--no-bg);
    border-color: var(--no-border);
    color: var(--no-text);
  }}

  .grid-cell.current {{
    outline: 2px solid var(--accent);
    outline-offset: 1px;
    font-weight: 800;
  }}

  .actions-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
  }}

  .feedback-box {{
    margin-top: 12px;
    padding: 11px 14px;
    border-radius: 8px;
    font-size: 0.9rem;
    display: none;
  }}

  .feedback-box.visible {{
    display: block;
  }}

  .feedback-warn {{
    background: var(--warn-bg);
    border: 1px solid var(--warn-border);
    color: var(--warn-text);
  }}

  .feedback-success {{
    background: var(--yes-bg);
    border: 1px solid var(--yes-border);
    color: var(--yes-text);
  }}

  .feedback-error {{
    background: var(--no-bg);
    border: 1px solid var(--no-border);
    color: var(--no-text);
  }}

  .footer-note {{
    text-align: center;
    color: var(--text-muted);
    font-size: 0.82rem;
    margin-top: 12px;
  }}

  @media (max-width: 780px) {{
    .texts-grid,
    .rubric-grid,
    .choice-row {{
      grid-template-columns: 1fr;
    }}
  }}
</style>
</head>
<body>
{synthetic_banner}
<div class="app-shell">
  <header class="top-header">
    <div class="header-row">
      <div class="title-block">
        <h1>Evals-Bonus — Blind Human Meaning-Preservation Rating</h1>
        <p>Evaluate one anonymized Psychology text pair at a time. Works 100% offline.</p>
      </div>
      <div class="rater-badge" id="raterBadge">
        <span class="rater-dot" aria-hidden="true"></span>
        <span id="raterBadgeText">{html.escape(theme["label"])} — Independent Blind Form</span>
      </div>
    </div>

    <div class="progress-section">
      <div class="progress-meta">
        <div class="progress-stats">
          <span class="stat-pill" id="progressText">Progress: 0 / {len(pairs)} rated (0%)</span>
          <span class="stat-pill stat-yes" id="yesCountText">Yes: 0</span>
          <span class="stat-pill stat-no" id="noCountText">No: 0</span>
          <span class="stat-pill" id="remainingText">Remaining: {len(pairs)}</span>
        </div>
        <span class="save-indicator" id="saveIndicator" role="status" aria-live="polite">Ready (offline auto-save active)</span>
      </div>
      <div class="progress-track" role="progressbar" aria-valuemin="0" aria-valuemax="{len(pairs)}" aria-valuenow="0" id="progressBar">
        <div class="progress-fill" id="progressFill"></div>
      </div>
    </div>
  </header>

  <details class="instructions-card" open>
    <summary>
      <span>Rating Instructions &amp; Strict Blinding Protocol</span>
      <span class="summary-hint">Click to collapse / expand</span>
    </summary>
    <div class="instructions-body">
      <div class="blinding-notice">
        <strong>Strict Blinding &amp; Independence ({html.escape(theme["label"])}):</strong>
        Rate all {len(pairs)} anonymized pairs completely independently. Do <strong>not</strong> discuss pairs with the other rater, and do <strong>not</strong> open the unblinding key, automated metric tables, or analysis reports until both raters have exported their completed CSV files.
      </div>
      <div class="rubric-grid">
        <div class="rubric-box yes-box">
          <h3>Choose YES — Meaning Preserved (if ALL hold)</h3>
          <ul>
            <li><strong>Core meaning intact:</strong> A Psychology researcher or clinician reading the final text would draw the same substantive conclusion as from the original text.</li>
            <li><strong>Negations &amp; qualifiers intact:</strong> No critical negation (<em>not, never, without, did not, cannot, לא, מעולם לא, אינו</em>) is dropped or reversed.</li>
            <li><strong>Key facts intact:</strong> Essential numbers, percentages, statistics, dates, and primary person/entity names remain accurate (minor stylistic synonyms or standard Hebrew spelling variants like <em>נעם/נועם</em> are acceptable).</li>
            <li><strong>No hallucinations or refusals:</strong> No unrelated words, fabricated claims, or translation refusals distort the message.</li>
          </ul>
        </div>
        <div class="rubric-box no-box">
          <h3>Choose NO — Meaning Lost / Corrupted (if ANY occur)</h3>
          <ul>
            <li><strong>Meaning reversal / negation error:</strong> Any dropped or flipped negation (e.g., <em>irrelevant &rarr; relevant</em>, <em>never missed &rarr; missed</em>, <em>did not use &rarr; used</em>).</li>
            <li><strong>Substantive factual corruption:</strong> Materially corrupted person/patient names, altered dates, numbers, units, or misstated study design.</li>
            <li><strong>Nonsense word injection:</strong> Unrelated substituted words that disrupt comprehension or domain meaning.</li>
            <li><strong>Translation refusal:</strong> Final text refuses to translate or comments on corrupted input instead of conveying the source text.</li>
          </ul>
        </div>
      </div>
    </div>
  </details>

  <main class="pair-card" aria-label="Text pair evaluation">
    <div class="pair-header">
      <div class="pair-meta">
        <span class="pair-counter" id="pairCounter">Pair 1 of {len(pairs)}</span>
        <span class="pill pill-id" id="pairIdBadge">P01</span>
        <span class="pill" id="languageBadge">English · LTR</span>
      </div>
      <span class="pill" id="pairStatusBadge">Unrated</span>
    </div>

    <div class="texts-grid">
      <section class="text-panel" aria-label="Original Text">
        <div class="text-panel-header">
          <span>Original Text</span>
          <span id="origDirTag">LTR</span>
        </div>
        <div class="text-content text-ltr" id="originalText"></div>
      </section>

      <section class="text-panel" aria-label="Final Text">
        <div class="text-panel-header">
          <span>Final Translated Text</span>
          <span id="finalDirTag">LTR</span>
        </div>
        <div class="text-content text-ltr" id="finalText"></div>
      </section>
    </div>

    <div class="decision-panel">
      <p class="decision-prompt">Did the final text preserve the core meaning and critical facts of the original text?</p>
      <div class="choice-row">
        <button type="button" class="choice-btn btn-yes" id="btnYes" data-choice="yes" aria-pressed="false">
          <span>&#10003; Yes — Meaning Preserved</span>
          <small>Core meaning, negations &amp; key facts intact</small>
        </button>
        <button type="button" class="choice-btn btn-no" id="btnNo" data-choice="no" aria-pressed="false">
          <span>&#10007; No — Meaning Lost / Corrupted</span>
          <small>Meaning shifted, negation/fact corrupted, nonsense, or refusal</small>
        </button>
      </div>

      <div class="notes-block">
        <label for="notesInput">Optional Notes (brief one-line rationale, saved to the CSV <code>notes</code> column):</label>
        <input
          type="text"
          id="notesInput"
          class="notes-input"
          dir="auto"
          maxlength="300"
          placeholder="Optional rationale (e.g., dropped negation, researcher name altered, minor phrasing shift only)"
        >
      </div>

      <div class="nav-bar">
        <div class="nav-buttons">
          <button type="button" class="btn" id="btnPrev">&larr; Previous</button>
          <button type="button" class="btn btn-primary" id="btnNext">Next &rarr;</button>
          <button type="button" class="btn" id="btnNextUnrated">Jump to Next Unrated</button>
        </div>
        <label class="auto-advance-label">
          <input type="checkbox" id="autoAdvanceToggle">
          <span>Auto-advance after Yes/No</span>
        </label>
      </div>
      <div class="shortcut-hint">
        Keyboard shortcuts: <strong>Y</strong> = Yes &middot; <strong>N</strong> = No &middot; <strong>&larr;</strong> / <strong>&rarr;</strong> = Previous / Next (disabled while typing notes)
      </div>
    </div>
  </main>

  <section class="navigator-card" aria-label="Pair navigator">
    <div class="section-title">
      <span>Jump to Any Pair ({len(pairs)} Total)</span>
      <div class="legend-row">
        <span><span class="legend-dot" style="background:#f8fafc;border:1px solid #cbd5e1;"></span>Unrated</span>
        <span><span class="legend-dot" style="background:#ecfdf5;border:1px solid #10b981;"></span>Yes</span>
        <span><span class="legend-dot" style="background:#fef2f2;border:1px solid #ef4444;"></span>No</span>
      </div>
    </div>
    <div class="pair-grid" id="pairGrid"></div>
  </section>

  <section class="actions-card" aria-label="Save, Resume, and Export">
    <div class="section-title">
      <span>Save Progress, Resume Later &amp; Export Completed CSV</span>
    </div>
    <div class="actions-row">
      <button type="button" class="btn" id="btnSaveProgress">Save Progress (.json)</button>
      <button type="button" class="btn" id="btnLoadProgress">Resume from File (.json / .csv)</button>
      <button type="button" class="btn btn-primary" id="btnExportCsv">Export Completed CSV ({html.escape(theme["export_filename"])})</button>
      <button type="button" class="btn btn-danger" id="btnReset">Reset All Answers</button>
      <input type="file" id="resumeFileInput" accept=".json,.csv,text/csv,application/json" style="display:none;">
    </div>
    <div class="feedback-box" id="feedbackBox" role="status" aria-live="polite"></div>
  </section>

  <p class="footer-note">
    100% Offline Blinded Rating Form &middot; Exports exact UTF-8 CSV (<code>pair_id,original_text,final_text,human_kept,notes</code>) for <code>agreement.py</code> and <code>threshold.py</code>.
  </p>
</div>

<script>
(function () {{
  "use strict";

  const CONFIG = {_safe_inline_json(config_payload)};
  const PAIRS = {_safe_inline_json(pairs)};

  const state = {{
    currentIndex: 0,
    ratings: Object.create(null),
    autoAdvance: false
  }};

  const el = {{
    progressText: document.getElementById("progressText"),
    yesCountText: document.getElementById("yesCountText"),
    noCountText: document.getElementById("noCountText"),
    remainingText: document.getElementById("remainingText"),
    saveIndicator: document.getElementById("saveIndicator"),
    progressBar: document.getElementById("progressBar"),
    progressFill: document.getElementById("progressFill"),
    pairCounter: document.getElementById("pairCounter"),
    pairIdBadge: document.getElementById("pairIdBadge"),
    languageBadge: document.getElementById("languageBadge"),
    pairStatusBadge: document.getElementById("pairStatusBadge"),
    origDirTag: document.getElementById("origDirTag"),
    finalDirTag: document.getElementById("finalDirTag"),
    originalText: document.getElementById("originalText"),
    finalText: document.getElementById("finalText"),
    btnYes: document.getElementById("btnYes"),
    btnNo: document.getElementById("btnNo"),
    notesInput: document.getElementById("notesInput"),
    btnPrev: document.getElementById("btnPrev"),
    btnNext: document.getElementById("btnNext"),
    btnNextUnrated: document.getElementById("btnNextUnrated"),
    autoAdvanceToggle: document.getElementById("autoAdvanceToggle"),
    pairGrid: document.getElementById("pairGrid"),
    btnSaveProgress: document.getElementById("btnSaveProgress"),
    btnLoadProgress: document.getElementById("btnLoadProgress"),
    btnExportCsv: document.getElementById("btnExportCsv"),
    btnReset: document.getElementById("btnReset"),
    resumeFileInput: document.getElementById("resumeFileInput"),
    feedbackBox: document.getElementById("feedbackBox")
  }};

  const pairIdSet = new Set(PAIRS.map(function (p) {{ return p.pair_id; }}));

  function hasHebrew(text) {{
    return /[\\u0590-\\u05FF]/.test(text || "");
  }}

  function sanitizeNote(note) {{
    return String(note || "").replace(/[\\r\\n]+/g, " ").trim();
  }}

  function normalizeChoice(val) {{
    const s = String(val || "").trim().toLowerCase();
    return (s === "yes" || s === "no") ? s : "";
  }}

  function formatTimeNow() {{
    const d = new Date();
    const pad = function (n) {{ return String(n).padStart(2, "0"); }};
    return pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds());
  }}

  function showFeedback(kind, messageHtml) {{
    el.feedbackBox.className = "feedback-box visible feedback-" + kind;
    el.feedbackBox.innerHTML = messageHtml;
  }}

  function clearFeedback() {{
    el.feedbackBox.className = "feedback-box";
    el.feedbackBox.innerHTML = "";
  }}

  function escapeHtml(str) {{
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }}

  function getEntry(pairId) {{
    if (!state.ratings[pairId]) {{
      state.ratings[pairId] = {{ human_kept: "", notes: "" }};
    }}
    return state.ratings[pairId];
  }}

  function getSummary() {{
    let rated = 0;
    let yesCount = 0;
    let noCount = 0;
    const missing = [];
    for (let i = 0; i < PAIRS.length; i++) {{
      const pid = PAIRS[i].pair_id;
      const entry = state.ratings[pid];
      const choice = entry ? normalizeChoice(entry.human_kept) : "";
      if (choice === "yes") {{
        rated++;
        yesCount++;
      }} else if (choice === "no") {{
        rated++;
        noCount++;
      }} else {{
        missing.push(pid);
      }}
    }}
    return {{
      total: PAIRS.length,
      rated: rated,
      remaining: PAIRS.length - rated,
      yesCount: yesCount,
      noCount: noCount,
      missing: missing
    }};
  }}

  function saveToLocalStorage() {{
    const payload = {{
      schema_version: 1,
      rater: CONFIG.raterId,
      saved_at_utc: new Date().toISOString(),
      current_index: state.currentIndex,
      auto_advance: state.autoAdvance,
      ratings: state.ratings
    }};
    try {{
      window.localStorage.setItem(CONFIG.storageKey, JSON.stringify(payload));
      el.saveIndicator.textContent = "Saved locally at " + formatTimeNow();
      return true;
    }} catch (err) {{
      el.saveIndicator.textContent = "Browser localStorage unavailable — use Save Progress (.json)";
      return false;
    }}
  }}

  function loadFromLocalStorage() {{
    try {{
      const raw = window.localStorage.getItem(CONFIG.storageKey);
      if (!raw) return false;
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object") return false;
      if (parsed.rater && String(parsed.rater).toUpperCase() !== CONFIG.raterId) return false;
      applyLoadedRatings(parsed.ratings || {{}});
      if (Number.isInteger(parsed.current_index) && parsed.current_index >= 0 && parsed.current_index < PAIRS.length) {{
        state.currentIndex = parsed.current_index;
      }}
      state.autoAdvance = Boolean(parsed.auto_advance);
      el.autoAdvanceToggle.checked = state.autoAdvance;
      el.saveIndicator.textContent = "Restored saved progress";
      return true;
    }} catch (err) {{
      return false;
    }}
  }}

  function applyLoadedRatings(ratingsMap) {{
    let loadedCount = 0;
    const keys = Object.keys(ratingsMap || {{}});
    for (let i = 0; i < keys.length; i++) {{
      const pid = keys[i];
      if (!pairIdSet.has(pid)) continue;
      const item = ratingsMap[pid] || {{}};
      const choice = normalizeChoice(item.human_kept);
      const notes = sanitizeNote(item.notes);
      state.ratings[pid] = {{ human_kept: choice, notes: notes }};
      if (choice) loadedCount++;
    }}
    return loadedCount;
  }}

  function applyDirection(element, tagElement, text) {{
    const rtl = hasHebrew(text);
    element.setAttribute("dir", rtl ? "rtl" : "ltr");
    element.setAttribute("lang", rtl ? "he" : "en");
    element.classList.toggle("text-rtl", rtl);
    element.classList.toggle("text-ltr", !rtl);
    tagElement.textContent = rtl ? "Hebrew · RTL" : "English · LTR";
    return rtl;
  }}

  function renderGrid() {{
    const frag = document.createDocumentFragment();
    for (let i = 0; i < PAIRS.length; i++) {{
      const pair = PAIRS[i];
      const entry = state.ratings[pair.pair_id];
      const choice = entry ? normalizeChoice(entry.human_kept) : "";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "grid-cell";
      if (choice === "yes") btn.classList.add("rated-yes");
      if (choice === "no") btn.classList.add("rated-no");
      if (i === state.currentIndex) btn.classList.add("current");
      btn.textContent = pair.pair_id;
      btn.setAttribute("data-index", String(i));
      btn.setAttribute("aria-label", "Go to " + pair.pair_id + (choice ? " (rated " + choice + ")" : " (unrated)"));
      btn.addEventListener("click", function () {{
        state.currentIndex = i;
        saveToLocalStorage();
        renderAll();
      }});
      frag.appendChild(btn);
    }}
    el.pairGrid.innerHTML = "";
    el.pairGrid.appendChild(frag);
  }}

  function renderProgress() {{
    const s = getSummary();
    const pct = Math.round((s.rated / s.total) * 100);
    el.progressText.textContent = "Progress: " + s.rated + " / " + s.total + " rated (" + pct + "%)";
    el.yesCountText.textContent = "Yes: " + s.yesCount;
    el.noCountText.textContent = "No: " + s.noCount;
    el.remainingText.textContent = "Remaining: " + s.remaining;
    el.progressFill.style.width = pct + "%";
    el.progressBar.setAttribute("aria-valuenow", String(s.rated));
  }}

  function renderCurrentPair() {{
    const pair = PAIRS[state.currentIndex];
    const entry = getEntry(pair.pair_id);
    const choice = normalizeChoice(entry.human_kept);

    el.pairCounter.textContent = "Pair " + (state.currentIndex + 1) + " of " + PAIRS.length;
    el.pairIdBadge.textContent = pair.pair_id;

    el.originalText.textContent = pair.original_text;
    el.finalText.textContent = pair.final_text;

    const origRtl = applyDirection(el.originalText, el.origDirTag, pair.original_text);
    const finalRtl = applyDirection(el.finalText, el.finalDirTag, pair.final_text);
    el.languageBadge.textContent = (origRtl || finalRtl) ? "עברית (Hebrew) · RTL" : "English · LTR";

    el.pairStatusBadge.className = "pill";
    if (choice === "yes") {{
      el.pairStatusBadge.textContent = "Rated: Yes";
      el.pairStatusBadge.classList.add("pill-status-yes");
    }} else if (choice === "no") {{
      el.pairStatusBadge.textContent = "Rated: No";
      el.pairStatusBadge.classList.add("pill-status-no");
    }} else {{
      el.pairStatusBadge.textContent = "Unrated";
    }}

    el.btnYes.classList.toggle("active", choice === "yes");
    el.btnYes.setAttribute("aria-pressed", choice === "yes" ? "true" : "false");
    el.btnNo.classList.toggle("active", choice === "no");
    el.btnNo.setAttribute("aria-pressed", choice === "no" ? "true" : "false");

    el.notesInput.value = entry.notes || "";
    el.btnPrev.disabled = state.currentIndex === 0;
    el.btnNext.disabled = state.currentIndex === PAIRS.length - 1;
  }}

  function renderAll() {{
    renderProgress();
    renderCurrentPair();
    renderGrid();
  }}

  function findNextUnratedIndex(fromIndex) {{
    for (let offset = 1; offset <= PAIRS.length; offset++) {{
      const idx = (fromIndex + offset) % PAIRS.length;
      const entry = state.ratings[PAIRS[idx].pair_id];
      if (!entry || !normalizeChoice(entry.human_kept)) {{
        return idx;
      }}
    }}
    return -1;
  }}

  function setChoice(choice) {{
    const normalized = normalizeChoice(choice);
    if (!normalized) return;
    const pair = PAIRS[state.currentIndex];
    const entry = getEntry(pair.pair_id);
    entry.human_kept = normalized;
    clearFeedback();
    saveToLocalStorage();
    renderAll();

    if (state.autoAdvance) {{
      const nextIdx = findNextUnratedIndex(state.currentIndex);
      if (nextIdx !== -1 && nextIdx !== state.currentIndex) {{
        state.currentIndex = nextIdx;
        saveToLocalStorage();
        renderAll();
      }}
    }}
  }}

  function csvEscape(value) {{
    const str = String(value == null ? "" : value);
    if (/[",\\r\\n]/.test(str)) {{
      return '"' + str.replace(/"/g, '""') + '"';
    }}
    return str;
  }}

  function buildCsvString() {{
    const lines = ["pair_id,original_text,final_text,human_kept,notes"];
    for (let i = 0; i < PAIRS.length; i++) {{
      const pair = PAIRS[i];
      const entry = state.ratings[pair.pair_id] || {{ human_kept: "", notes: "" }};
      const row = [
        csvEscape(pair.pair_id),
        csvEscape(pair.original_text),
        csvEscape(pair.final_text),
        csvEscape(normalizeChoice(entry.human_kept)),
        csvEscape(sanitizeNote(entry.notes))
      ];
      lines.push(row.join(","));
    }}
    return "\\uFEFF" + lines.join("\\r\\n") + "\\r\\n";
  }}

  function parseCsvText(rawText) {{
    const text = String(rawText || "").replace(/^\\uFEFF/, "");
    const rows = [];
    let row = [];
    let field = "";
    let inQuotes = false;

    for (let i = 0; i < text.length; i++) {{
      const ch = text[i];
      if (inQuotes) {{
        if (ch === '"') {{
          if (text[i + 1] === '"') {{
            field += '"';
            i++;
          }} else {{
            inQuotes = false;
          }}
        }} else {{
          field += ch;
        }}
      }} else {{
        if (ch === '"') {{
          inQuotes = true;
        }} else if (ch === ",") {{
          row.push(field);
          field = "";
        }} else if (ch === "\\r") {{
          if (text[i + 1] === "\\n") i++;
          row.push(field);
          rows.push(row);
          row = [];
          field = "";
        }} else if (ch === "\\n") {{
          row.push(field);
          rows.push(row);
          row = [];
          field = "";
        }} else {{
          field += ch;
        }}
      }}
    }}
    if (field.length > 0 || row.length > 0) {{
      row.push(field);
      rows.push(row);
    }}
    return rows;
  }}

  function triggerDownload(filename, content, mimeType) {{
    const blob = new Blob([content], {{ type: mimeType }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () {{ URL.revokeObjectURL(url); }}, 1500);
  }}

  function exportCompletedCsv() {{
    const s = getSummary();
    if (s.remaining > 0) {{
      const preview = s.missing.slice(0, 12).join(", ") + (s.missing.length > 12 ? ", ..." : "");
      showFeedback(
        "warn",
        "<strong>Cannot export completed CSV yet:</strong> " + s.remaining + " of " + s.total +
        " pairs are still unrated (<code>" + escapeHtml(preview) + "</code>). " +
        "Complete all " + s.total + " pairs first, or use <strong>Save Progress (.json)</strong> to resume later."
      );
      const firstMissing = PAIRS.findIndex(function (p) {{ return p.pair_id === s.missing[0]; }});
      if (firstMissing !== -1) {{
        state.currentIndex = firstMissing;
        renderAll();
      }}
      return false;
    }}

    const csvText = buildCsvString();
    triggerDownload(CONFIG.exportFilename, csvText, "text/csv;charset=utf-8");
    saveToLocalStorage();
    showFeedback(
      "success",
      "<strong>Exported <code>" + escapeHtml(CONFIG.exportFilename) + "</code> (" + s.total + " / " + s.total + " pairs)!</strong> " +
      "Save or replace this file at <code>results/" + escapeHtml(CONFIG.exportFilename) + "</code> when ready."
    );
    return true;
  }}

  function saveProgressJson() {{
    const s = getSummary();
    const payload = {{
      schema_version: 1,
      rater: CONFIG.raterId,
      is_synthetic: CONFIG.isSynthetic,
      saved_at_utc: new Date().toISOString(),
      current_index: state.currentIndex,
      rated_count: s.rated,
      total_pairs: s.total,
      ratings: state.ratings
    }};
    triggerDownload(CONFIG.progressFilename, JSON.stringify(payload, null, 2), "application/json;charset=utf-8");
    saveToLocalStorage();
    showFeedback(
      "success",
      "Saved progress file <code>" + escapeHtml(CONFIG.progressFilename) + "</code> (" +
      s.rated + " / " + s.total + " pairs rated). Use <strong>Resume from File</strong> later to continue."
    );
  }}

  function handleResumeFile(file) {{
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function (ev) {{
      const text = String(ev.target.result || "");
      const lowerName = file.name.toLowerCase();
      try {{
        if (lowerName.endsWith(".json") || text.trim().startsWith("{{")) {{
          const parsed = JSON.parse(text);
          if (!parsed || typeof parsed !== "object" || !parsed.ratings) {{
            throw new Error("Invalid progress JSON structure.");
          }}
          if (parsed.rater && String(parsed.rater).toUpperCase() !== CONFIG.raterId) {{
            showFeedback(
              "error",
              "<strong>Blocked cross-rater import:</strong> This progress file belongs to <strong>Rater " +
              escapeHtml(String(parsed.rater).toUpperCase()) + "</strong>, not <strong>" +
              escapeHtml(CONFIG.raterLabel) + "</strong>. Each rater must stay strictly independent."
            );
            return;
          }}
          const count = applyLoadedRatings(parsed.ratings);
          if (Number.isInteger(parsed.current_index) && parsed.current_index >= 0 && parsed.current_index < PAIRS.length) {{
            state.currentIndex = parsed.current_index;
          }}
          saveToLocalStorage();
          renderAll();
          showFeedback("success", "Restored <strong>" + count + "</strong> saved ratings from <code>" + escapeHtml(file.name) + "</code>.");
        }} else {{
          const rows = parseCsvText(text);
          if (rows.length < 2) throw new Error("CSV contains no data rows.");
          const header = rows[0].map(function (h) {{ return h.trim(); }});
          const pidIdx = header.indexOf("pair_id");
          const keptIdx = header.indexOf("human_kept");
          const notesIdx = header.indexOf("notes");
          if (pidIdx === -1 || keptIdx === -1) {{
            throw new Error("CSV must include pair_id and human_kept columns.");
          }}
          const loadedMap = Object.create(null);
          for (let r = 1; r < rows.length; r++) {{
            const cols = rows[r];
            const pid = (cols[pidIdx] || "").trim();
            if (!pid || !pairIdSet.has(pid)) continue;
            loadedMap[pid] = {{
              human_kept: normalizeChoice(cols[keptIdx] || ""),
              notes: notesIdx !== -1 ? sanitizeNote(cols[notesIdx] || "") : ""
            }};
          }}
          const count = applyLoadedRatings(loadedMap);
          const nextUnrated = findNextUnratedIndex(-1);
          if (nextUnrated !== -1) state.currentIndex = nextUnrated;
          saveToLocalStorage();
          renderAll();
          showFeedback("success", "Loaded <strong>" + count + "</strong> ratings from CSV <code>" + escapeHtml(file.name) + "</code>.");
        }}
      }} catch (err) {{
        showFeedback("error", "<strong>Could not load file:</strong> " + escapeHtml(err.message || String(err)));
      }}
    }};
    reader.readAsText(file, "utf-8");
  }}

  el.btnYes.addEventListener("click", function () {{ setChoice("yes"); }});
  el.btnNo.addEventListener("click", function () {{ setChoice("no"); }});

  el.notesInput.addEventListener("input", function () {{
    const pair = PAIRS[state.currentIndex];
    getEntry(pair.pair_id).notes = el.notesInput.value;
    saveToLocalStorage();
  }});

  el.btnPrev.addEventListener("click", function () {{
    if (state.currentIndex > 0) {{
      state.currentIndex--;
      saveToLocalStorage();
      renderAll();
    }}
  }});

  el.btnNext.addEventListener("click", function () {{
    if (state.currentIndex < PAIRS.length - 1) {{
      state.currentIndex++;
      saveToLocalStorage();
      renderAll();
    }}
  }});

  el.btnNextUnrated.addEventListener("click", function () {{
    const idx = findNextUnratedIndex(state.currentIndex);
    if (idx === -1) {{
      showFeedback("success", "All " + PAIRS.length + " pairs are rated! You can now export your completed CSV.");
      return;
    }}
    state.currentIndex = idx;
    clearFeedback();
    saveToLocalStorage();
    renderAll();
  }});

  el.autoAdvanceToggle.addEventListener("change", function () {{
    state.autoAdvance = el.autoAdvanceToggle.checked;
    saveToLocalStorage();
  }});

  el.btnSaveProgress.addEventListener("click", saveProgressJson);
  el.btnLoadProgress.addEventListener("click", function () {{
    el.resumeFileInput.value = "";
    el.resumeFileInput.click();
  }});
  el.resumeFileInput.addEventListener("change", function () {{
    if (el.resumeFileInput.files && el.resumeFileInput.files[0]) {{
      handleResumeFile(el.resumeFileInput.files[0]);
    }}
  }});
  el.btnExportCsv.addEventListener("click", exportCompletedCsv);

  el.btnReset.addEventListener("click", function () {{
    const ok = window.confirm(
      "Clear all saved answers for " + CONFIG.raterLabel + "? This does not affect exported CSV or JSON files."
    );
    if (!ok) return;
    state.ratings = Object.create(null);
    state.currentIndex = 0;
    try {{ window.localStorage.removeItem(CONFIG.storageKey); }} catch (err) {{}}
    clearFeedback();
    el.saveIndicator.textContent = "Cleared saved answers";
    renderAll();
  }});

  document.addEventListener("keydown", function (ev) {{
    if (document.activeElement === el.notesInput || ev.ctrlKey || ev.metaKey || ev.altKey) {{
      return;
    }}
    if (ev.key === "y" || ev.key === "Y") {{
      ev.preventDefault();
      setChoice("yes");
    }} else if (ev.key === "n" || ev.key === "N") {{
      ev.preventDefault();
      setChoice("no");
    }} else if (ev.key === "ArrowLeft") {{
      if (state.currentIndex > 0) {{
        ev.preventDefault();
        state.currentIndex--;
        saveToLocalStorage();
        renderAll();
      }}
    }} else if (ev.key === "ArrowRight") {{
      if (state.currentIndex < PAIRS.length - 1) {{
        ev.preventDefault();
        state.currentIndex++;
        saveToLocalStorage();
        renderAll();
      }}
    }}
  }});

  window.EvalsRatingForm = {{
    config: CONFIG,
    getSummary: getSummary,
    buildCsvString: buildCsvString,
    parseCsvText: parseCsvText,
    exportCompletedCsv: exportCompletedCsv,
    setChoice: setChoice,
    goToPairId: function (pid) {{
      const idx = PAIRS.findIndex(function (p) {{ return p.pair_id === pid; }});
      if (idx !== -1) {{
        state.currentIndex = idx;
        renderAll();
        return true;
      }}
      return false;
    }}
  }};

  loadFromLocalStorage();
  const hashPid = (window.location.hash || "").replace(/^#/, "").trim();
  if (hashPid && pairIdSet.has(hashPid)) {{
    const hashIdx = PAIRS.findIndex(function (p) {{ return p.pair_id === hashPid; }});
    if (hashIdx !== -1) state.currentIndex = hashIdx;
  }}
  renderAll();
}})();
</script>
</body>
</html>
"""


def generate_forms(
    rater_a_csv: pathlib.Path,
    rater_b_csv: pathlib.Path,
    out_dir: pathlib.Path,
    *,
    is_synthetic: bool = False,
    require_blank: bool = True,
) -> dict[str, Any]:
    """Generate both offline HTML forms from blinded rater CSV sheets."""
    pairs_a = load_blinded_pairs(rater_a_csv, require_blank=require_blank)
    pairs_b = load_blinded_pairs(rater_b_csv, require_blank=require_blank)

    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = "synthetic_" if is_synthetic else ""
    path_a = out_dir / f"{prefix}rater_A_form.html"
    path_b = out_dir / f"{prefix}rater_B_form.html"

    html_a = build_form_html("A", pairs_a, is_synthetic=is_synthetic)
    html_b = build_form_html("B", pairs_b, is_synthetic=is_synthetic)

    path_a.write_text(html_a, encoding="utf-8")
    path_b.write_text(html_b, encoding="utf-8")

    return {
        "rater_A_form": str(path_a).replace("\\", "/"),
        "rater_B_form": str(path_b).replace("\\", "/"),
        "rater_A_pairs": len(pairs_a),
        "rater_B_pairs": len(pairs_b),
        "rater_A_bytes": path_a.stat().st_size,
        "rater_B_bytes": path_b.stat().st_size,
        "is_synthetic": is_synthetic,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build offline blinded HTML rating forms for Rater A and Rater B."
    )
    parser.add_argument("--rater-a", type=pathlib.Path, default=pathlib.Path("results/human_rater_A.csv"))
    parser.add_argument("--rater-b", type=pathlib.Path, default=pathlib.Path("results/human_rater_B.csv"))
    parser.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path("human_eval"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        summary = generate_forms(args.rater_a, args.rater_b, args.out_dir)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
