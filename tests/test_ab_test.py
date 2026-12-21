"""Offline unit tests for ab_test.py, Version B prompts, and A/B Test 2 judge setup.

All statistical test inputs are clearly marked SYNTHETIC fixtures created strictly
inside temporary directories — never mixed with real experimental results.
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import tempfile
import unittest

import ab_test
from orchestrator.grid import load_prompts

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _write_synthetic_ab_csvs(
    tmp_dir: pathlib.Path,
    rows_a: list[dict],
    rows_b: list[dict],
) -> tuple[pathlib.Path, pathlib.Path]:
    p_a = tmp_dir / "synthetic_A.csv"
    p_b = tmp_dir / "synthetic_B.csv"
    cols_a = list(rows_a[0].keys())
    cols_b = list(rows_b[0].keys())
    with p_a.open("w", encoding="utf-8", newline="") as fa:
        w = csv.DictWriter(fa, fieldnames=cols_a)
        w.writeheader()
        w.writerows(rows_a)
    with p_b.open("w", encoding="utf-8", newline="") as fb:
        w = csv.DictWriter(fb, fieldnames=cols_b)
        w.writeheader()
        w.writerows(rows_b)
    return p_a, p_b


class TestABTestAndVersionBPrep(unittest.TestCase):
    def test_lecture_20pair_benchmark_and_reproducibility(self) -> None:
        """Reproduce the PDF Sec. 12.1-12.3 benchmark (8 improvements of +1, 12 ties -> diff=+0.40, p~0.004 one-sided)."""
        a_scores = [4, 5, 2, 5, 4, 3, 3, 3, 3, 4, 4, 4, 2, 3, 5, 4, 5, 4, 3, 4]  # mean = 3.7
        b_scores = [5, 5, 2, 5, 4, 4, 4, 4, 3, 5, 5, 4, 2, 4, 5, 4, 5, 4, 4, 4]  # mean = 4.1

        r1 = ab_test.paired_permutation_test(a_scores, b_scores, n_permutations=10_000, seed=0, alternative="greater")
        r2 = ab_test.paired_permutation_test(a_scores, b_scores, n_permutations=10_000, seed=0, alternative="greater")
        self.assertEqual(r1, r2)  # exact reproducibility

        self.assertAlmostEqual(r1["mean_a"], 3.7, places=6)
        self.assertAlmostEqual(r1["mean_b"], 4.1, places=6)
        self.assertAlmostEqual(r1["mean_diff"], 0.4, places=6)
        self.assertEqual((r1["n_improved"], r1["n_tied"], r1["n_worsened"]), (8, 12, 0))
        self.assertLess(r1["p_one_sided_greater"], 0.01)
        self.assertLess(r1["p_two_sided"], 0.02)
        self.assertGreater(r1["effect_size_dz"], 0.7)
        self.assertGreater(r1["ci95_low"], 0.0)

    def test_null_fixture_reports_improvement_not_proven_never_b_is_worse(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            rows_a, rows_b = [], []
            for i in range(1, 21):
                base_j = 3 + (i % 2)
                delta = 0 if i % 2 == 0 else (-1 if i <= 10 else 1)  # symmetric zero net diff
                rows_a.append({
                    "text": f"t{(i % 4) + 1}", "noise": "char", "level": f"{0.1 * ((i % 5) + 1):.1f}", "seed": "42",
                    "status": "completed", "judge_score": base_j, "cosine_sim": 0.85,
                    "levenshtein_sim": 0.80, "meaning_preserved": "True",
                })
                rows_b.append({
                    "text": f"t{(i % 4) + 1}", "noise": "char", "level": f"{0.1 * ((i % 5) + 1):.1f}", "seed": "42",
                    "status": "completed", "judge_score": base_j + delta, "cosine_sim": 0.85,
                    "levenshtein_sim": 0.80, "meaning_preserved": "True",
                })
            pa, pb = _write_synthetic_ab_csvs(td_path, rows_a, rows_b)
            report = ab_test.run_ab_analysis(pa, pb, alternative="greater", n_permutations=2000, seed=0)
            self.assertGreaterEqual(report["metrics"]["judge_score"]["p_value"], 0.05)
            self.assertIn("improvement is not proven", report["conclusion"].lower())
            self.assertNotIn("worse", report["conclusion"].lower())

    def test_subset_pairing_and_ab_test_2_two_sided_with_mcnemar_and_holm(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            # Synthetic A has extra unmatched rows (like 198-row A.csv vs 66-row B.csv)
            rows_a, rows_b = [], []
            for i in range(1, 31):
                pid = f"SYN{i:02d}"
                kept_a = i <= 10
                kept_b = i <= 20  # 10 discordant improvements, 0 regressions -> strong McNemar signal
                rows_a.append({
                    "pair_id": pid, "status": "completed",
                    "judge_score": 4 if kept_a else 2,
                    "meaning_preserved": str(kept_a),
                    "judge_match_human": "True" if i <= 24 else "False",
                })
                if i <= 24:
                    rows_b.append({
                        "pair_id": pid, "status": "completed",
                        "judge_score": 5 if kept_b else 2,
                        "meaning_preserved": str(kept_b),
                        "judge_match_human": "True" if i <= 22 else "False",
                    })
            pa, pb = _write_synthetic_ab_csvs(td_path, rows_a, rows_b)
            report = ab_test.run_ab_analysis(
                pa, pb,
                label_a="SYNTHETIC Judge Pro",
                label_b="SYNTHETIC Judge Flash",
                key_cols=("pair_id",),
                metrics=("judge_score", "meaning_preserved", "judge_match_human"),
                primary_metric="judge_score",
                alternative="two-sided",
                n_permutations=2000,
                seed=0,
            )
            self.assertEqual(report["counts"]["n_a_total"], 30)
            self.assertEqual(report["counts"]["n_b_total"], 24)
            self.assertEqual(report["counts"]["n_paired"], 24)
            self.assertEqual(report["counts"]["n_unmatched_a"], 6)
            self.assertEqual(report["counts"]["n_unmatched_b"], 0)

            mp = report["metrics"]["meaning_preserved"]
            self.assertIsNotNone(mp["mcnemar"])
            self.assertEqual(mp["mcnemar"]["b_improved_over_a"], 10)
            self.assertEqual(mp["mcnemar"]["a_better_than_b"], 0)
            self.assertLess(mp["mcnemar"]["exact_mcnemar_p"], 0.01)

            # Verify Holm-Bonferroni monotonicity: p_holm >= p_value and <= p_bonferroni
            for m_res in report["metrics"].values():
                self.assertGreaterEqual(m_res["p_holm"], m_res["p_value"])
                self.assertLessEqual(m_res["p_holm"], m_res["p_bonferroni"] + 1e-9)

            md = ab_test.format_markdown(report)
            self.assertIn("Paired A/B Statistical Test", md)
            self.assertIn("Holm", md)

    def test_unmatched_b_row_and_duplicate_keys_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            pa, pb = _write_synthetic_ab_csvs(
                td_path,
                [{"pair_id": "S01", "status": "completed", "judge_score": 4}],
                [
                    {"pair_id": "S01", "status": "completed", "judge_score": 5},
                    {"pair_id": "S99", "status": "completed", "judge_score": 5},
                ],
            )
            with self.assertRaises(ValueError):
                ab_test.load_paired_datasets(pa, pb, key_cols=("pair_id",))

    def test_version_b_prompts_and_judge_flash_single_variable_isolation(self) -> None:
        prompts_a, hashes_a = load_prompts("A", ROOT / "versions")
        prompts_b, hashes_b = load_prompts("B", ROOT / "versions")

        # Judge prompt must be byte-identical between A and B
        self.assertEqual(prompts_a["judge"], prompts_b["judge"])
        self.assertEqual(hashes_a["judge"], hashes_b["judge"])

        # Each Version B translator prompt must be distinct from A, structured, and translation-only
        for name, target_lang in (("translator-fr", "French"), ("translator-he", "Hebrew"), ("translator-en", "English")):
            self.assertNotEqual(hashes_a[name], hashes_b[name])
            body = prompts_b[name]
            for required in ("ROLE:", "TASK:", "FORMAT:", "proper name", "number", "date", "negation", "Psychology", "factual", target_lang, "Never print"):
                self.assertIn(required, body, f"Missing {required!r} in versions/B/{name}.md")

            # Verify .agents/agents/<name>-b.md and agents/<name>-b.md mirror versions/B verbatim & keep model: flash
            for folder in (ROOT / ".agents" / "agents", ROOT / "agents"):
                agent_text = (folder / f"{name}-b.md").read_text(encoding="utf-8")
                self.assertIn("model: flash", agent_text)
                self.assertIn("tools: []", agent_text)
                self.assertIn("isolation: context", agent_text)
                self.assertTrue(agent_text.strip().endswith(body.strip()))

        # Verify judge-flash.md has byte-identical rubric body to versions/judge.md and ONLY changes model to flash
        judge_body = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8").strip()
        for folder in (ROOT / ".agents" / "agents", ROOT / "agents"):
            jf_text = (folder / "judge-flash.md").read_text(encoding="utf-8")
            self.assertIn("model: flash", jf_text)
            self.assertIn("tools: []", jf_text)
            self.assertIn("isolation: context", jf_text)
            body_after_fm = jf_text.split("---", 2)[2].strip()
            self.assertEqual(
                hashlib.sha256(body_after_fm.encode("utf-8")).hexdigest(),
                hashlib.sha256(judge_body.encode("utf-8")).hexdigest(),
            )


if __name__ == "__main__":
    unittest.main()
