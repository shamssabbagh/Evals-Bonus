"""Offline unit tests for run_loop.py and orchestrator/* using synthetic MOCK fixtures.

ALL agent outputs in this test suite are synthetic mocked test fixtures stored strictly
inside temporary directories — NEVER real experimental results.
"""

from __future__ import annotations

import csv
import io
import json
import pathlib
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import judge_tools
import noise
import run_loop
from orchestrator.grid import build_grid, filter_specs, load_prompts
from orchestrator.runner import (
    AgentCallResult,
    IsolationViolationError,
    ModelDriftError,
    QuotaExceededError,
    run_experiment,
)
from orchestrator.storage import CSV_COLUMNS, CheckpointConflictError, ExperimentStore

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXTS_DIR = ROOT / "texts"
VERSIONS_DIR = ROOT / "versions"


class SyntheticMockBackend:
    """Thread-safe synthetic mock backend for offline orchestrator unit tests only."""

    def __init__(
        self,
        *,
        fail_judge_once: bool = False,
        always_fail_judge: bool = False,
        drift_model_after: int | None = None,
        simulate_file_leak: bool = False,
        raise_quota_after: int | None = None,
    ) -> None:
        self.fail_judge_once = fail_judge_once
        self.always_fail_judge = always_fail_judge
        self.drift_model_after = drift_model_after
        self.simulate_file_leak = simulate_file_leak
        self.raise_quota_after = raise_quota_after
        self._lock = threading.Lock()
        self.translate_calls: list[dict] = []
        self.judge_calls: list[dict] = []
        self._judge_fail_count = 0

    def translate(
        self,
        agent_name: str,
        direction: str,
        system_prompt: str,
        input_text: str,
        model_tier: str,
    ) -> AgentCallResult:
        with self._lock:
            call_num = len(self.translate_calls) + 1
            if self.raise_quota_after is not None and call_num > self.raise_quota_after:
                raise QuotaExceededError("SYNTHETIC_MOCK_QUOTA_EXCEEDED")
            self.translate_calls.append({
                "agent_name": agent_name,
                "direction": direction,
                "system_prompt": system_prompt,
                "input_text": input_text,
                "model_tier": model_tier,
            })
            model_id = (
                "mock-flash-drifted"
                if (self.drift_model_after is not None and call_num > self.drift_model_after)
                else "mock-gemini-flash"
            )
        file_tools = ["read_file"] if (self.simulate_file_leak and agent_name == "translator-en") else []
        out = f"[MOCK:{agent_name}] {input_text}"
        return AgentCallResult(
            output=out,
            conversation_id=f"mock-cid-t-{call_num}",
            model_id=model_id,
            duration_seconds=0.01,
            input_tokens=100,
            cache_read_tokens=0,
            output_tokens=50,
            tool_calls=["send_message"] + file_tools,
            workspace_file_tools=file_tools,
            cost_usd=None,
        )

    def judge(
        self,
        system_prompt: str,
        original_text: str,
        final_text: str,
        metrics: dict[str, float],
        model_tier: str,
    ) -> AgentCallResult:
        with self._lock:
            call_num = len(self.judge_calls) + 1
            self.judge_calls.append({
                "system_prompt": system_prompt,
                "original_text": original_text,
                "final_text": final_text,
                "metrics": metrics,
                "model_tier": model_tier,
            })
            if self.always_fail_judge:
                raw = "NOT VALID JSON (SYNTHETIC MOCK FAILURE)"
            elif self.fail_judge_once and self._judge_fail_count == 0:
                self._judge_fail_count += 1
                raw = "MALFORMED_ONCE_MOCK"
            else:
                raw = json.dumps({
                    "score": 4,
                    "meaning_preserved": True,
                    "names_ok": True,
                    "numbers_ok": True,
                    "negation_ok": True,
                    "invented": False,
                    "cosine_sim": round(metrics["cosine_similarity"], 6),
                    "levenshtein_sim": round(metrics["levenshtein_similarity"], 6),
                    "reason": "Synthetic mock fixture judgment for offline unit test.",
                })
        return AgentCallResult(
            output=raw,
            conversation_id=f"mock-cid-j-{call_num}",
            model_id="mock-gemini-pro",
            duration_seconds=0.02,
            input_tokens=120,
            cache_read_tokens=0,
            output_tokens=40,
            tool_calls=["send_message"],
            workspace_file_tools=[],
            cost_usd=None,
        )


