"""Python 3.12 (.venv) helper CLI for A/B Test 2 (Independent Flash Judge on 48 Version A pairs).

Strictly blinded from human labels: reads ONLY `results/human_eval_key.csv` (for pair_id,
run_id, and precomputed deterministic metrics) and `runs/log-A.jsonl` (for verbatim
original_text and final_translation). Never opens human_rater_A.csv or human_rater_B.csv.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import sys
from typing import Any

from judge_validation import JudgeValidationError, parse_and_validate
from orchestrator.storage import _cross_process_lock

AB2_CSV_COLUMNS = (
    "pair_id",
    "run_id",
    "text",
    "language",
    "noise",
    "level",
    "seed",
    "cosine_sim",
    "cosine_dist",
    "levenshtein_sim",
    "judge_score",
    "meaning_preserved",
    "names_ok",
    "numbers_ok",
    "negation_ok",
    "invented",
    "reason",
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "seconds",
    "status",
    "judge_model",
)


def _judge_prompt_hash(versions_dir: pathlib.Path = pathlib.Path("versions")) -> str:
    body = (versions_dir / "judge.md").read_text(encoding="utf-8").strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def _load_completed_pair_ids(log_file: pathlib.Path) -> dict[str, dict[str, Any]]:
    completed: dict[str, dict[str, Any]] = {}
    if not log_file.is_file():
        return completed
    for line in log_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("status") == "completed" and rec.get("pair_id"):
            completed[rec["pair_id"]] = rec
    return completed


def _regenerate_ab2_csv(
    log_file: pathlib.Path,
    csv_file: pathlib.Path,
    audit_by_pair_id: dict[str, dict[str, Any]] | None = None,
) -> int:
    completed = _load_completed_pair_ids(log_file)
    csv_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = csv_file.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=AB2_CSV_COLUMNS)
        w.writeheader()
        for pid in sorted(completed.keys()):
            rec = completed[pid]
            j = rec["judge_validated"]
            m = rec["metrics"]
            audit = (audit_by_pair_id or {}).get(pid) or {}
            in_tok = audit.get("input_tokens") if audit.get("input_tokens") is not None else rec.get("input_tokens")
            out_tok = audit.get("output_tokens") if audit.get("output_tokens") is not None else rec.get("output_tokens")
            j_model = audit.get("judge_model") or rec.get("judge_model") or ""
            w.writerow({
                "pair_id": pid,
                "run_id": rec["run_id"],
                "text": rec["text"],
                "language": rec["language"],
                "noise": rec["noise"],
                "level": rec["level"],
                "seed": rec["seed"],
                "cosine_sim": f"{float(m['cosine_similarity']):.6f}",
                "cosine_dist": f"{float(m['cosine_distance']):.6f}",
                "levenshtein_sim": f"{float(m['levenshtein_similarity']):.6f}",
                "judge_score": j["score"],
                "meaning_preserved": j["meaning_preserved"],
                "names_ok": j["names_ok"],
                "numbers_ok": j["numbers_ok"],
                "negation_ok": j["negation_ok"],
                "invented": j["invented"],
                "reason": j["reason"],
                "input_tokens": "" if in_tok is None else in_tok,
                "output_tokens": "" if out_tok is None else out_tok,
                "cost_usd": "",
                "seconds": f"{float(rec['judge_duration_seconds']):.4f}" if rec.get("judge_duration_seconds") is not None else "",
                "status": rec["status"],
                "judge_model": j_model,
            })
    tmp.replace(csv_file)
    return len(completed)


def cmd_prepare(payload: dict[str, Any]) -> dict[str, Any]:
    key_file = pathlib.Path(payload.get("key_file", "results/human_eval_key.csv"))
    log_a_file = pathlib.Path(payload.get("log_a_file", "runs/log-A.jsonl"))
    log_file = pathlib.Path(payload.get("log_file", "runs/log-ab2-judge-flash.jsonl"))
    csv_file = pathlib.Path(payload.get("csv_file", "results/ab2_judge_flash.csv"))
    resume = bool(payload.get("resume", True))
    max_pairs = payload.get("max_pairs")

    # Index Version A completed texts by run_id (zero exposure to human labels)
    texts_by_run: dict[str, tuple[str, str]] = {}
    for line in log_a_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        if rec.get("status") == "completed" and rec.get("run_id"):
            texts_by_run[rec["run_id"]] = (rec["original_text"], rec["final_translation"])

    completed = _load_completed_pair_ids(log_file) if resume else {}
    all_jobs: list[dict[str, Any]] = []
    with key_file.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            pid = row["pair_id"].strip()
            rid = row["run_id"].strip()
            if rid not in texts_by_run:
                raise KeyError(f"run_id {rid} for {pid} not found in {log_a_file}")
            orig, fin = texts_by_run[rid]
            cos = float(row["cosine_sim"])
            lev = float(row["levenshtein_sim"])
            all_jobs.append({
                "pair_id": pid,
                "run_id": rid,
                "text": row["text"],
                "language": row["language"],
                "noise": row["noise"],
                "level": float(row["level"]),
                "seed": int(row["seed"]),
                "original_text": orig,
                "final_translation": fin,
                "metrics": {
                    "cosine_similarity": cos,
                    "levenshtein_similarity": lev,
                    "cosine_distance": round(1.0 - cos, 6),
                },
            })

    pending = [j for j in all_jobs if j["pair_id"] not in completed]
    if max_pairs is not None:
        pending = pending[: int(max_pairs)]

    return {
        "judge_prompt_hash": _judge_prompt_hash(),
        "log_file": str(log_file),
        "csv_file": str(csv_file),
        "total_pairs": len(all_jobs),
        "already_completed": len(completed),
        "scheduled_count": len(pending),
        "jobs": pending,
    }


def cmd_finalize(payload: dict[str, Any]) -> dict[str, Any]:
    job = payload["job"]
    log_file = pathlib.Path(payload["log_file"])
    csv_file = pathlib.Path(payload["csv_file"])
    metrics = job["metrics"]
    raw_judge = payload["judge_raw_response"]

    log_file.parent.mkdir(parents=True, exist_ok=True)
    with _cross_process_lock(log_file.with_suffix(".lock")):
        try:
            validated = parse_and_validate(raw_judge, expected_metrics=metrics)
            rec = {
                "experiment": "ab_test_2_judge_flash",
                "pair_id": job["pair_id"],
                "run_id": job["run_id"],
                "text": job["text"],
                "language": job["language"],
                "noise": job["noise"],
                "level": job["level"],
                "seed": job["seed"],
                "judge_prompt_hash": payload["judge_prompt_hash"],
                "metrics": metrics,
                "judge_raw_response": raw_judge,
                "judge_validated": validated,
                "judge_duration_seconds": payload["judge_duration_seconds"],
                "started_at_utc": payload["started_at_utc"],
                "completed_at_utc": payload["completed_at_utc"],
                "errors_and_retries": payload.get("errors_and_retries", []),
                "input_tokens": None,
                "output_tokens": None,
                "judge_model": None,
                "status": "completed",
            }
            with log_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
            rows = _regenerate_ab2_csv(log_file, csv_file)
            return {"ok": True, "status": "completed", "csv_rows": rows, "validated": validated}
        except JudgeValidationError as exc:
            failed = {
                "experiment": "ab_test_2_judge_flash",
                "pair_id": job["pair_id"],
                "run_id": job["run_id"],
                "judge_prompt_hash": payload["judge_prompt_hash"],
                "metrics": metrics,
                "judge_raw_response": raw_judge,
                "judge_duration_seconds": payload["judge_duration_seconds"],
                "started_at_utc": payload["started_at_utc"],
                "completed_at_utc": payload["completed_at_utc"],
                "errors_and_retries": payload.get("errors_and_retries", []) + [{"error": str(exc)}],
                "error": str(exc),
                "status": "failed",
            }
            with log_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failed, ensure_ascii=False) + "\n")
                fh.flush()
            rows = _regenerate_ab2_csv(log_file, csv_file)
            return {"ok": False, "status": "failed", "error": str(exc), "csv_rows": rows}


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "finalize"))
    args = parser.parse_args()
    payload = json.loads(sys.stdin.read())
    result = cmd_prepare(payload) if args.action == "prepare" else cmd_finalize(payload)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
