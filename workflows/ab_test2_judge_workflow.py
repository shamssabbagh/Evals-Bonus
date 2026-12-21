"""Antigravity Dynamic Workflow for A/B Test 2 (Independent Flash Judge on 48 Version A pairs).

Changes ONLY the judge model tier (pro -> flash) while keeping ORIGINAL, FINAL,
precomputed judge_tools.py metrics, and the versions/judge.md rubric byte-identical.
Never exposes human labels to the judge.
"""

import asyncio
import datetime
import json
import pathlib
import subprocess
import time

VENV_PY = str(pathlib.Path(".venv/Scripts/python.exe").resolve())
WRITE_LOCK = asyncio.Lock()


def _call_venv(action, payload):
    proc = subprocess.run(
        [VENV_PY, "-m", "orchestrator.ab2_cli", action],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(proc.stdout)


async def _call_venv_async(action, payload):
    return await asyncio.to_thread(_call_venv, action, payload)


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


async def _judge_one_pair(job, judge_prompt_hash, log_file, csv_file, max_retries):
    started_utc = _utc_now()
    metrics = job["metrics"]
    judge_prompt = (
        "Evaluate the following ORIGINAL and FINAL texts using the precomputed "
        "judge_tools.py metrics below. Reply ONLY with the raw valid JSON object.\n\n"
        f"ORIGINAL:\n{job['original_text']}\n\n"
        f"FINAL:\n{job['final_translation']}\n\n"
        "Precomputed judge_tools.py metrics:\n"
        f"cosine_sim: {metrics['cosine_similarity']:.6f}\n"
        f"levenshtein_sim: {metrics['levenshtein_similarity']:.6f}\n"
        f"cosine_dist: {metrics['cosine_distance']:.6f}"
    )

    retries = []
    last_res = None
    try:
        for attempt in range(max_retries + 1):
            t0 = time.perf_counter()
            raw_judge = await agent(
                prompt=judge_prompt,
                schema={"type": "string"},
                role=f"[{job['pair_id']}|{job['run_id']}] Judge (flash)",
                type_name="judge-flash",
                model="flash",
            )
            jdur = round(time.perf_counter() - t0, 4)
            async with WRITE_LOCK:
                fin = await _call_venv_async(
                    "finalize",
                    {
                        "job": job,
                        "judge_prompt_hash": judge_prompt_hash,
                        "log_file": log_file,
                        "csv_file": csv_file,
                        "judge_raw_response": raw_judge.strip(),
                        "judge_duration_seconds": jdur,
                        "started_at_utc": started_utc,
                        "completed_at_utc": _utc_now(),
                        "errors_and_retries": retries,
                    },
                )
            last_res = fin
            if fin.get("ok"):
                break
            retries.append({"attempt": attempt + 1, "error": fin.get("error", "validation failed")})

        log(f"[{job['pair_id']}] run_id={job['run_id']} status={last_res['status']}")
        return {"pair_id": job["pair_id"], "run_id": job["run_id"], "result": last_res}
    except Exception as exc:
        err_str = f"{type(exc).__name__}: {exc}"
        log(f"[{job['pair_id']}] ERROR: {err_str}")
        return {"pair_id": job["pair_id"], "run_id": job["run_id"], "result": {"ok": False, "status": "failed"}, "abort_error": err_str}


phase("Prepare")
plan = _call_venv("prepare", args)
workers = max(1, min(4, int(args.get("workers", 4))))
max_retries = max(0, min(3, int(args.get("max_retries", 1))))
jobs = plan["jobs"]
log(
    f"Prepared A/B Test 2 (Judge Flash): scheduled={len(jobs)} "
    f"already_completed={plan['already_completed']}/{plan['total_pairs']} workers={workers}"
)

phase("Execute")
exp_t0 = time.perf_counter()
outcomes = []
aborted_reason = None
for start in range(0, len(jobs), workers):
    batch = jobs[start : start + workers]
    batch_out = await parallel(
        batch,
        lambda j: _judge_one_pair(
            j,
            plan["judge_prompt_hash"],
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
