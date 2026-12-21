"""Parallel loop runner with sequential per-loop steps, retries, and safety guards."""

from __future__ import annotations

import datetime
import pathlib
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Protocol

import judge_tools
import noise
from judge_validation import JudgeValidationError, parse_and_validate
from orchestrator.grid import LoopSpec
from orchestrator.storage import ExperimentStore


class ExperimentAbortError(RuntimeError):
    """Base error that halts scheduling of any further loops."""


class QuotaExceededError(ExperimentAbortError):
    """Raised when account quota is insufficient to continue."""


class RateLimitError(ExperimentAbortError):
    """Raised on provider rate limiting."""


class ModelDriftError(ExperimentAbortError):
    """Raised if an unexpected model identifier change occurs mid-run."""


class IsolationViolationError(ExperimentAbortError):
    """Raised if a downstream agent accessed workspace files."""


@dataclass
class AgentCallResult:
    output: str
    conversation_id: str | None = None
    model_id: str | None = None
    duration_seconds: float | None = None
    input_tokens: int | None = None
    cache_read_tokens: int | None = None
    output_tokens: int | None = None
    tool_calls: list[str] = field(default_factory=list)
    workspace_file_tools: list[str] = field(default_factory=list)
    cost_usd: float | None = None
    quota_remaining: str | None = None


class AgentBackend(Protocol):
    def translate(
        self,
        agent_name: str,
        direction: str,
        system_prompt: str,
        input_text: str,
        model_tier: str,
    ) -> AgentCallResult: ...

    def judge(
        self,
        system_prompt: str,
        original_text: str,
        final_text: str,
        metrics: dict[str, float],
        model_tier: str,
    ) -> AgentCallResult: ...


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _sum_optional(values: list[int | None]) -> int | None:
    if any(v is None for v in values):
        return None
    return sum(v for v in values if v is not None)


def _sum_optional_float(values: list[float | None]) -> float | None:
    if any(v is None for v in values):
        return None
    return sum(v for v in values if v is not None)