def _fast_fake_eval(a: str, b: str) -> dict[str, float]:
    lev = judge_tools.levenshtein_sim(a, b)
    cos = 0.88 if a == b else 0.77
    return {
        "levenshtein_similarity": lev,
        "cosine_similarity": cos,
        "cosine_distance": 1.0 - cos,
    }


class TestRunLoopOrchestrator(unittest.TestCase):
    def test_run_loop_line_limit(self) -> None:
        lines = (ROOT / "run_loop.py").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 150, f"run_loop.py has {len(lines)} lines (>150)")

    def test_classroom_and_bonus_grid_counts_and_uniqueness(self) -> None:
        classroom = build_grid("classroom", "A", TEXTS_DIR)
        bonus = build_grid("bonus", "A", TEXTS_DIR)
        self.assertEqual(len(classroom), 20)
        self.assertEqual(len({s.key for s in classroom}), 20)
        self.assertEqual({s.text for s in classroom}, {"t1", "t2", "t3", "t4"})
        self.assertEqual({s.seed for s in classroom}, {42})

        self.assertEqual(len(bonus), 198)
        self.assertEqual(len({s.key for s in bonus}), 198)
        self.assertEqual({s.text for s in bonus}, {"t1", "t2", "t3", "t4", "t5", "t6"})
        self.assertEqual({s.seed for s in bonus}, {42, 43, 44})
        zero_conds = {(s.noise, s.level) for s in bonus if s.level == 0.0}
        self.assertEqual(zero_conds, {("none", 0.0)})
        char_lvls = sorted({s.level for s in bonus if s.noise == "char"})
        word_lvls = sorted({s.level for s in bonus if s.noise == "word"})
        self.assertEqual(char_lvls, [0.1, 0.2, 0.3, 0.4, 0.5])
        self.assertEqual(word_lvls, [0.1, 0.2, 0.3, 0.4, 0.5])

    def test_english_and_hebrew_routes(self) -> None:
        bonus = build_grid("bonus", "A", TEXTS_DIR)
        t1 = next(s for s in bonus if s.text == "t1")
        t6 = next(s for s in bonus if s.text == "t6")
        self.assertEqual(t1.language, "English")
        self.assertEqual([a for a, _ in t1.route], ["translator-fr", "translator-he", "translator-en"])
        self.assertEqual(t6.language, "Hebrew")
        self.assertEqual([a for a, _ in t6.route], ["translator-en", "translator-fr", "translator-he"])

    def test_version_a_and_b_loading_and_missing_version_rejected(self) -> None:
        prompts_a, hashes_a = load_prompts("A", VERSIONS_DIR)
        self.assertEqual(
            prompts_a["translator-fr"],
            "Translate the text you receive from English to French. Output only the translation.",
        )
        self.assertEqual(len(hashes_a), 4)

        prompts_b, hashes_b = load_prompts("B", VERSIONS_DIR)
        self.assertEqual(len(hashes_b), 4)
        self.assertEqual(hashes_a["judge"], hashes_b["judge"])
        self.assertNotEqual(hashes_a["translator-fr"], hashes_b["translator-fr"])

        # Verify missing prompt directory is cleanly rejected (tested via temp dir)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_versions = pathlib.Path(tmp) / "versions"
            (tmp_versions / "B").mkdir(parents=True)
            with self.assertRaises(FileNotFoundError):
                load_prompts("B", tmp_versions)

            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = run_loop.main([
                    "--version", "B",
                    "--grid", "classroom",
                    "--versions-dir", str(tmp_versions),
                    "--dry-run",
                ])
            self.assertEqual(rc, 2)
            self.assertIn("Version B is not ready", err_buf.getvalue())

    def test_dry_run_zero_inference_calls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = run_loop.main([
                    "--version", "A",
                    "--grid", "bonus",
                    "--workers", "4",
                    "--resume",
                    "--dry-run",
                    "--max-loops", "5",
                    "--log-file", str(pathlib.Path(tmp) / "log-A.jsonl"),
                    "--csv-file", str(pathlib.Path(tmp) / "A.csv"),
                ])
            self.assertEqual(rc, 0)
            plan = json.loads(out_buf.getvalue())
            self.assertEqual(plan["full_grid_loops"], 198)
            self.assertEqual(plan["scheduled_loops"], 5)
            self.assertTrue(plan["dry_run"])

    @mock.patch("orchestrator.runner.judge_tools.evaluate", side_effect=_fast_fake_eval)
    def test_pipeline_noise_once_clean_original_and_downstream_isolation(self, _mock_eval: mock.MagicMock) -> None:
        prompts, hashes = load_prompts("A", VERSIONS_DIR)
        specs = filter_specs(build_grid("bonus", "A", TEXTS_DIR), text="t4", noise_type="word", level=0.4, seed=42)
        self.assertEqual(len(specs), 1)
        clean_t4 = (TEXTS_DIR / "t4.txt").read_text(encoding="utf-8").strip()
        expected_noisy = noise.word_noise(clean_t4, 0.4, 42)
        self.assertNotEqual(clean_t4, expected_noisy)

        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            backend = SyntheticMockBackend()
            with mock.patch("orchestrator.runner.noise.apply_noise", wraps=noise.apply_noise) as spy_noise:
                summary = run_experiment(specs, prompts, hashes, store, backend, TEXTS_DIR, workers=1, resume=True)
                self.assertEqual(spy_noise.call_count, 1)

            self.assertEqual(summary["completed_this_run"], 1)
            self.assertEqual(len(backend.translate_calls), 3)
            c1, c2, c3 = backend.translate_calls
            self.assertEqual(c1["input_text"], expected_noisy)
            self.assertEqual(c2["input_text"], f"[MOCK:translator-fr] {expected_noisy}")
            self.assertEqual(c3["input_text"], f"[MOCK:translator-he] [MOCK:translator-fr] {expected_noisy}")
            self.assertEqual(backend.judge_calls[0]["original_text"], clean_t4)
            self.assertNotEqual(backend.judge_calls[0]["original_text"], expected_noisy)

    @mock.patch("orchestrator.runner.judge_tools.evaluate", side_effect=_fast_fake_eval)
    def test_safe_resume_duplicate_prevention_corrupted_line_and_csv_consistency(self, _mock_eval: mock.MagicMock) -> None:
        prompts, hashes = load_prompts("A", VERSIONS_DIR)
        specs = build_grid("classroom", "A", TEXTS_DIR)[:4]

        with tempfile.TemporaryDirectory() as tmp:
            log_path = pathlib.Path(tmp) / "log-A.jsonl"
            csv_path = pathlib.Path(tmp) / "A.csv"
            store = ExperimentStore(log_path, csv_path)
            backend = SyntheticMockBackend()

            s1 = run_experiment(specs, prompts, hashes, store, backend, TEXTS_DIR, workers=2, resume=True, max_loops=2)
            self.assertEqual(s1["completed_this_run"], 2)
            self.assertEqual(s1["csv_total_completed_rows"], 2)

            # Inject a truncated/corrupted partial line to test recovery
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write('{"run_id": "partial_crash_trunc\n')

            # Resume should skip first 2, detect corrupted line, and complete remaining 2
            s2 = run_experiment(specs, prompts, hashes, store, backend, TEXTS_DIR, workers=2, resume=True)
            self.assertEqual(s2["previously_completed"], 2)
            self.assertEqual(s2["completed_this_run"], 2)
            self.assertEqual(s2["csv_total_completed_rows"], 4)
            self.assertEqual(len(s2["corrupted_jsonl_lines"]), 1)

            # Re-running with resume=True schedules 0 loops (no duplicates)
            s3 = run_experiment(specs, prompts, hashes, store, backend, TEXTS_DIR, workers=2, resume=True)
            self.assertEqual(s3["scheduled"], 0)
            self.assertEqual(s3["csv_total_completed_rows"], 4)

            # Verify CSV columns & 1-to-1 match
            with csv_path.open("r", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                self.assertEqual(tuple(reader.fieldnames or ()), CSV_COLUMNS)
                rows = list(reader)
            self.assertEqual(len(rows), 4)

            # Verify prompt hash conflict detection
            altered_hashes = {**hashes, "translator-fr": "0000000000000000"}
            with self.assertRaises(CheckpointConflictError):
                store.load_checkpoint(expected_prompt_hashes=altered_hashes, strict_conflict_check=True)

    @mock.patch("orchestrator.runner.judge_tools.evaluate", side_effect=_fast_fake_eval)
    def test_failed_run_not_in_csv_and_retries_work(self, _mock_eval: mock.MagicMock) -> None:
        prompts, hashes = load_prompts("A", VERSIONS_DIR)
        specs = build_grid("classroom", "A", TEXTS_DIR)[:1]

        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            # Retry recovers after 1 transient malformed JSON
            s_ok = run_experiment(specs, prompts, hashes, store, SyntheticMockBackend(fail_judge_once=True), TEXTS_DIR, workers=1, max_retries=1)
            self.assertEqual(s_ok["completed_this_run"], 1)
            self.assertEqual(s_ok["csv_total_completed_rows"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            # Persistent failure is logged in JSONL but excluded from CSV
            s_fail = run_experiment(specs, prompts, hashes, store, SyntheticMockBackend(always_fail_judge=True), TEXTS_DIR, workers=1, max_retries=1)
            self.assertEqual(s_fail["completed_this_run"], 0)
            self.assertEqual(s_fail["failed_this_run"], 1)
            self.assertEqual(s_fail["csv_total_completed_rows"], 0)

    @mock.patch("orchestrator.runner.judge_tools.evaluate", side_effect=_fast_fake_eval)
    def test_parallel_write_safety_and_abort_guards(self, _mock_eval: mock.MagicMock) -> None:
        prompts, hashes = load_prompts("A", VERSIONS_DIR)
        specs = build_grid("bonus", "A", TEXTS_DIR)
        # Mix English + Hebrew in parallel batch of 8 with workers=4
        mixed = [s for s in specs if s.text in ("t1", "t6") and s.seed == 42 and s.noise == "char" and s.level <= 0.4]
        self.assertEqual(len(mixed), 8)

        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            s = run_experiment(mixed, prompts, hashes, store, SyntheticMockBackend(), TEXTS_DIR, workers=4, resume=True)
            self.assertEqual(s["completed_this_run"], 8)
            self.assertEqual(s["csv_total_completed_rows"], 8)

        # Isolation violation aborts scheduling
        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            s_iso = run_experiment(mixed[:4], prompts, hashes, store, SyntheticMockBackend(simulate_file_leak=True), TEXTS_DIR, workers=1)
            self.assertIn("IsolationViolationError", s_iso["aborted_reason"] or "")
            self.assertEqual(s_iso["csv_total_completed_rows"], 0)

        # Model drift aborts scheduling
        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            s_drift = run_experiment(mixed[:4], prompts, hashes, store, SyntheticMockBackend(drift_model_after=2), TEXTS_DIR, workers=1)
            self.assertIn("ModelDriftError", s_drift["aborted_reason"] or "")
            self.assertEqual(s_drift["csv_total_completed_rows"], 0)

        # Quota exceeded aborts scheduling
        with tempfile.TemporaryDirectory() as tmp:
            store = ExperimentStore(pathlib.Path(tmp) / "log.jsonl", pathlib.Path(tmp) / "res.csv")
            s_quota = run_experiment(mixed[:4], prompts, hashes, store, SyntheticMockBackend(raise_quota_after=3), TEXTS_DIR, workers=1)
            self.assertIn("QuotaExceededError", s_quota["aborted_reason"] or "")
            self.assertEqual(s_quota["completed_this_run"], 1)
            self.assertEqual(s_quota["csv_total_completed_rows"], 1)


if __name__ == "__main__":
    unittest.main()
