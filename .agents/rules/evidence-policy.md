---
description: Permanent evidence and screenshot collection policy for all Evals-Bonus project steps
alwaysApply: true
---

# Evals-Bonus Evidence & Screenshot Collection Rule

For every project step in `Evals-Bonus`:

1. Automatically collect genuine screenshots (`screenshots/stepNN/`) and/or sanitized fallback execution evidence (`screenshots/evidence/stepNN/`) without asking the student to capture screenshots manually.
2. Immediately update `screenshots/INDEX.md` and `screenshots/evidence_manifest.json` using the canonical categories (`Genuine live screenshot`, `Genuine retrospective screenshot`, `Original execution log`, `Exported execution evidence`, `Missing evidence`) and verify every referenced file exists.
3. Preserve actual terminal outputs, experimental results, audited agent telemetry, generated Matplotlib graphs, and unit test outputs.
4. Never rerun LLM experiments or consume inference quota solely for screenshot collection.
5. Never fabricate screenshots, render fake terminal PNGs as screenshots, or mix mocked test data into real results.
6. Scrub all personal filesystem paths (`C:\Users\<user>\`), credentials, API keys, and unrelated conversations from all GitHub-bound artifacts.
7. Keep full policy details synchronized with `docs/evidence_collection_policy.md`.
