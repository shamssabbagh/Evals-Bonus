"""Post-run Antigravity workflow log & transcript telemetry extractor and auditor.

Preserves raw experimental JSONL logs untouched, verifies every transcript association
by role AND exact input/output content matching, strips personal filesystem paths,
writes a separate keyed audit JSON file, and regenerates authoritative CSV summaries.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import re
from typing import Any

from orchestrator.storage import ExperimentStore

AGENT_LINE_RE = re.compile(
    r"^\s*-\s*\[agent:([^\]]+)\]\s+(.+?):\s+done\s+\(([0-9a-fA-F-]+)\):\s*(.*)$"
)
RUN_ID_TAG_RE = re.compile(r"^\[([^\]]+)\]\s+")
STEP_TAG_RE = re.compile(r"\bStep\s+([123])\b")
JUDGE_TAG_RE = re.compile(r"\bJudge\b")
LEGACY_COND_RE = re.compile(r"\b(t\d+)\s+(none|char|word)(\d+)\s+s(\d+)\b")

ALLOWED_BENIGN_TOOLS = frozenset({"finish", "send_message"})


def sanitize_no_personal_paths(obj: Any) -> Any:
    """Recursively strip Windows/POSIX user home prefixes if any accidentally appear."""
    if isinstance(obj, str):
        obj = re.sub(r"[A-Za-z]:\\Users\\[^\\]+\\", lambda _: "<USER_HOME>/", obj)
        obj = re.sub(r"/Users/[^/]+/", "<USER_HOME>/", obj)
        obj = re.sub(r"/home/[^/]+/", "<USER_HOME>/", obj)
        return obj
    if isinstance(obj, list):
        return [sanitize_no_personal_paths(v) for v in obj]
    if isinstance(obj, dict):
        return {k: sanitize_no_personal_paths(v) for k, v in obj.items()}
    return obj


def parse_workflow_log(log_text: str, task_id: str | None = None) -> dict[str, Any]:
    """Extract workflow agent conversation IDs and outcome run_ids from a task-*.log."""
    entries: list[dict[str, Any]] = []
    output_json: dict[str, Any] | None = None

    lines = log_text.splitlines()
    for idx, line in enumerate(lines):
        m = AGENT_LINE_RE.match(line)
        if m:
            agent_type, role_text, cid, preview = m.groups()
            rid_m = RUN_ID_TAG_RE.match(role_text)
            step_m = STEP_TAG_RE.search(role_text)
            cond_m = LEGACY_COND_RE.search(role_text)
            stage = f"step{step_m.group(1)}" if step_m else ("judge" if JUDGE_TAG_RE.search(role_text) else "unknown")
            entries.append({
                "agent_type": agent_type.strip(),
                "role": role_text.strip(),
                "conversation_id": cid.strip(),
                "run_id_tag": rid_m.group(1) if rid_m else None,
                "stage": stage,
                "cond_tag": (
                    (cond_m.group(1), cond_m.group(2), int(cond_m.group(3)), int(cond_m.group(4)))
                    if cond_m else None
                ),
                "preview": preview.strip(),
            })
        elif line.strip() == "Output:":
            raw_out = "\n".join(lines[idx + 1 :]).strip()
            try:
                output_json = json.loads(raw_out)
            except json.JSONDecodeError:
                output_json = None
            break

    short_task_id = task_id.split("/")[-1] if task_id else None
    return {
        "workflow_task_id": short_task_id,
        "agent_entries": entries,
        "output_json": output_json,
    }


def _extract_finish_result(rows: list[dict[str, Any]]) -> str | None:
    for r in rows:
        for tc in r.get("tool_calls", []):
            if tc.get("name") in ("finish", "send_message"):
                args = tc.get("args") or {}
                raw = args.get("result") if tc.get("name") == "finish" else args.get("Message")
                if isinstance(raw, str):
                    try:
                        decoded = json.loads(raw)
                        if isinstance(decoded, str):
                            return decoded.strip()
                    except json.JSONDecodeError:
                        return raw.strip()
    return None


def parse_transcript_jsonl(transcript_path: pathlib.Path) -> dict[str, Any]:
    """Parse a single Antigravity agent transcript.jsonl without leaking paths."""
    rows = [
        json.loads(line)
        for line in transcript_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise ValueError(f"Empty transcript: {transcript_path.name}")

    first_content = str(rows[0].get("content", ""))
    t_start = rows[0].get("created_at")
    t_end = rows[-1].get("created_at")
    duration: float | None = None
    if isinstance(t_start, str) and isinstance(t_end, str):
        dt0 = datetime.datetime.fromisoformat(t_start.replace("Z", "+00:00"))
        dt1 = datetime.datetime.fromisoformat(t_end.replace("Z", "+00:00"))
        duration = round((dt1 - dt0).total_seconds(), 4)

    models = sorted({str(r["model"]) for r in rows if r.get("model")})
    in_tok = sum(int(r.get("input_tokens", 0)) for r in rows if "input_tokens" in r)
    cache_tok = sum(int(r.get("cache_read_tokens", 0)) for r in rows if "cache_read_tokens" in r)
    out_tok = sum(int(r.get("output_tokens", 0)) for r in rows if "output_tokens" in r)
    has_tok = any("input_tokens" in r for r in rows)

    all_tools = [str(tc.get("name")) for r in rows for tc in r.get("tool_calls", []) if tc.get("name")]
    disallowed_tools = [t for t in all_tools if t not in ALLOWED_BENIGN_TOOLS]

    return {
        "model_ids": models,
        "exact_model_id": models[0] if len(models) == 1 else (",".join(models) if models else None),
        "input_tokens": in_tok if has_tok else None,
        "cache_read_tokens": cache_tok if has_tok else None,
        "output_tokens": out_tok if has_tok else None,
        "started_at_utc": t_start,
        "completed_at_utc": t_end,
        "transcript_duration_seconds": duration,
        "tool_calls": all_tools,
        "workspace_file_or_shell_tools": disallowed_tools,
        "isolation_status": "CONTAMINATED" if disallowed_tools else "CLEAN_VERIFIED",
        "step0_content": first_content,
        "finish_result": _extract_finish_result(rows),
    }


def _verify_stage_match(
    rec: dict[str, Any],
    stage: str,
    agent_type: str,
    tx: dict[str, Any],
) -> tuple[bool, str]:
    """Verify exact content alignment between a transcript and a logged run stage."""
    step0 = tx["step0_content"]
    fin = tx["finish_result"]

    if stage in ("step1", "step2", "step3"):
        idx = int(stage[-1]) - 1
        steps = rec.get("intermediate_translations") or []
        if idx >= len(steps):
            return False, "Missing intermediate step in JSONL record"
        step_rec = steps[idx]
        expected_agent = step_rec.get("agent")
        if agent_type != expected_agent and not (
            str(rec.get("version", "")).upper() == "B" and agent_type == f"{expected_agent}-b"
        ):
            return False, f"Agent mismatch: {agent_type} != {expected_agent}"
        expected_in = rec["noisy_input"] if idx == 0 else steps[idx - 1]["output"]
        expected_out = step_rec["output"].strip()
        if expected_in.strip() not in step0:
            return False, f"{stage} transcript input does not match logged input"
        if fin is None or fin.strip() != expected_out:
            return False, f"{stage} transcript finish output does not match logged output"
        return True, "VERIFIED"

    if stage == "judge":
        if agent_type != "judge":
            return False, f"Expected judge agent, got {agent_type}"
        orig = rec["original_text"].strip()
        final_t = (rec.get("final_translation") or "").strip()
        expected_raw = (rec.get("judge_raw_response") or "").strip()
        if orig not in step0 or final_t not in step0:
            return False, "Judge transcript input missing original or final text"
        if fin is None or fin.strip() != expected_raw:
            return False, "Judge transcript finish output does not match logged judge_raw_response"
        return True, "VERIFIED"

    return False, f"Unknown stage: {stage}"


def audit_run_records(
    jsonl_path: pathlib.Path,
    workflow_logs: list[tuple[str, pathlib.Path]],
    brain_dir: pathlib.Path,
    quota_by_run_id: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Match workflow logs and transcripts to completed JSONL records with strict content verification."""
    parsed_logs = [
        parse_workflow_log(p.read_text(encoding="utf-8"), task_id=tid)
        for tid, p in workflow_logs
    ]

    raw_records = [
        json.loads(line)
        for line in jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    runs_by_id: dict[str, dict[str, Any]] = {}
    for rec in raw_records:
        if not isinstance(rec, dict) or not rec.get("run_id"):
            continue
        rid = str(rec["run_id"])
        rec_cond = (rec["text"], rec["noise"], int(round(float(rec["level"]) * 100)), int(rec["seed"]))

        matched_task_id: str | None = None
        candidates_by_stage: dict[str, list[tuple[str | None, dict[str, Any]]]] = {}
        for plog in parsed_logs:
            out_json = plog.get("output_json") or {}
            out_rids = {o.get("run_id") for o in out_json.get("outcomes", []) if isinstance(o, dict)}
            if rid in out_rids:
                matched_task_id = plog["workflow_task_id"]
            for ent in plog["agent_entries"]:
                if ent["run_id_tag"] == rid or (ent["run_id_tag"] is None and rid in out_rids and ent["cond_tag"] == rec_cond):
                    candidates_by_stage.setdefault(ent["stage"], []).append((plog["workflow_task_id"], ent))

        stage_audits: list[dict[str, Any]] = []
        all_verified = True
        any_contaminated = False
        unverified_reasons: list[str] = []

        for stage in ("step1", "step2", "step3", "judge"):
            cands = candidates_by_stage.get(stage, [])
            verified_entry: dict[str, Any] | None = None
            last_reason = f"No workflow log entry found for {stage}"
            for task_id, ent in cands:
                cid = ent["conversation_id"]
                tx_path = brain_dir / cid / ".system_generated" / "logs" / "transcript.jsonl"
                if not tx_path.is_file():
                    last_reason = f"Transcript file missing for {stage} ({cid})"
                    continue
                tx = parse_transcript_jsonl(tx_path)
                ok, reason = _verify_stage_match(rec, stage, ent["agent_type"], tx)
                if ok:
                    matched_task_id = matched_task_id or task_id
                    if tx["isolation_status"] == "CONTAMINATED":
                        any_contaminated = True
                    verified_entry = {
                        "stage": stage,
                        "agent": ent["agent_type"],
                        "conversation_id": cid,
                        "exact_model_id": tx["exact_model_id"],
                        "input_tokens": tx["input_tokens"],
                        "cache_read_tokens": tx["cache_read_tokens"],
                        "output_tokens": tx["output_tokens"],
                        "started_at_utc": tx["started_at_utc"],
                        "completed_at_utc": tx["completed_at_utc"],
                        "transcript_duration_seconds": tx["transcript_duration_seconds"],
                        "tool_calls": tx["tool_calls"],
                        "workspace_file_or_shell_tools": tx["workspace_file_or_shell_tools"],
                        "isolation_status": tx["isolation_status"],
                        "verification": "VERIFIED",
                    }
                    break
                last_reason = reason

            if verified_entry is None:
                all_verified = False
                unverified_reasons.append(last_reason)
                stage_audits.append({
                    "stage": stage,
                    "conversation_id": None,
                    "exact_model_id": None,
                    "input_tokens": None,
                    "cache_read_tokens": None,
                    "output_tokens": None,
                    "tool_calls": [],
                    "workspace_file_or_shell_tools": [],
                    "isolation_status": "UNVERIFIED",
                    "verification": "UNVERIFIED",
                    "reason": last_reason,
                })
            else:
                stage_audits.append(verified_entry)

        if all_verified:
            t_models = sorted({s["exact_model_id"] for s in stage_audits[:3] if s["exact_model_id"]})
            j_model = stage_audits[3]["exact_model_id"]
            in_sum = sum(s["input_tokens"] for s in stage_audits if s["input_tokens"] is not None)
            cache_sum = sum(s["cache_read_tokens"] for s in stage_audits if s["cache_read_tokens"] is not None)
            out_sum = sum(s["output_tokens"] for s in stage_audits if s["output_tokens"] is not None)
            tok_block = {"input_tokens": in_sum, "cache_read_tokens": cache_sum, "output_tokens": out_sum}
            t_model_str = t_models[0] if len(t_models) == 1 else (",".join(t_models) if t_models else None)
            iso_status = "CONTAMINATED" if any_contaminated else "CLEAN_VERIFIED"
            tel_status = "VERIFIED"
        else:
            tok_block = {"input_tokens": None, "cache_read_tokens": None, "output_tokens": None}
            t_model_str = None
            j_model = None
            iso_status = "UNVERIFIED"
            tel_status = "UNVERIFIED"

        runs_by_id[rid] = {
            "run_id": rid,
            "experiment_key": rec.get("experiment_key"),
            "workflow_task_id": matched_task_id,
            "telemetry_status": tel_status,
            "isolation_audit_status": iso_status,
            "translator_model": t_model_str,
            "judge_model": j_model,
            "distinct_models_verified": bool(t_model_str and j_model and t_model_str != j_model),
            "tokens": tok_block,
            "quota_observation": (quota_by_run_id or {}).get(rid),
            "cost_usd": None,
            "stages": stage_audits,
            "unverified_reasons": unverified_reasons,
        }

    return sanitize_no_personal_paths({
        "audited_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_jsonl": str(jsonl_path).replace("\\", "/"),
        "total_runs_audited": len(runs_by_id),
        "verified_runs": sum(1 for r in runs_by_id.values() if r["telemetry_status"] == "VERIFIED"),
        "unverified_runs": sum(1 for r in runs_by_id.values() if r["telemetry_status"] != "VERIFIED"),
        "runs_by_id": runs_by_id,
    })


def save_audit_and_regenerate_csv(
    jsonl_path: pathlib.Path,
    csv_path: pathlib.Path,
    audit_path: pathlib.Path,
    workflow_logs: list[tuple[str, pathlib.Path]],
    brain_dir: pathlib.Path,
    quota_by_run_id: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Write sanitized separate audit JSON and regenerate authoritative CSV without mutating raw JSONL."""
    audit = audit_run_records(jsonl_path, workflow_logs, brain_dir, quota_by_run_id=quota_by_run_id)
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    store = ExperimentStore(jsonl_path, csv_path)
    csv_rows = store.regenerate_csv(audit_by_run_id=audit["runs_by_id"])
    audit["csv_rows_regenerated"] = csv_rows
    return audit


def audit_ab2_judge_records(
    ab2_jsonl_path: pathlib.Path,
    log_a_jsonl_path: pathlib.Path,
    workflow_logs: list[tuple[str, pathlib.Path]],
    brain_dir: pathlib.Path,
    expected_agent_type: str = "judge-flash",
) -> dict[str, Any]:
    """Verify A/B Test 2 standalone judge transcripts against Version A pairs and raw judge responses."""
    parsed_logs = [
        parse_workflow_log(p.read_text(encoding="utf-8"), task_id=tid)
        for tid, p in workflow_logs
    ]

    texts_by_run: dict[str, tuple[str, str]] = {}
    for line in log_a_jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec_a = json.loads(line)
        if rec_a.get("status") == "completed" and rec_a.get("run_id"):
            texts_by_run[str(rec_a["run_id"])] = (
                str(rec_a["original_text"]).strip(),
                str(rec_a["final_translation"]).strip(),
            )

    ab2_records = [
        json.loads(line)
        for line in ab2_jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    pairs_by_id: dict[str, dict[str, Any]] = {}
    for rec in ab2_records:
        if rec.get("status") != "completed" or not rec.get("pair_id"):
            continue
        pid = str(rec["pair_id"])
        rid = str(rec["run_id"])
        expected_tag = f"{pid}|{rid}"
        expected_raw = str(rec.get("judge_raw_response") or "").strip()
        orig_text, final_text = texts_by_run.get(rid, ("", ""))

        candidates: list[tuple[str | None, dict[str, Any]]] = []
        for plog in parsed_logs:
            for ent in plog["agent_entries"]:
                if ent["run_id_tag"] == expected_tag and ent["stage"] == "judge":
                    candidates.append((plog["workflow_task_id"], ent))

        verified_entry: dict[str, Any] | None = None
        last_reason = f"No workflow log entry found for {expected_tag}"
        for task_id, ent in candidates:
            cid = ent["conversation_id"]
            tx_path = brain_dir / cid / ".system_generated" / "logs" / "transcript.jsonl"
            if not tx_path.is_file():
                last_reason = f"Transcript file missing for {pid} ({cid})"
                continue
            tx = parse_transcript_jsonl(tx_path)
            step0 = tx["step0_content"]
            fin = tx["finish_result"]
            if ent["agent_type"] != expected_agent_type:
                last_reason = f"Agent mismatch: {ent['agent_type']} != {expected_agent_type}"
                continue
            if not orig_text or orig_text not in step0 or final_text not in step0:
                last_reason = "Judge transcript input missing original or final text"
                continue
            if fin is None or fin.strip() != expected_raw:
                last_reason = "Judge transcript finish output does not match logged judge_raw_response"
                continue
            if "human_rater" in step0.lower():
                last_reason = "Blinding violation: human_rater string found in judge input"
                continue

            verified_entry = {
                "pair_id": pid,
                "run_id": rid,
                "workflow_task_id": task_id,
                "agent": ent["agent_type"],
                "conversation_id": cid,
                "telemetry_status": "VERIFIED",
                "isolation_audit_status": tx["isolation_status"],
                "blinding_audit_status": "BLINDED_VERIFIED",
                "judge_model": tx["exact_model_id"],
                "input_tokens": tx["input_tokens"],
                "cache_read_tokens": tx["cache_read_tokens"],
                "output_tokens": tx["output_tokens"],
                "started_at_utc": tx["started_at_utc"],
                "completed_at_utc": tx["completed_at_utc"],
                "transcript_duration_seconds": tx["transcript_duration_seconds"],
                "tool_calls": tx["tool_calls"],
                "workspace_file_or_shell_tools": tx["workspace_file_or_shell_tools"],
            }
            break

        if verified_entry is None:
            pairs_by_id[pid] = {
                "pair_id": pid,
                "run_id": rid,
                "workflow_task_id": None,
                "agent": expected_agent_type,
                "conversation_id": None,
                "telemetry_status": "UNVERIFIED",
                "isolation_audit_status": "UNVERIFIED",
                "blinding_audit_status": "UNVERIFIED",
                "judge_model": None,
                "input_tokens": None,
                "cache_read_tokens": None,
                "output_tokens": None,
                "reason": last_reason,
            }
        else:
            pairs_by_id[pid] = verified_entry

    return sanitize_no_personal_paths({
        "audited_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_jsonl": str(ab2_jsonl_path).replace("\\", "/"),
        "total_pairs_audited": len(pairs_by_id),
        "verified_pairs": sum(1 for r in pairs_by_id.values() if r["telemetry_status"] == "VERIFIED"),
        "unverified_pairs": sum(1 for r in pairs_by_id.values() if r["telemetry_status"] != "VERIFIED"),
        "pairs_by_id": dict(sorted(pairs_by_id.items())),
    })


def save_ab2_audit_and_regenerate_csv(
    ab2_jsonl_path: pathlib.Path,
    log_a_jsonl_path: pathlib.Path,
    csv_path: pathlib.Path,
    audit_path: pathlib.Path,
    workflow_logs: list[tuple[str, pathlib.Path]],
    brain_dir: pathlib.Path,
) -> dict[str, Any]:
    """Write sanitized A/B Test 2 judge audit JSON and backfill ab2_judge_flash.csv."""
    from orchestrator.ab2_cli import _regenerate_ab2_csv

    audit = audit_ab2_judge_records(ab2_jsonl_path, log_a_jsonl_path, workflow_logs, brain_dir)
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    csv_rows = _regenerate_ab2_csv(ab2_jsonl_path, csv_path, audit_by_pair_id=audit["pairs_by_id"])
    audit["csv_rows_regenerated"] = csv_rows
    return audit