def build_completed_record(
    spec: LoopSpec,
    run_id: str,
    original_text: str,
    noisy_input: str,
    steps: list[dict[str, Any]],
    final_translation: str,
    metrics: dict[str, float],
    judge_res: AgentCallResult,
    validated_judge: dict[str, Any],
    prompt_hashes: dict[str, str],
    started_at_utc: str,
    completed_at_utc: str,
    loop_wall_seconds: float,
    quota_observation: dict[str, Any] | None = None,
    errors_and_retries: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Assemble the complete JSONL record schema for a validated completed loop."""
    all_file_tools = [t for s in steps for t in s.get("workspace_file_tools", [])]
    all_file_tools.extend(judge_res.workspace_file_tools)
    isolation_status = "CONTAMINATED" if all_file_tools else (
        "CLEAN_VERIFIED" if all(s.get("conversation_id") for s in steps) and judge_res.conversation_id
        else "UNVERIFIED_NO_TRANSCRIPT_ID"
    )
    in_tok = _sum_optional([s.get("input_tokens") for s in steps] + [judge_res.input_tokens])
    cache_tok = _sum_optional([s.get("cache_read_tokens") for s in steps] + [judge_res.cache_read_tokens])
    out_tok = _sum_optional([s.get("output_tokens") for s in steps] + [judge_res.output_tokens])
    cum_sec = _sum_optional_float([s.get("duration_seconds") for s in steps] + [judge_res.duration_seconds])
    cost_usd = _sum_optional_float([s.get("cost_usd") for s in steps] + [judge_res.cost_usd])
    t_models = sorted({s["model_id"] for s in steps if s.get("model_id")})
    return {
        "run_id": run_id,
        "experiment_key": spec.key,
        "grid": spec.grid,
        "version": spec.version,
        "text": spec.text,
        "language": spec.language,
        "route": spec.route_label,
        "noise": spec.noise,
        "level": spec.level,
        "seed": spec.seed,
        "original_text": original_text,
        "noisy_input": noisy_input,
        "intermediate_translations": steps,
        "final_translation": final_translation,
        "prompt_hashes": prompt_hashes,
        "translator_model": t_models[0] if len(t_models) == 1 else (",".join(t_models) if t_models else None),
        "judge_model": judge_res.model_id,
        "conversation_ids": {
            "step1": steps[0].get("conversation_id"),
            "step2": steps[1].get("conversation_id"),
            "step3": steps[2].get("conversation_id"),
            "judge": judge_res.conversation_id,
        },
        "judge_raw_response": judge_res.output,
        "judge_validated": validated_judge,
        "cosine_sim": metrics["cosine_similarity"],
        "cosine_dist": metrics["cosine_distance"],
        "levenshtein_sim": metrics["levenshtein_similarity"],
        "tokens": {
            "input_tokens": in_tok,
            "cache_read_tokens": cache_tok,
            "output_tokens": out_tok,
        },
        "timestamps": {
            "started_at_utc": started_at_utc,
            "completed_at_utc": completed_at_utc,
        },
        "duration_seconds": {
            "loop_wall_seconds": round(loop_wall_seconds, 4),
            "cumulative_agent_seconds": round(cum_sec, 4) if cum_sec is not None else None,
        },
        "quota_observation": quota_observation,
        "cost_usd": cost_usd,
        "isolation_audit_status": isolation_status,
        "status": "contaminated" if all_file_tools else "completed",
        "errors_and_retries": errors_and_retries or [],
    }


def _execute_single_loop(
    spec: LoopSpec,
    prompts: dict[str, str],
    prompt_hashes: dict[str, str],
    backend: AgentBackend,
    texts_dir: pathlib.Path,
    max_retries: int,
    model_guard: dict[str, str | None],
    model_lock: threading.Lock,
) -> dict[str, Any]:
    original = (texts_dir / f"{spec.text}.txt").read_text(encoding="utf-8").strip()
    noisy = noise.apply_noise(original, spec.noise, spec.level, spec.seed)
    retries: list[dict[str, Any]] = []

    for attempt in range(max_retries + 1):
        run_id = f"{spec.version}-{spec.text}-{spec.noise}-{int(spec.level*100)}-s{spec.seed}-{uuid.uuid4().hex[:8]}"
        started_utc = _utc_now()
        t0 = time.perf_counter()
        steps: list[dict[str, Any]] = []
        try:
            current_input = noisy
            for idx, (agent_name, direction) in enumerate(spec.route, start=1):
                st0 = time.perf_counter()
                res = backend.translate(agent_name, direction, prompts[agent_name], current_input, "flash")
                dur = res.duration_seconds if res.duration_seconds is not None else (time.perf_counter() - st0)
                if res.workspace_file_tools:
                    raise IsolationViolationError(f"{agent_name} invoked workspace tools: {res.workspace_file_tools}")
                if res.model_id:
                    with model_lock:
                        if model_guard["translator"] is None:
                            model_guard["translator"] = res.model_id
                        elif model_guard["translator"] != res.model_id:
                            raise ModelDriftError(
                                f"Translator model drifted: {model_guard['translator']} -> {res.model_id}"
                            )
                steps.append({
                    "step": idx,
                    "agent": agent_name,
                    "direction": direction,
                    "output": res.output,
                    "conversation_id": res.conversation_id,
                    "model_id": res.model_id,
                    "duration_seconds": round(dur, 4),
                    "input_tokens": res.input_tokens,
                    "cache_read_tokens": res.cache_read_tokens,
                    "output_tokens": res.output_tokens,
                    "tool_calls": res.tool_calls,
                    "workspace_file_tools": res.workspace_file_tools,
                    "cost_usd": res.cost_usd,
                })
                current_input = res.output

            final_text = current_input
            metrics = judge_tools.evaluate(original, final_text)
            jt0 = time.perf_counter()
            jres = backend.judge(prompts["judge"], original, final_text, metrics, "pro")
            jdur = jres.duration_seconds if jres.duration_seconds is not None else (time.perf_counter() - jt0)
            jres.duration_seconds = round(jdur, 4)
            if jres.workspace_file_tools:
                raise IsolationViolationError(f"judge invoked workspace tools: {jres.workspace_file_tools}")
            if jres.model_id:
                with model_lock:
                    if model_guard["judge"] is None:
                        model_guard["judge"] = jres.model_id
                    elif model_guard["judge"] != jres.model_id:
                        raise ModelDriftError(f"Judge model drifted: {model_guard['judge']} -> {jres.model_id}")

            validated = parse_and_validate(jres.output, expected_metrics=metrics)
            return build_completed_record(
                spec=spec,
                run_id=run_id,
                original_text=original,
                noisy_input=noisy,
                steps=steps,
                final_translation=final_text,
                metrics=metrics,
                judge_res=jres,
                validated_judge=validated,
                prompt_hashes=prompt_hashes,
                started_at_utc=started_utc,
                completed_at_utc=_utc_now(),
                loop_wall_seconds=time.perf_counter() - t0,
                errors_and_retries=retries,
            )
        except ExperimentAbortError as exc:
            retries.append({"attempt": attempt + 1, "error": f"{type(exc).__name__}: {exc}"})
            failed_rec = _failed_record(spec, run_id, original, noisy, steps, prompt_hashes, started_utc, time.perf_counter() - t0, retries, str(exc), isinstance(exc, IsolationViolationError))
            return {"_abort": exc, "_record": failed_rec}
        except (JudgeValidationError, Exception) as exc:
            retries.append({"attempt": attempt + 1, "error": f"{type(exc).__name__}: {exc}"})
            if attempt >= max_retries:
                return _failed_record(spec, run_id, original, noisy, steps, prompt_hashes, started_utc, time.perf_counter() - t0, retries, str(exc), False)

    raise RuntimeError("Unreachable retry loop exit")


def _failed_record(
    spec: LoopSpec,
    run_id: str,
    original: str,
    noisy: str,
    steps: list[dict[str, Any]],
    prompt_hashes: dict[str, str],
    started_utc: str,
    elapsed: float,
    retries: list[dict[str, Any]],
    error_msg: str,
    contaminated: bool,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "experiment_key": spec.key,
        "grid": spec.grid,
        "version": spec.version,
        "text": spec.text,
        "language": spec.language,
        "route": spec.route_label,
        "noise": spec.noise,
        "level": spec.level,
        "seed": spec.seed,
        "original_text": original,
        "noisy_input": noisy,
        "intermediate_translations": steps,
        "final_translation": steps[-1]["output"] if len(steps) == 3 else None,
        "prompt_hashes": prompt_hashes,
        "translator_model": None,
        "judge_model": None,
        "conversation_ids": {},
        "judge_raw_response": None,
        "judge_validated": None,
        "cosine_sim": None,
        "cosine_dist": None,
        "levenshtein_sim": None,
        "tokens": {"input_tokens": None, "cache_read_tokens": None, "output_tokens": None},
        "timestamps": {"started_at_utc": started_utc, "completed_at_utc": _utc_now()},
        "duration_seconds": {"loop_wall_seconds": round(elapsed, 4), "cumulative_agent_seconds": None},
        "quota_observation": None,
        "cost_usd": None,
        "isolation_audit_status": "CONTAMINATED" if contaminated else "FAILED",
        "status": "contaminated" if contaminated else "failed",
        "errors_and_retries": retries,
        "error": error_msg,
    }


def run_experiment(
    specs: list[LoopSpec],
    prompts: dict[str, str],
    prompt_hashes: dict[str, str],
    store: ExperimentStore,
    backend: AgentBackend,
    texts_dir: pathlib.Path = pathlib.Path("texts"),
    workers: int = 4,
    resume: bool = True,
    max_loops: int | None = None,
    max_retries: int = 1,
) -> dict[str, Any]:
    """Run scheduled loops with bounded concurrency, checkpointing, and abort guards."""
    if not 1 <= workers <= 4:
        raise ValueError(f"workers must be between 1 and 4, got {workers}")
    ckpt = store.load_checkpoint(expected_prompt_hashes=prompt_hashes, strict_conflict_check=True)
    completed_keys = set(ckpt.completed_by_key.keys())
    pending = [s for s in specs if s.key not in completed_keys] if resume else list(specs)
    if not resume and completed_keys.intersection({s.key for s in specs}):
        raise RuntimeError(
            "Existing completed runs detected in log; pass --resume to continue without duplicating completed runs."
        )
    if max_loops is not None:
        pending = pending[:max_loops]

    exp_t0 = time.perf_counter()
    model_guard = {"translator": ckpt.observed_translator_model, "judge": ckpt.observed_judge_model}
    model_lock = threading.Lock()
    stop_event = threading.Event()
    completed_now = 0
    failed_now = 0
    aborted_reason: str | None = None

    with ThreadPoolExecutor(max_workers=workers) as pool:
        idx = 0
        in_flight: dict[Any, LoopSpec] = {}
        while (idx < len(pending) and not stop_event.is_set()) or in_flight:
            while idx < len(pending) and len(in_flight) < workers and not stop_event.is_set():
                spec = pending[idx]
                idx += 1
                fut = pool.submit(
                    _execute_single_loop,
                    spec, prompts, prompt_hashes, backend, texts_dir, max_retries, model_guard, model_lock,
                )
                in_flight[fut] = spec
            if not in_flight:
                break
            done_fut = next(as_completed(list(in_flight.keys())))
            in_flight.pop(done_fut)
            result = done_fut.result()
            if "_abort" in result:
                stop_event.set()
                aborted_reason = f"{type(result['_abort']).__name__}: {result['_abort']}"
                store.append_record(result["_record"])
                failed_now += 1
            else:
                store.append_record(result)
                if result.get("status") == "completed":
                    completed_now += 1
                else:
                    failed_now += 1

    csv_rows = store.regenerate_csv()
    return {
        "total_grid": len(specs),
        "previously_completed": len(completed_keys),
        "scheduled": len(pending),
        "completed_this_run": completed_now,
        "failed_this_run": failed_now,
        "csv_total_completed_rows": csv_rows,
        "experiment_wall_seconds": round(time.perf_counter() - exp_t0, 4),
        "aborted_reason": aborted_reason,
        "corrupted_jsonl_lines": ckpt.corrupted_lines,
    }
