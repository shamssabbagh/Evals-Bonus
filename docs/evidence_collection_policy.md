# Permanent Evidence & Screenshot Collection Policy

This policy applies permanently to **all remaining and future steps** of the `Evals-Bonus` project (Steps 10 through final submission).

## Mandatory Rules

1. **Automatic Collection:** The agent automatically collects genuine screenshots and execution evidence at every project step without waiting for reminders.
2. **Step-Organized Storage:** Save all genuine screenshots in `screenshots/stepNN/` and all sanitized textual/JSON/Markdown/HTML fallback evidence in `screenshots/evidence/stepNN/` (where `NN` is the two-digit step number, e.g., `step10`, `step11`).
3. **Update Human Index:** Update `screenshots/INDEX.md` immediately whenever new evidence is added, ensuring zero broken file references.
4. **Update Machine Manifest:** Update `screenshots/evidence_manifest.json` immediately with filename, relative project path, step, lecturer requirement, description, original source, capture date, evidence category, live vs. retrospective status, and verification status.
5. **Preserve Actual Terminal Outputs:** Save genuine command outputs (CLI dry-runs, environment checks, metric outputs) verbatim after personal-path sanitization.
6. **Preserve Actual Experimental Results:** Archive genuine JSONL logs, CSV tables, and audited telemetry JSON without modifying raw experimental logs.
7. **Preserve Agent Execution Evidence:** Record verified conversation IDs, exact model identifiers, tool-call isolation audits, and token/quota telemetry from native Antigravity workflow logs and transcripts.
8. **Preserve Generated Graphs:** When plotting steps generate genuine Matplotlib figures (`.png` / `.svg`), save them in `results/` and index them in `screenshots/INDEX.md` and `screenshots/evidence_manifest.json` with relative links.
9. **Preserve Unit Test Results:** Capture actual `unittest` execution output at every step.
10. **Record Missing or Unsupported Evidence Honestly:** If a genuine GUI screenshot cannot be captured natively in a privacy-safe way, explicitly classify the target filename as `Missing evidence` with the exact technical reason.
11. **Prepare Relative Markdown Paths for Final `README.md`:** Use repository-relative POSIX paths (e.g., `screenshots/evidence/step10/pilot_results.md`, `results/graphs/...`) so every link renders cleanly on GitHub.
12. **Never Burden the Student:** Never ask the student to manually take screenshots.
13. **Never Rerun Experiments for Evidence:** Never rerun paid or quota-consuming LLM experiments solely to capture screenshots; recover saved genuine evidence instead and label it retrospectively.
14. **Never Fabricate Evidence:** Never generate fake screenshots, synthetic terminal renders presented as screenshots, placeholder images, or mock outputs disguised as live experimental runs.
15. **Strict Privacy & Security Hygiene:** Never include private account emails, credentials, API keys, `.env` secrets, unrelated chat histories, or personal filesystem paths (e.g., `C:\Users\<username>\`) in any submission artifact under `screenshots/`, `results/`, `runs/`, `docs/`, or `README.md`.

## Allowed Evidence Categories

- `Genuine live screenshot` — Captured natively during live execution (no synthetic rendering).
- `Genuine retrospective screenshot` — Captured natively from saved project evidence after execution, explicitly labeled retrospective.
- `Original execution log` — Raw/audited genuine execution log or data file (e.g., `runs/log-pilot-A.jsonl`, `results/pilot-A-audit.json`).
- `Exported execution evidence` — Sanitized Markdown, TXT, JSON, or HTML export generated directly from actual project files, logs, or zero-LLM local command outputs.
- `Missing evidence` — Target screenshot unavailable due to unsupported headless GUI capture or missing historical capture; explicitly recorded without broken links.
