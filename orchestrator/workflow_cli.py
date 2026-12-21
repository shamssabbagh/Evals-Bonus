"""Python 3.12 (.venv) helper CLI invoked by workflows/antigravity_workflow.py."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import judge_tools
import noise
from judge_validation import JudgeValidationError, parse_and_validate
from orchestrator.grid import LoopSpec, build_grid, filter_specs, load_prompts
from orchestrator.runner import AgentCallResult, _failed_record, build_completed_record
from orchestrator.storage import ExperimentStore


def cmd_prepare(payload: dict) -> dict:
    version = payload["version"]
    grid = payload["grid"]
    texts_dir = pathlib.Path(payload.get("texts_dir", "texts"))
    versions_dir = pathlib.Path(payload.get("versions_dir", "versions"))
    log_file = pathlib.Path(payload.get("log_file") or f"runs/log-{version}.jsonl")
    csv_file = pathlib.Path(payload.get("csv_file") or f"results/{version}.csv")
    resume = bool(payload.get("resume", True))
    max_loops = payload.get("max_loops")

    prompts, prompt_hashes = load_prompts(version, versions_dir)
    specs = build_grid(grid, version, texts_dir)
    selected = filter_specs(
        specs,
        text=payload.get("text"),
        noise_type=payload.get("noise"),
        level=payload.get("level"),
        seed=payload.get("seed"),
    )
    store = ExperimentStore(log_file, csv_file)
    ckpt = store.load_checkpoint(expected_prompt_hashes=prompt_hashes, strict_conflict_check=True)
    completed = set(ckpt.completed_by_key.keys())
    if resume:
        pending = [s for s in selected if s.key not in completed]
    else:
        overlap = completed.intersection({s.key for s in selected})
        if overlap:
            raise RuntimeError(f"{len(overlap)} completed run(s) exist in {log_file}; pass resume=True.")
        pending = list(selected)
    if max_loops is not None:
        pending = pending[: int(max_loops)]

    jobs = []
    for s in pending:
        orig = (texts_dir / f"{s.text}.txt").read_text(encoding="utf-8").strip()
        noisy = noise.apply_noise(orig, s.noise, s.level, s.seed)
        jobs.append({
            "key": s.key,
            "grid": s.grid,
            "version": s.version,
            "text": s.text,
            "language": s.language,
            "route": [list(pair) for pair in s.route],
            "route_label": s.route_label,
            "noise": s.noise,
            "level": s.level,
            "seed": s.seed,
            "original_text": orig,
            "noisy_input": noisy,
        })
    return {
        "prompt_hashes": prompt_hashes,
        "prompts": prompts,
        "log_file": str(log_file),
        "csv_file": str(csv_file),
        "already_completed": len(completed.intersection({s.key for s in selected})),
        "scheduled_count": len(jobs),
        "jobs": jobs,
    }


def cmd_metrics(payload: dict) -> dict:
    return judge_tools.evaluate(payload["original_text"], payload["final_translation"])


def cmd_finalize(payload: dict) -> dict:
    job = payload["job"]
    spec = LoopSpec(
        grid=job["grid"],
        version=job["version"],
        text=job["text"],
        language=job["language"],
        route=tuple((a, d) for a, d in job["route"]),
        noise=job["noise"],
        level=float(job["level"]),
        seed=int(job["seed"]),
    )
    store = ExperimentStore(pathlib.Path(payload["log_file"]), pathlib.Path(payload["csv_file"]))
    metrics = payload["metrics"]
    raw_judge = payload["judge_raw_response"]
    try:
        validated = parse_and_validate(raw_judge, expected_metrics=metrics)
        jres = AgentCallResult(
            output=raw_judge,
            conversation_id=payload.get("judge_conversation_id"),
            model_id=payload.get("judge_model"),
            duration_seconds=payload.get("judge_duration_seconds"),
            input_tokens=payload.get("judge_input_tokens"),
            cache_read_tokens=payload.get("judge_cache_read_tokens"),
            output_tokens=payload.get("judge_output_tokens"),
            tool_calls=payload.get("judge_tool_calls", []),
            workspace_file_tools=payload.get("judge_workspace_file_tools", []),
            cost_usd=None,
        )
        rec = build_completed_record(
            spec=spec,
            run_id=payload["run_id"],
            original_text=job["original_text"],
            noisy_input=job["noisy_input"],
            steps=payload["steps"],
            final_translation=payload["final_translation"],
            metrics=metrics,
            judge_res=jres,
            validated_judge=validated,
            prompt_hashes=payload["prompt_hashes"],
            started_at_utc=payload["started_at_utc"],
            completed_at_utc=payload["completed_at_utc"],
            loop_wall_seconds=float(payload["loop_wall_seconds"]),
            quota_observation=payload.get("quota_observation"),
            errors_and_retries=payload.get("errors_and_retries", []),
        )
        store.append_record(rec)
        rows = store.regenerate_csv()
        return {"ok": True, "status": rec["status"], "csv_rows": rows, "validated": validated}
    except JudgeValidationError as exc:
        failed = _failed_record(
            spec=spec,
            run_id=payload["run_id"],
            original=job["original_text"],
            noisy=job["noisy_input"],
            steps=payload["steps"],
            prompt_hashes=payload["prompt_hashes"],
            started_utc=payload["started_at_utc"],
            elapsed=float(payload["loop_wall_seconds"]),
            retries=payload.get("errors_and_retries", []) + [{"error": str(exc)}],
            error_msg=str(exc),
            contaminated=False,
        )
        store.append_record(failed)
        rows = store.regenerate_csv()
        return {"ok": False, "status": "failed", "error": str(exc), "csv_rows": rows}


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "metrics", "finalize"))
    args = parser.parse_args()
    payload = json.loads(sys.stdin.read())
    handlers = {"prepare": cmd_prepare, "metrics": cmd_metrics, "finalize": cmd_finalize}
    result = handlers[args.action](payload)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
