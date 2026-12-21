"""Antigravity Dynamic Workflow script for automated isolated Translation Loops.

Invoked natively via Antigravity's `run_workflow(ScriptPath=..., Args=...)`.
Uses `.venv/Scripts/python.exe` (CPython 3.12) for deterministic noise, metrics,
validation, and cross-process-locked checkpointing, and native `agent()` / `parallel()`
for isolated Gemini flash (translators) and Gemini pro (judge) execution.
"""

import asyncio
import datetime
import json
import pathlib
import subprocess
import time
import uuid

VENV_PY = str(pathlib.Path(".venv/Scripts/python.exe").resolve())
WRITE_LOCK = asyncio.Lock()


def _call_venv(action, payload):
    proc = subprocess.run(
        [VENV_PY, "-m", "orchestrator.workflow_cli", action],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(proc.stdout)


async def _call_venv_async(action, payload):
    """Run blocking .venv subprocess calls in a worker thread so asyncio stays non-blocking."""
    return await asyncio.to_thread(_call_venv, action, payload)


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _translator_type_name(version, agent_name):
    return agent_name if version == "A" else f"{agent_name}-{version.lower()}"


async def _run_one_job(job, prompts, prompt_hashes, log_file, csv_file, max_retries):
    run_id = (
        f"{job['version']}-{job['text']}-{job['noise']}-"
        f"{int(round(job['level'] * 100))}-s{job['seed']}-{uuid.uuid4().hex[:8]}"
    )
    started_utc = _utc_now()
    loop_t0 = time.perf_counter()
    current_text = job["noisy_input"]
    steps = []

    try:
        for idx, (agent_name, direction) in enumerate(job["route"], start=1):
            st0 = time.perf_counter()
            out = await agent(
                prompt=current_text,
                schema={"type": "string"},
                role=f"[{run_id}] Step {idx} ({agent_name})",
                type_name=_translator_type_name(job["version"], agent_name),
                model="flash",
            )
            sdur = round(time.perf_counter() - st0, 4)
            out_str = out.strip()
            steps.append({
                "step": idx,
                "agent": agent_name,
                "direction": direction,
                "output": out_str,
                "conversation_id": None,
                "model_id": None,
                "duration_seconds": sdur,
                "input_tokens": None,
                "cache_read_tokens": None,
                "output_tokens": None,
                "tool_calls": [],
                "workspace_file_tools": [],
                "cost_usd": None,
            })
            current_text = out_str

        final_translation = current_text
        metrics = await _call_venv_async(
            "metrics",
            {"original_text": job["original_text"], "final_translation": final_translation},
        )

        judge_prompt = (
            "Evaluate the following ORIGINAL and FINAL texts using the precomputed "
            "judge_tools.py metrics below. Reply ONLY with the raw valid JSON object.\n\n"
            f"ORIGINAL:\n{job['original_text']}\n\n"
            f"FINAL:\n{final_translation}\n\n"
            "Precomputed judge_tools.py metrics:\n"
            f"cosine_sim: {metrics['cosine_similarity']:.6f}\n"
            f"levenshtein_sim: {metrics['levenshtein_similarity']:.6f}\n"
            f"cosine_dist: {metrics['cosine_distance']:.6f}"
        )

        retries = []
        last_res = None
        for attempt in range(max_retries + 1):
            jt0 = time.perf_counter()
            raw_judge = await agent(
                prompt=judge_prompt,
                schema={"type": "string"},
                role=f"[{run_id}] Judge (pro)",
                type_name="judge",
                model="pro",
            )
            jdur = round(time.perf_counter() - jt0, 4)
            async with WRITE_LOCK:
                fin = await _call_venv_async(
                    "finalize",
                    {
                        "job": job,
                        "run_id": run_id,
                        "log_file": log_file,
                        "csv_file": csv_file,
                        "prompt_hashes": prompt_hashes,
                        "steps": steps,
                        "final_translation": final_translation,
                        "metrics": metrics,
                        "judge_raw_response": raw_judge.strip(),
                        "judge_duration_seconds": jdur,
                        "started_at_utc": started_utc,
                        "completed_at_utc": _utc_now(),
                        "loop_wall_seconds": round(time.perf_counter() - loop_t0, 4),
                        "errors_and_retries": retries,
                    },
                )
            last_res = fin
            if fin.get("ok"):
                break
            retries.append({"attempt": attempt + 1, "error": fin.get("error", "validation failed")})

        log(
            f"[{job['key']}] run_id={run_id} status={last_res['status']} "
            f"cos={metrics['cosine_similarity']:.4f} lev={metrics['levenshtein_similarity']:.4f}"
        )
        return {"key": job["key"], "run_id": run_id, "result": last_res, "metrics": metrics}
    except Exception as exc:
        err_str = f"{type(exc).__name__}: {exc}"
        async with WRITE_LOCK:
            fin = await _call_venv_async(
                "finalize",
                {
                    "job": job,
                    "run_id": run_id,
                    "log_file": log_file,
                    "csv_file": csv_file,
                    "prompt_hashes": prompt_hashes,
                    "steps": steps,
                    "final_translation": None,
                    "metrics": {"cosine_similarity": 0.0, "levenshtein_similarity": 0.0, "cosine_distance": 1.0},
                    "judge_raw_response": f"WORKFLOW_ERROR: {err_str}",
                    "judge_duration_seconds": None,
                    "started_at_utc": started_utc,
                    "completed_at_utc": _utc_now(),
                    "loop_wall_seconds": round(time.perf_counter() - loop_t0, 4),
                    "errors_and_retries": [{"error": err_str}],
                },
            )
        log(f"[{job['key']}] run_id={run_id} ERROR: {err_str}")
        return {"key": job["key"], "run_id": run_id, "result": fin, "abort_error": err_str}


phase("Prepare")
plan = _call_venv("prepare", args)
workers = max(1, min(4, int(args.get("workers", 4))))
max_retries = max(0, min(3, int(args.get("max_retries", 1))))
jobs = plan["jobs"]
log(
    f"Prepared version={args['version']} grid={args['grid']} "
    f"scheduled={len(jobs)} already_completed={plan['already_completed']} workers={workers}"
)

phase("Execute")
exp_t0 = time.perf_counter()
outcomes = []
aborted_reason = None
for start in range(0, len(jobs), workers):
    batch = jobs[start : start + workers]
    batch_out = await parallel(
        batch,
        lambda j: _run_one_job(
            j,
            plan["prompts"],
            plan["prompt_hashes"],
            plan["log_file"],
            plan["csv_file"],
            max_retries,
        ),
    )
    outcomes.extend(batch_out)
    abort_hits = [o.get("abort_error") for o in batch_out if o.get("abort_error")]
    if abort_hits:
        aborted_reason = abort_hits[0]
        log(f"Halting further batches due to workflow error: {aborted_reason}")
        break

summary = {
    "scheduled": len(jobs),
    "completed": sum(1 for o in outcomes if o["result"].get("ok")),
    "failed": sum(1 for o in outcomes if not o["result"].get("ok")),
    "aborted_reason": aborted_reason,
    "experiment_wall_seconds": round(time.perf_counter() - exp_t0, 4),
    "log_file": plan["log_file"],
    "csv_file": plan["csv_file"],
    "outcomes": outcomes,
}
print(json.dumps(summary, indent=2, ensure_ascii=False))
