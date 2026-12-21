"""Offline unit tests for orchestrator/telemetry.py and cross-process storage safety.

ALL logs, transcripts, and records here are synthetic mocked fixtures in temp dirs.
"""

from __future__ import annotations

import csv
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from orchestrator.storage import ExperimentStore
from orchestrator.telemetry import (
    audit_ab2_judge_records,
    audit_run_records,
    parse_workflow_log,
    sanitize_no_personal_paths,
    save_ab2_audit_and_regenerate_csv,
    save_audit_and_regenerate_csv,
)


def _write_mock_transcript(
    brain_dir: pathlib.Path,
    cid: str,
    model: str,
    step0_text: str,
    finish_result: str,
    in_tok: int,
    cache_tok: int,
    out_tok: int,
    extra_tools: list[str] | None = None,
) -> pathlib.Path:
    tx_path = brain_dir / cid / ".system_generated" / "logs" / "transcript.jsonl"
    tx_path.parent.mkdir(parents=True, exist_ok=True)
    tcalls = [{"name": "finish", "args": {"result": json.dumps(finish_result)}}]
    for et in extra_tools or []:
        tcalls.append({"name": et, "args": {}})
    rows = [
        {"step_index": 0, "type": "USER_INPUT", "created_at": "2026-12-19T14:00:00Z", "content": f"<USER_REQUEST>\n{step0_text}\n</USER_REQUEST>"},
        {"step_index": 1, "type": "PLANNER_RESPONSE", "created_at": "2026-12-19T14:00:05Z", "model": model, "input_tokens": in_tok, "cache_read_tokens": cache_tok, "output_tokens": out_tok, "tool_calls": tcalls},
        {"step_index": 2, "type": "GENERIC", "created_at": "2026-12-19T14:00:06Z", "content": "done"},
    ]
    tx_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return tx_path


def _sample_jsonl_record(run_id: str) -> dict:
    raw_judge = json.dumps({
        "score": 4,
        "meaning_preserved": True,
        "names_ok": True,
        "numbers_ok": True,
        "negation_ok": True,
        "invented": False,
        "cosine_sim": 0.91,
        "levenshtein_sim": 0.85,
        "reason": "Synthetic mock fixture.",
    })
    return {
        "run_id": run_id,
        "experiment_key": "bonus|A|t1|none|0.0|42",
        "grid": "bonus",
        "version": "A",
        "text": "t1",
        "language": "English",
        "route": "EN -> FR -> HE -> EN",
        "noise": "none",
        "level": 0.0,
        "seed": 42,
        "original_text": "Original mock text.",
        "noisy_input": "Original mock text.",
        "intermediate_translations": [
            {"step": 1, "agent": "translator-fr", "direction": "English -> French", "output": "Texte francais mock.", "duration_seconds": 1.0},
            {"step": 2, "agent": "translator-he", "direction": "French -> Hebrew", "output": "טקסט עברי מדומה.", "duration_seconds": 1.0},
            {"step": 3, "agent": "translator-en", "direction": "Hebrew -> English", "output": "Final mock text.", "duration_seconds": 1.0},
        ],
        "final_translation": "Final mock text.",
        "prompt_hashes": {"translator-fr": "a", "translator-he": "b", "translator-en": "c", "judge": "d"},
        "translator_model": None,
        "judge_model": None,
        "conversation_ids": {"step1": None, "step2": None, "step3": None, "judge": None},
        "judge_raw_response": raw_judge,
        "judge_validated": json.loads(raw_judge),
        "cosine_sim": 0.91,
        "cosine_dist": 0.09,
        "levenshtein_sim": 0.85,
        "tokens": {"input_tokens": None, "cache_read_tokens": None, "output_tokens": None},
        "timestamps": {"started_at_utc": "2026-12-19T14:00:00Z", "completed_at_utc": "2026-12-19T14:00:10Z"},
        "duration_seconds": {"loop_wall_seconds": 10.0, "cumulative_agent_seconds": 4.0},
        "quota_observation": None,
        "cost_usd": None,
        "isolation_audit_status": "UNVERIFIED_NO_TRANSCRIPT_ID",
        "status": "completed",
        "errors_and_retries": [],
    }


