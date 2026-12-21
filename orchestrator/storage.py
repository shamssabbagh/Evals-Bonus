"""Thread-safe and cross-process-safe JSONL checkpointing and authoritative CSV output."""

from __future__ import annotations

import contextlib
import csv
import json
import os
import pathlib
import tempfile
import threading
import time
from dataclasses import dataclass
from typing import Any, Iterator

from judge_validation import JudgeValidationError, parse_and_validate

if os.name == "nt":
    import msvcrt
else:
    import fcntl

CSV_COLUMNS = (
    "run_id",
    "grid",
    "version",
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
    "translator_model",
    "judge_model",
)


class CheckpointConflictError(RuntimeError):
    """Raised when existing completed runs conflict with current prompts or models."""


@dataclass
class CheckpointSummary:
    completed_by_key: dict[str, dict[str, Any]]
    failed_count: int
    corrupted_lines: list[int]
    observed_prompt_hashes: dict[str, str] | None
    observed_translator_model: str | None
    observed_judge_model: str | None


@contextlib.contextmanager
def _cross_process_lock(lock_path: pathlib.Path, timeout: float = 30.0) -> Iterator[None]:
    """Acquire an OS-level exclusive lock file across independent processes."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    with lock_path.open("a+b") as fh:
        fh.seek(0)
        if fh.tell() == 0:
            fh.write(b"0")
            fh.flush()
        fh.seek(0)
        while True:
            try:
                if os.name == "nt":
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timed out waiting for cross-process lock: {lock_path}")
                time.sleep(0.02)
        try:
            yield
        finally:
            fh.seek(0)
            if os.name == "nt":
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _is_valid_completed_record(record: dict[str, Any]) -> bool:
    if record.get("status") != "completed":
        return False
    if not record.get("experiment_key") or not record.get("run_id"):
        return False
    if record.get("isolation_audit_status") == "CONTAMINATED":
        return False
    raw_judge = record.get("judge_raw_response")
    if not isinstance(raw_judge, str):
        return False
    metrics = {
        "cosine_similarity": record.get("cosine_sim"),
        "levenshtein_similarity": record.get("levenshtein_sim"),
    }
    try:
        validated = parse_and_validate(raw_judge, expected_metrics=metrics)
    except (JudgeValidationError, TypeError, ValueError):
        return False
    return validated == record.get("judge_validated")


class ExperimentStore:
    """Thread-safe and cross-process-safe JSONL log and authoritative CSV store."""

    def __init__(self, log_path: pathlib.Path, csv_path: pathlib.Path) -> None:
        self.log_path = log_path
        self.csv_path = csv_path
        self.lock_path = log_path.with_suffix(log_path.suffix + ".lock")
        self._lock = threading.Lock()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)

    def load_checkpoint(
        self,
        expected_prompt_hashes: dict[str, str] | None = None,
        strict_conflict_check: bool = True,
    ) -> CheckpointSummary:
        completed: dict[str, dict[str, Any]] = {}
        failed_count = 0
        corrupted_lines: list[int] = []
        observed_hashes: dict[str, str] | None = None
        observed_t_model: str | None = None
        observed_j_model: str | None = None

        if not self.log_path.is_file():
            return CheckpointSummary(completed, 0, [], None, None, None)

        with self._lock, _cross_process_lock(self.lock_path):
            raw_lines = self.log_path.read_text(encoding="utf-8").splitlines()

        for lineno, line in enumerate(raw_lines, start=1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                corrupted_lines.append(lineno)
                continue
            if not isinstance(rec, dict):
                corrupted_lines.append(lineno)
                continue
            if _is_valid_completed_record(rec):
                key = str(rec["experiment_key"])
                if key not in completed:
                    completed[key] = rec
                    if observed_hashes is None and isinstance(rec.get("prompt_hashes"), dict):
                        observed_hashes = rec["prompt_hashes"]
                    if observed_t_model is None and rec.get("translator_model"):
                        observed_t_model = str(rec["translator_model"])
                    if observed_j_model is None and rec.get("judge_model"):
                        observed_j_model = str(rec["judge_model"])
            else:
                failed_count += 1

        if strict_conflict_check and expected_prompt_hashes and observed_hashes:
            if observed_hashes != expected_prompt_hashes:
                raise CheckpointConflictError(
                    f"Prompt hash mismatch in existing log {self.log_path}: "
                    f"logged={observed_hashes} vs current={expected_prompt_hashes}"
                )

        return CheckpointSummary(
            completed_by_key=completed,
            failed_count=failed_count,
            corrupted_lines=corrupted_lines,
            observed_prompt_hashes=observed_hashes,
            observed_translator_model=observed_t_model,
            observed_judge_model=observed_j_model,
        )

    def append_record(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, ensure_ascii=False) + "\n"
        with self._lock, _cross_process_lock(self.lock_path):
            with self.log_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(line)
                fh.flush()
                os.fsync(fh.fileno())

    def regenerate_csv(self, audit_by_run_id: dict[str, dict[str, Any]] | None = None) -> int:
        """Regenerate authoritative CSV exclusively from validated completed JSONL records."""
        summary = self.load_checkpoint(strict_conflict_check=False)
        rows = [
            self._record_to_csv_row(rec, (audit_by_run_id or {}).get(rec["run_id"]))
            for rec in summary.completed_by_key.values()
        ]
        with self._lock, _cross_process_lock(self.lock_path):
            fd, tmp_name = tempfile.mkstemp(
                prefix=".tmp_results_", suffix=".csv", dir=str(self.csv_path.parent)
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
                    writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
                    writer.writeheader()
                    writer.writerows(rows)
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp_name, self.csv_path)
            except Exception:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise
        return len(rows)

    @staticmethod
    def _record_to_csv_row(
        rec: dict[str, Any],
        audit: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        jv = rec["judge_validated"]
        tokens = rec.get("tokens") or {}
        dur = rec.get("duration_seconds") or {}
        in_tok = tokens.get("input_tokens")
        out_tok = tokens.get("output_tokens")
        t_model = rec.get("translator_model")
        j_model = rec.get("judge_model")
        status = rec["status"]

        if audit and audit.get("telemetry_status") == "VERIFIED":
            a_tok = audit.get("tokens") or {}
            if in_tok is None:
                in_tok = a_tok.get("input_tokens")
            if out_tok is None:
                out_tok = a_tok.get("output_tokens")
            if t_model is None:
                t_model = audit.get("translator_model")
            if j_model is None:
                j_model = audit.get("judge_model")
            if audit.get("isolation_audit_status") == "CONTAMINATED":
                status = "contaminated"

        return {
            "run_id": rec["run_id"],
            "grid": rec["grid"],
            "version": rec["version"],
            "text": rec["text"],
            "language": rec["language"],
            "noise": rec["noise"],
            "level": rec["level"],
            "seed": rec["seed"],
            "cosine_sim": rec["cosine_sim"],
            "cosine_dist": rec["cosine_dist"],
            "levenshtein_sim": rec["levenshtein_sim"],
            "judge_score": jv["score"],
            "meaning_preserved": jv["meaning_preserved"],
            "names_ok": jv["names_ok"],
            "numbers_ok": jv["numbers_ok"],
            "negation_ok": jv["negation_ok"],
            "invented": jv["invented"],
            "reason": jv["reason"],
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "cost_usd": rec.get("cost_usd"),
            "seconds": dur.get("loop_wall_seconds"),
            "status": status,
            "translator_model": t_model,
            "judge_model": j_model,
        }
