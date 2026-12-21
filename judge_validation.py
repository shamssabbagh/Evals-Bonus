"""Strict schema and metric validator for LLM-as-a-Judge JSON outputs."""

from __future__ import annotations

import json
import math
from typing import Any

REQUIRED_FIELDS = frozenset({
    "score",
    "meaning_preserved",
    "names_ok",
    "numbers_ok",
    "negation_ok",
    "invented",
    "cosine_sim",
    "levenshtein_sim",
    "reason",
})
BOOL_FIELDS = (
    "meaning_preserved",
    "names_ok",
    "numbers_ok",
    "negation_ok",
    "invented",
)
METRIC_TOLERANCE = 1e-4
MAX_REASON_LENGTH = 400


class JudgeValidationError(ValueError):
    """Raised when a judge response fails JSON, schema, type, or metric validation."""


def _validate_number(value: Any, field: str, lo: float, hi: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise JudgeValidationError(f"Field '{field}' must be a number, got {type(value).__name__}")
    fval = float(value)
    if not math.isfinite(fval) or fval < lo or fval > hi:
        raise JudgeValidationError(f"Field '{field}' out of range [{lo}, {hi}]: {value}")
    return fval


def parse_and_validate(
    raw_response: str,
    expected_metrics: dict[str, float] | None = None,
    tol: float = METRIC_TOLERANCE,
) -> dict[str, Any]:
    """Strictly parse and validate a raw judge JSON string without repairing judgments."""
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise JudgeValidationError("Judge response must be a non-empty JSON string")
    try:
        data = json.loads(raw_response.strip())
    except json.JSONDecodeError as exc:
        raise JudgeValidationError(f"Malformed JSON in judge response: {exc}") from exc

    if not isinstance(data, dict):
        raise JudgeValidationError(f"Judge response must be a JSON object, got {type(data).__name__}")

    keys = set(data.keys())
    missing = REQUIRED_FIELDS - keys
    extra = keys - REQUIRED_FIELDS
    if missing:
        raise JudgeValidationError(f"Missing required field(s): {sorted(missing)}")
    if extra:
        raise JudgeValidationError(f"Unexpected extra field(s): {sorted(extra)}")

    score = data["score"]
    if type(score) is not int or score < 1 or score > 5:
        raise JudgeValidationError(f"Field 'score' must be an integer in [1, 5], got {score!r}")

    for field in BOOL_FIELDS:
        if type(data[field]) is not bool:
            raise JudgeValidationError(f"Field '{field}' must be a boolean, got {data[field]!r}")

    cos = _validate_number(data["cosine_sim"], "cosine_sim", -1.0, 1.0)
    lev = _validate_number(data["levenshtein_sim"], "levenshtein_sim", 0.0, 1.0)

    reason = data["reason"]
    if not isinstance(reason, str) or not reason.strip():
        raise JudgeValidationError("Field 'reason' must be a non-empty string")
    if "\n" in reason or "\r" in reason:
        raise JudgeValidationError("Field 'reason' must be a concise single-line string")
    if len(reason.strip()) > MAX_REASON_LENGTH:
        raise JudgeValidationError(f"Field 'reason' exceeds {MAX_REASON_LENGTH} characters")

    if expected_metrics is not None:
        exp_cos = expected_metrics.get("cosine_similarity", expected_metrics.get("cosine_sim"))
        exp_lev = expected_metrics.get("levenshtein_similarity", expected_metrics.get("levenshtein_sim"))
        if exp_cos is None or exp_lev is None:
            raise JudgeValidationError("expected_metrics must include cosine and levenshtein values")
        if abs(cos - float(exp_cos)) > tol:
            raise JudgeValidationError(
                f"cosine_sim mismatch: judge={cos}, expected={exp_cos} (tol={tol})"
            )
        if abs(lev - float(exp_lev)) > tol:
            raise JudgeValidationError(
                f"levenshtein_sim mismatch: judge={lev}, expected={exp_lev} (tol={tol})"
            )

    return data
