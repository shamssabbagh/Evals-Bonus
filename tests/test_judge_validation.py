"""Unit tests for judge_validation.py using strictly mocked judge responses."""

from __future__ import annotations

import json
import unittest

from judge_validation import JudgeValidationError, METRIC_TOLERANCE, parse_and_validate

# NOTE: All payloads in this test file are MOCKED fixtures for validator unit testing,
# not real LLM judge outputs.
MOCK_EXPECTED_METRICS = {
    "cosine_similarity": 0.684515,
    "levenshtein_similarity": 0.759494,
}


def _mock_payload(**overrides: object) -> str:
    base: dict[str, object] = {
        "score": 1,
        "meaning_preserved": False,
        "names_ok": False,
        "numbers_ok": True,
        "negation_ok": False,
        "invented": False,
        "cosine_sim": 0.684515,
        "levenshtein_sim": 0.759494,
        "reason": "Mock fixture: approval reversed and researcher surname altered.",
    }
    base.update(overrides)
    return json.dumps(base)


class TestJudgeValidation(unittest.TestCase):
    def test_valid_mock_response_passes(self) -> None:
        parsed = parse_and_validate(_mock_payload(), expected_metrics=MOCK_EXPECTED_METRICS)
        self.assertEqual(parsed["score"], 1)
        self.assertFalse(parsed["meaning_preserved"])
        self.assertAlmostEqual(parsed["cosine_sim"], 0.684515, places=6)

    def test_negative_cosine_valid_within_range(self) -> None:
        raw = _mock_payload(cosine_sim=-0.125, levenshtein_sim=0.25)
        parsed = parse_and_validate(raw, expected_metrics={"cosine_sim": -0.125, "levenshtein_sim": 0.25})
        self.assertEqual(parsed["cosine_sim"], -0.125)

    def test_metric_tolerance_accepts_within_bound_and_rejects_outside(self) -> None:
        ok_raw = _mock_payload(cosine_sim=0.684515 + METRIC_TOLERANCE * 0.5)
        parsed = parse_and_validate(ok_raw, expected_metrics=MOCK_EXPECTED_METRICS)
        self.assertIsInstance(parsed, dict)

        bad_raw = _mock_payload(cosine_sim=0.684515 + METRIC_TOLERANCE * 5)
        with self.assertRaises(JudgeValidationError):
            parse_and_validate(bad_raw, expected_metrics=MOCK_EXPECTED_METRICS)

        bad_lev = _mock_payload(levenshtein_sim=0.90)
        with self.assertRaises(JudgeValidationError):
            parse_and_validate(bad_lev, expected_metrics=MOCK_EXPECTED_METRICS)

    def test_rejects_malformed_and_markdown_wrapped_json(self) -> None:
        for bad in ("", "   ", "not json", "```json\n" + _mock_payload() + "\n```", "[1, 2, 3]"):
            with self.assertRaises(JudgeValidationError):
                parse_and_validate(bad)

    def test_rejects_missing_or_extra_fields(self) -> None:
        d = json.loads(_mock_payload())
        del d["negation_ok"]
        with self.assertRaises(JudgeValidationError):
            parse_and_validate(json.dumps(d))

        with self.assertRaises(JudgeValidationError):
            parse_and_validate(_mock_payload(extra_key=123))

    def test_rejects_invalid_score_types_and_bounds(self) -> None:
        for bad_score in (0, 6, -1, 3.0, 4.5, True, False, "4", None):
            with self.assertRaises(JudgeValidationError):
                parse_and_validate(_mock_payload(score=bad_score))

    def test_rejects_non_boolean_flag_values(self) -> None:
        for field in ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented"):
            for bad_val in ("true", "false", 1, 0, None):
                with self.assertRaises(JudgeValidationError):
                    parse_and_validate(_mock_payload(**{field: bad_val}))

    def test_rejects_out_of_range_metrics(self) -> None:
        for bad_cos in (-1.01, 1.01, "0.5", True, None):
            with self.assertRaises(JudgeValidationError):
                parse_and_validate(_mock_payload(cosine_sim=bad_cos))
        for bad_lev in (-0.01, 1.01, "0.5", False, None):
            with self.assertRaises(JudgeValidationError):
                parse_and_validate(_mock_payload(levenshtein_sim=bad_lev))

    def test_rejects_invalid_reason(self) -> None:
        for bad_reason in ("", "   ", 123, None, "Line 1\nLine 2", "x" * 401):
            with self.assertRaises(JudgeValidationError):
                parse_and_validate(_mock_payload(reason=bad_reason))


if __name__ == "__main__":
    unittest.main()