class TestTelemetryAndLocking(unittest.TestCase):
    def test_verified_telemetry_backfill_preserves_raw_jsonl_and_updates_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            brain = root / "brain"
            rid = "A-t1-none-0-s42-mock1234"
            rec = _sample_jsonl_record(rid)
            jsonl_path = root / "log.jsonl"
            csv_path = root / "res.csv"
            audit_path = root / "audit.json"
            raw_before = json.dumps(rec, ensure_ascii=False) + "\n"
            jsonl_path.write_text(raw_before, encoding="utf-8")

            cids = ("11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222", "33333333-3333-3333-3333-333333333333", "44444444-4444-4444-4444-444444444444")
            _write_mock_transcript(brain, cids[0], "mock-flash", "Original mock text.", "Texte francais mock.", 1000, 0, 200)
            _write_mock_transcript(brain, cids[1], "mock-flash", "Texte francais mock.", "טקסט עברי מדומה.", 1100, 50, 210)
            _write_mock_transcript(brain, cids[2], "mock-flash", "טקסט עברי מדומה.", "Final mock text.", 1200, 0, 220)
            _write_mock_transcript(brain, cids[3], "mock-pro", "ORIGINAL:\nOriginal mock text.\nFINAL:\nFinal mock text.", rec["judge_raw_response"], 1300, 100, 300)

            wf_log = root / "task-999.log"
            wf_log.write_text(
                f"- [agent:translator-fr] [{rid}] t1 none0 s42 Step 1 (translator-fr): done ({cids[0]}): \"...\"\n"
                f"- [agent:translator-he] [{rid}] t1 none0 s42 Step 2 (translator-he): done ({cids[1]}): \"...\"\n"
                f"- [agent:translator-en] [{rid}] t1 none0 s42 Step 3 (translator-en): done ({cids[2]}): \"...\"\n"
                f"- [agent:judge] [{rid}] t1 none0 s42 Judge (pro): done ({cids[3]}): \"...\"\n"
                "Output:\n" + json.dumps({"outcomes": [{"run_id": rid}]}) + "\n",
                encoding="utf-8",
            )

            audit = save_audit_and_regenerate_csv(jsonl_path, csv_path, audit_path, [("conv/task-999", wf_log)], brain)
            self.assertEqual(audit["verified_runs"], 1)
            r_audit = audit["runs_by_id"][rid]
            self.assertEqual(r_audit["telemetry_status"], "VERIFIED")
            self.assertEqual(r_audit["isolation_audit_status"], "CLEAN_VERIFIED")
            self.assertEqual(r_audit["translator_model"], "mock-flash")
            self.assertEqual(r_audit["judge_model"], "mock-pro")
            self.assertEqual(r_audit["tokens"]["input_tokens"], 4600)
            self.assertEqual(r_audit["tokens"]["cache_read_tokens"], 150)
            self.assertEqual(r_audit["tokens"]["output_tokens"], 930)
            self.assertEqual(jsonl_path.read_text(encoding="utf-8"), raw_before)

            with csv_path.open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["input_tokens"], "4600")
            self.assertEqual(rows[0]["output_tokens"], "930")
            self.assertEqual(rows[0]["translator_model"], "mock-flash")
            self.assertEqual(rows[0]["judge_model"], "mock-pro")

    def test_mismatched_or_missing_transcript_marked_unverified_never_guessed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            brain = root / "brain"
            rid = "A-t1-none-0-s42-miss0001"
            rec = _sample_jsonl_record(rid)
            jsonl_path = root / "log.jsonl"
            jsonl_path.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")

            # Write wrong output in transcript so content verification must reject it
            _write_mock_transcript(brain, "aaaa1111-1111-1111-1111-111111111111", "mock-flash", "Wrong input", "Wrong output", 100, 0, 50)
            wf_log = root / "task-1.log"
            wf_log.write_text(
                f"- [agent:translator-fr] [{rid}] t1 none0 s42 Step 1 (translator-fr): done (aaaa1111-1111-1111-1111-111111111111): \"...\"\n"
                "Output:\n" + json.dumps({"outcomes": [{"run_id": rid}]}) + "\n",
                encoding="utf-8",
            )
            audit = audit_run_records(jsonl_path, [("task-1", wf_log)], brain)
            r_audit = audit["runs_by_id"][rid]
            self.assertEqual(r_audit["telemetry_status"], "UNVERIFIED")
            self.assertIsNone(r_audit["tokens"]["input_tokens"])
            self.assertIsNone(r_audit["translator_model"])

    def test_detects_contamination_and_scrubs_personal_paths(self) -> None:
        cleaned = sanitize_no_personal_paths({"p": r"C:\Users\alice\Desktop\file.txt", "u": "/Users/bob/x"})
        self.assertNotIn("alice", cleaned["p"])
        self.assertNotIn("bob", cleaned["u"])

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            brain = root / "brain"
            rid = "A-t1-none-0-s42-leak0001"
            rec = _sample_jsonl_record(rid)
            jsonl_path = root / "log.jsonl"
            jsonl_path.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
            cids = ("11111111-0000-0000-0000-000000000001", "22222222-0000-0000-0000-000000000002", "33333333-0000-0000-0000-000000000003", "44444444-0000-0000-0000-000000000004")
            _write_mock_transcript(brain, cids[0], "mock-flash", "Original mock text.", "Texte francais mock.", 100, 0, 20)
            _write_mock_transcript(brain, cids[1], "mock-flash", "Texte francais mock.", "טקסט עברי מדומה.", 100, 0, 20)
            _write_mock_transcript(brain, cids[2], "mock-flash", "טקסט עברי מדומה.", "Final mock text.", 100, 0, 20, extra_tools=["read_file"])
            _write_mock_transcript(brain, cids[3], "mock-pro", "ORIGINAL:\nOriginal mock text.\nFINAL:\nFinal mock text.", rec["judge_raw_response"], 100, 0, 20)
            wf_log = root / "task-2.log"
            wf_log.write_text(
                f"- [agent:translator-fr] [{rid}] Step 1 (translator-fr): done ({cids[0]}): \"...\"\n"
                f"- [agent:translator-he] [{rid}] Step 2 (translator-he): done ({cids[1]}): \"...\"\n"
                f"- [agent:translator-en] [{rid}] Step 3 (translator-en): done ({cids[2]}): \"...\"\n"
                f"- [agent:judge] [{rid}] Judge (pro): done ({cids[3]}): \"...\"\n"
                "Output:\n" + json.dumps({"outcomes": [{"run_id": rid}]}) + "\n",
                encoding="utf-8",
            )
            audit = audit_run_records(jsonl_path, [("task-2", wf_log)], brain)
            self.assertEqual(audit["runs_by_id"][rid]["isolation_audit_status"], "CONTAMINATED")

    def test_cross_process_concurrent_writes_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = pathlib.Path(tmp) / "concurrent.jsonl"
            csv_path = pathlib.Path(tmp) / "concurrent.csv"
            worker_code = (
                "import pathlib, sys\n"
                "from orchestrator.storage import ExperimentStore\n"
                "st = ExperimentStore(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))\n"
                "wid = int(sys.argv[3])\n"
                "for i in range(10):\n"
                "    st.append_record({'worker': wid, 'seq': i})\n"
            )
            procs = [
                subprocess.Popen([sys.executable, "-c", worker_code, str(log_path), str(csv_path), str(w)])
                for w in range(4)
            ]
            for p in procs:
                self.assertEqual(p.wait(timeout=30), 0)
            lines = [json.loads(l) for l in log_path.read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertEqual(len(lines), 40)
            self.assertEqual(len({(r["worker"], r["seq"]) for r in lines}), 40)

    def test_parses_truncated_antigravity_role_ellipsis(self) -> None:
        log_text = (
            "- [agent:translator-fr] [A-t1-char-20-s42-ef3a406c] t1 char20 s42 Step 1 (translato\u2026: "
            "done (b6d464e6-2e30-498e-8931-a0828609ba60): \"Bonjour\"\n"
            "- [agent:judge] [A-t1-char-20-s42-ef3a406c] t1 char20 s42 Judge (pro): "
            "done (714fe399-31a2-4b35-a4e8-75fc394ebdaa): \"{}\"\n"
        )
        parsed = parse_workflow_log(log_text, task_id="conv/task-511")
        self.assertEqual(parsed["workflow_task_id"], "task-511")
        self.assertEqual(len(parsed["agent_entries"]), 2)
        self.assertEqual(parsed["agent_entries"][0]["stage"], "step1")
        self.assertEqual(parsed["agent_entries"][0]["run_id_tag"], "A-t1-char-20-s42-ef3a406c")
        self.assertEqual(parsed["agent_entries"][1]["stage"], "judge")

    def test_workflow_uses_asyncio_to_thread_and_preserves_write_lock(self) -> None:
        wf_src = pathlib.Path("workflows/antigravity_workflow.py").read_text(encoding="utf-8")
        self.assertIn("asyncio.to_thread(_call_venv", wf_src)
        self.assertIn("await _call_venv_async(", wf_src)
        self.assertIn("async with WRITE_LOCK:", wf_src)
        # Ensure _run_one_job does not call blocking _call_venv directly
        run_one_block = wf_src.split("async def _run_one_job", 1)[1].split("phase(\"Prepare\")", 1)[0]
        self.assertNotIn("_call_venv(", run_one_block)

    def test_version_b_agent_suffix_and_ab2_judge_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            brain = root / "brain"
            rid = "B-t1-none-0-s42-mock5678"
            rec = _sample_jsonl_record(rid)
            rec["version"] = "B"
            jsonl_b = root / "log-B.jsonl"
            csv_b = root / "B.csv"
            audit_b = root / "B-audit.json"
            jsonl_b.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")

            cids = (
                "b1111111-1111-1111-1111-111111111111",
                "b2222222-2222-2222-2222-222222222222",
                "b3333333-3333-3333-3333-333333333333",
                "b4444444-4444-4444-4444-444444444444",
            )
            _write_mock_transcript(brain, cids[0], "mock-flash", "Original mock text.", "Texte francais mock.", 900, 0, 150)
            _write_mock_transcript(brain, cids[1], "mock-flash", "Texte francais mock.", "טקסט עברי מדומה.", 950, 0, 160)
            _write_mock_transcript(brain, cids[2], "mock-flash", "טקסט עברי מדומה.", "Final mock text.", 960, 0, 170)
            _write_mock_transcript(brain, cids[3], "mock-pro", "ORIGINAL:\nOriginal mock text.\nFINAL:\nFinal mock text.", rec["judge_raw_response"], 1200, 0, 250)

            wf_b = root / "task-b.log"
            wf_b.write_text(
                f"- [agent:translator-fr-b] [{rid}] Step 1 (translator-fr): done ({cids[0]}): \"...\"\n"
                f"- [agent:translator-he-b] [{rid}] Step 2 (translator-he): done ({cids[1]}): \"...\"\n"
                f"- [agent:translator-en-b] [{rid}] Step 3 (translator-en): done ({cids[2]}): \"...\"\n"
                f"- [agent:judge] [{rid}] Judge (pro): done ({cids[3]}): \"...\"\n"
                "Output:\n" + json.dumps({"outcomes": [{"run_id": rid}]}) + "\n",
                encoding="utf-8",
            )
            aud_b = save_audit_and_regenerate_csv(jsonl_b, csv_b, audit_b, [("task-b", wf_b)], brain)
            self.assertEqual(aud_b["verified_runs"], 1)
            self.assertEqual(aud_b["runs_by_id"][rid]["isolation_audit_status"], "CLEAN_VERIFIED")

            # A/B Test 2 standalone Flash judge verification & blinding check
            ab2_jsonl = root / "log-ab2.jsonl"
            ab2_csv = root / "ab2.csv"
            ab2_audit_path = root / "ab2-audit.json"
            ab2_rec = {
                "experiment": "ab_test_2_judge_flash",
                "pair_id": "P01",
                "run_id": rid,
                "text": "t1",
                "language": "English",
                "noise": "none",
                "level": 0.0,
                "seed": 42,
                "metrics": {"cosine_similarity": 0.91, "cosine_distance": 0.09, "levenshtein_similarity": 0.85},
                "judge_raw_response": rec["judge_raw_response"],
                "judge_validated": rec["judge_validated"],
                "judge_duration_seconds": 4.2,
                "status": "completed",
            }
            ab2_jsonl.write_text(json.dumps(ab2_rec, ensure_ascii=False) + "\n", encoding="utf-8")
            cid_fl = "f5555555-5555-5555-5555-555555555555"
            _write_mock_transcript(brain, cid_fl, "mock-flash", "ORIGINAL:\nOriginal mock text.\nFINAL:\nFinal mock text.", rec["judge_raw_response"], 800, 0, 120)
            wf_fl = root / "task-fl.log"
            wf_fl.write_text(
                f"- [agent:judge-flash] [P01|{rid}] Judge (flash): done ({cid_fl}): \"...\"\n"
                "Output:\n" + json.dumps({"outcomes": [{"pair_id": "P01"}]}) + "\n",
                encoding="utf-8",
            )
            aud2 = save_ab2_audit_and_regenerate_csv(ab2_jsonl, jsonl_b, ab2_csv, ab2_audit_path, [("task-fl", wf_fl)], brain)
            self.assertEqual(aud2["verified_pairs"], 1)
            self.assertEqual(aud2["pairs_by_id"]["P01"]["blinding_audit_status"], "BLINDED_VERIFIED")
            self.assertEqual(aud2["pairs_by_id"]["P01"]["judge_model"], "mock-flash")
            with ab2_csv.open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(rows[0]["input_tokens"], "800")
            self.assertEqual(rows[0]["output_tokens"], "120")
            self.assertEqual(rows[0]["judge_model"], "mock-flash")


if __name__ == "__main__":
    unittest.main()
