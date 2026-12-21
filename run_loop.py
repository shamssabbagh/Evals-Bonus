"""Experiment manager CLI for Evals-Bonus (<=150 lines; Antigravity-native)."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from orchestrator.grid import build_grid, filter_specs, load_prompts
from orchestrator.storage import CheckpointConflictError, ExperimentStore


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Manage classroom (20) and bonus (198) translation loop experiments."
    )
    parser.add_argument("--version", choices=("A", "B"), required=True)
    parser.add_argument("--grid", choices=("classroom", "bonus"), default="classroom")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent loops (1..4).")
    parser.add_argument("--resume", action="store_true", help="Skip completed validated runs.")
    parser.add_argument("--dry-run", action="store_true", help="Plan only; zero LLM calls.")
    parser.add_argument("--max-loops", type=int, default=None, help="Cap scheduled loops.")
    parser.add_argument("--max-retries", type=int, default=1, help="Retries per loop (0..3).")
    parser.add_argument("--text", default=None, help="Optional text filter (e.g., t4).")
    parser.add_argument("--noise", choices=("none", "char", "word"), default=None)
    parser.add_argument("--level", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--texts-dir", type=pathlib.Path, default=pathlib.Path("texts"))
    parser.add_argument("--versions-dir", type=pathlib.Path, default=pathlib.Path("versions"))
    parser.add_argument("--log-file", type=pathlib.Path, default=None)
    parser.add_argument("--csv-file", type=pathlib.Path, default=None)
    return parser.parse_args(argv)


def validate_args(args: argparse.Namespace) -> None:
    if not 1 <= args.workers <= 4:
        raise ValueError(f"--workers must be between 1 and 4, got {args.workers}")
    if args.max_loops is not None and args.max_loops < 1:
        raise ValueError(f"--max-loops must be >= 1, got {args.max_loops}")
    if not 0 <= args.max_retries <= 3:
        raise ValueError(f"--max-retries must be between 0 and 3, got {args.max_retries}")


def resolve_paths(args: argparse.Namespace) -> tuple[pathlib.Path, pathlib.Path]:
    log_path = args.log_file or pathlib.Path("runs") / f"log-{args.version}.jsonl"
    csv_path = args.csv_file or pathlib.Path("results") / f"{args.version}.csv"
    return log_path, csv_path


def build_plan(args: argparse.Namespace) -> dict:
    """Validate prompts, construct grid, check resume state, and compute schedule."""
    validate_args(args)
    _, prompt_hashes = load_prompts(args.version, args.versions_dir)
    full_grid = build_grid(args.grid, args.version, args.texts_dir)
    selected = filter_specs(full_grid, args.text, args.noise, args.level, args.seed)
    log_path, csv_path = resolve_paths(args)
    store = ExperimentStore(log_path, csv_path)
    ckpt = store.load_checkpoint(expected_prompt_hashes=prompt_hashes, strict_conflict_check=True)
    completed_keys = set(ckpt.completed_by_key.keys())

    if args.resume:
        pending = [s for s in selected if s.key not in completed_keys]
    else:
        overlap = completed_keys.intersection({s.key for s in selected})
        if overlap and not args.dry_run:
            raise CheckpointConflictError(
                f"{len(overlap)} completed run(s) already exist in {log_path}; pass --resume."
            )
        pending = list(selected)

    scheduled = pending[: args.max_loops] if args.max_loops is not None else pending
    return {
        "version": args.version,
        "grid": args.grid,
        "workers": args.workers,
        "resume": args.resume,
        "dry_run": args.dry_run,
        "max_loops": args.max_loops,
        "max_retries": args.max_retries,
        "log_file": str(log_path),
        "csv_file": str(csv_path),
        "prompt_hashes": prompt_hashes,
        "full_grid_loops": len(full_grid),
        "selected_loops": len(selected),
        "already_completed": len(completed_keys.intersection({s.key for s in selected})),
        "pending_loops": len(pending),
        "scheduled_loops": len(scheduled),
        "corrupted_jsonl_lines": ckpt.corrupted_lines,
        "failed_attempts_logged": ckpt.failed_count,
        "workflow_script": "workflows/antigravity_workflow.py",
        "workflow_args": {
            "version": args.version,
            "grid": args.grid,
            "workers": args.workers,
            "resume": args.resume,
            "max_loops": args.max_loops,
            "max_retries": args.max_retries,
            "text": args.text,
            "noise": args.noise,
            "level": args.level,
            "seed": args.seed,
            "log_file": str(log_path),
            "csv_file": str(csv_path),
        },
        "preview": [
            {"key": s.key, "language": s.language, "route": s.route_label}
            for s in scheduled[:5]
        ],
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    try:
        plan = build_plan(args)
    except (FileNotFoundError, ValueError, CheckpointConflictError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return 0

    print(
        "Antigravity Dynamic Workflows (run_workflow) is the supported native execution "
        "mechanism for live Gemini agent loops. Standalone Python cannot invoke Antigravity "
        "agents directly without an unsupported bridge or external paid API.\n"
        f"Invoke run_workflow with ScriptPath={plan['workflow_script']} and Args:",
        file=sys.stderr,
    )
    print(json.dumps(plan["workflow_args"], indent=2, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
