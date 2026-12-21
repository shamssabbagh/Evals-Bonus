"""Offline unit tests for agreement.py, threshold.py, and plot.py using synthetic fixtures only.

All synthetic test data is created inside temporary directories and never mixed with real
experimental results or real human rating files.
"""

from __future__ import annotations

import csv
import pathlib
import tempfile
import unittest

import agreement
import plot as plot_mod
import threshold


def _write_synthetic_fixture(tmp_dir: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    """Create clearly marked SYNTHETIC test fixtures (10 rows) for offline unit verification."""
    rater_a = tmp_dir / "synthetic_rater_A.csv"
    rater_b = tmp_dir / "synthetic_rater_B.csv"
    key_csv = tmp_dir / "synthetic_key.csv"

    # Synthetic labels:
    # A: [T, T, T, T, T, F, F, F, F, F]
    # B: [T, T, T, T, F, T, F, F, F, F]  -> p_o = 0.8, p_e = 0.5*0.5 + 0.5*0.5 = 0.5, kappa = 0.60
    rows_meta = [
        ("S01", "yes", "yes", 0.96, True),
        ("S02", "yes", "yes", 0.91, True),
        ("S03", "yes", "yes", 0.87, True),
        ("S04", "yes", "yes", 0.82, True),
        ("S05", "yes", "no", 0.88, False),
        ("S06", "no", "yes", 0.86, False),
        ("S07", "no", "no", 0.90, False),  # high-cosine FP at 0.85
        ("S08", "no", "no", 0.78, False),
        ("S09", "no", "no", 0.68, False),
        ("S10", "no", "no", 0.55, False),
    ]

    with rater_a.open("w", encoding="utf-8-sig", newline="") as fa, \
         rater_b.open("w", encoding="utf-8-sig", newline="") as fb, \
         key_csv.open("w", encoding="utf-8", newline="") as fk:
        wa = csv.DictWriter(fa, fieldnames=["pair_id", "original_text", "final_text", "human_kept", "notes"])
        wb = csv.DictWriter(fb, fieldnames=["pair_id", "original_text", "final_text", "human_kept", "notes"])
        wk = csv.DictWriter(fk, fieldnames=[
            "pair_id", "run_id", "stratum", "text", "language", "route",
            "noise", "level", "seed", "cosine_sim", "levenshtein_sim",
            "judge_score", "meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented",
        ])
        wa.writeheader()
        wb.writeheader()
        wk.writeheader()
        for pid, la, lb, cos, j_kept in rows_meta:
            wa.writerow({"pair_id": pid, "original_text": "SYNTH_ORIG", "final_text": "SYNTH_FIN", "human_kept": la, "notes": ""})
            wb.writerow({"pair_id": pid, "original_text": "SYNTH_ORIG", "final_text": "SYNTH_FIN", "human_kept": lb, "notes": ""})
            wk.writerow({
                "pair_id": pid, "run_id": f"SYNTH-{pid}", "stratum": "synthetic",
                "text": "t1", "language": "English", "route": "EN -> FR -> HE -> EN",
                "noise": "char", "level": 0.2, "seed": 42,
                "cosine_sim": cos, "levenshtein_sim": 0.8,
                "judge_score": 4 if j_kept else 2, "meaning_preserved": str(j_kept),
                "names_ok": "True", "numbers_ok": "True", "negation_ok": "True", "invented": "False",
            })
    return rater_a, rater_b, key_csv


class TestAgreementAndThreshold(unittest.TestCase):
    def test_cohens_kappa_known_values_and_edge_cases(self) -> None:
        # Perfect agreement -> kappa = 1.0
        perf = agreement.cohens_kappa([True, False, True, False], [True, False, True, False])
        self.assertEqual(perf["percent_agreement"], 100.0)
        self.assertAlmostEqual(perf["cohens_kappa"], 1.0, places=6)

        # Known symmetric case: p_o = 0.8, p_e = 0.5 -> kappa = 0.6
        a = [True] * 5 + [False] * 5
        b = [True] * 4 + [False, True] + [False] * 4
        res = agreement.cohens_kappa(a, b)
        self.assertEqual(res["percent_agreement"], 80.0)
        self.assertAlmostEqual(res["p_e"], 0.5, places=6)
        self.assertAlmostEqual(res["cohens_kappa"], 0.6, places=6)

        # All-True edge case (p_e = 1.0, p_o = 1.0) -> no division by zero
        all_t = agreement.cohens_kappa([True, True, True], [True, True, True])
        self.assertAlmostEqual(all_t["cohens_kappa"], 1.0, places=6)

    def test_confusion_matrix_and_dual_rater_pipeline_on_synthetic_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            ra, rb, key = _write_synthetic_fixture(td_path)
            report = agreement.evaluate_agreement(ra, rb, key, cosine_threshold=0.85, consensus_mode="strict_and")

            self.assertEqual(report["human_inter_rater"]["percent_agreement"], 80.0)
            self.assertAlmostEqual(report["human_inter_rater"]["cohens_kappa"], 0.6, places=6)

            # Under strict_and consensus, S01..S04 are True, S05..S10 are False
            # Judge matches S01..S10 exactly -> TP=4, FP=0, FN=0, TN=6
            cj = report["consensus_vs_judge"]
            self.assertEqual((cj["tp"], cj["fp"], cj["fn"], cj["tn"]), (4, 0, 0, 6))
            self.assertAlmostEqual(cj["accuracy"], 1.0, places=6)

            # Cosine >= 0.85: S01,S02,S03 (TP=3), S04 missed (FN=1), S05,S06,S07 false positives (FP=3), S08..S10 (TN=3)
            cc = report["consensus_vs_cosine"]
            self.assertEqual((cc["tp"], cc["fp"], cc["fn"], cc["tn"]), (3, 3, 1, 3))
            self.assertAlmostEqual(cc["precision"], 0.5, places=6)
            self.assertAlmostEqual(cc["recall"], 0.75, places=6)

            out_md = td_path / "synthetic_agreement.md"
            out_png = td_path / "synthetic_confusion.png"
            out_md.write_text(agreement.format_markdown(report), encoding="utf-8")
            agreement.plot_confusion_matrices(report, out_png)
            self.assertTrue(out_md.is_file() and "Cohen's" in out_md.read_text(encoding="utf-8"))
            self.assertTrue(out_png.is_file() and out_png.stat().st_size > 1000)

    def test_threshold_sweep_monotonicity_and_plot_on_synthetic_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            ra, rb, key = _write_synthetic_fixture(td_path)
            res = threshold.run_threshold_analysis(ra, rb, key, start=0.60, end=0.95, step=0.01, fp_weight=2.0, fn_weight=1.0)
            rows = res["sweep"]
            self.assertEqual(len(rows), 36)
            self.assertAlmostEqual(rows[0]["threshold"], 0.60, places=4)
            self.assertAlmostEqual(rows[-1]["threshold"], 0.95, places=4)

            # Monotonicity: as threshold rises, FP must be non-increasing and FN non-decreasing
            for prev, curr in zip(rows, rows[1:]):
                self.assertLessEqual(curr["fp"], prev["fp"])
                self.assertGreaterEqual(curr["fn"], prev["fn"])

            out_md = td_path / "synthetic_threshold.md"
            out_png = td_path / "synthetic_threshold.png"
            out_md.write_text(
                threshold.format_markdown(rows, res["recommended_threshold"], 2.0, 1.0, "strict_and"),
                encoding="utf-8",
            )
            threshold.plot_threshold_sweep(rows, out_png, best_row=res["recommended_threshold"])
            self.assertTrue(out_md.is_file() and "| `0.60` |" in out_md.read_text(encoding="utf-8"))
            self.assertTrue(out_png.is_file() and out_png.stat().st_size > 1000)

    def test_blank_human_sheets_rejected_and_completed_real_sheets_valid(self) -> None:
        # 1. Both scripts must strictly refuse blank human_kept sheets (tested via temp blank fixture)
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            blank_a = td_path / "blank_rater_A.csv"
            blank_b = td_path / "blank_rater_B.csv"
            _, _, syn_key = _write_synthetic_fixture(td_path)
            for p in (blank_a, blank_b):
                with p.open("w", encoding="utf-8-sig", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=["pair_id", "original_text", "final_text", "human_kept", "notes"])
                    w.writeheader()
                    w.writerow({"pair_id": "S01", "original_text": "SYNTH_ORIG", "final_text": "SYNTH_FIN", "human_kept": "", "notes": ""})
            with self.assertRaises(agreement.IncompleteHumanRatingsError):
                agreement.evaluate_agreement(blank_a, blank_b, syn_key)
            with self.assertRaises(agreement.IncompleteHumanRatingsError):
                threshold.run_threshold_analysis(blank_a, blank_b, syn_key)

        # 2. Verify real completed human sheets preserve exact blinded schema & valid 48 ratings
        ra = pathlib.Path("results/human_rater_A.csv")
        rb = pathlib.Path("results/human_rater_B.csv")
        key = pathlib.Path("results/human_eval_key.csv")
        self.assertTrue(ra.is_file() and rb.is_file() and key.is_file())

        for sheet in (ra, rb):
            with sheet.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh)
                self.assertEqual(reader.fieldnames, ["pair_id", "original_text", "final_text", "human_kept", "notes"])
                rows = list(reader)
            self.assertEqual(len(rows), 48)
            self.assertTrue(all((r["human_kept"] or "").strip().lower() in ("yes", "no") for r in rows))

        ag = agreement.evaluate_agreement(ra, rb, key, cosine_threshold=0.85, consensus_mode="agreed_only")
        self.assertEqual(ag["n_pairs"], 48)
        thr = threshold.run_threshold_analysis(ra, rb, key, start=0.60, end=0.95, step=0.01, consensus_mode="agreed_only")
        self.assertEqual(thr["n"], 48)
        self.assertEqual(len(thr["sweep"]), 36)

    def test_plot_module_dataset_and_refusal_detection(self) -> None:
        refusals = plot_mod.detect_refusal_run_ids(pathlib.Path("runs/log-A.jsonl"))
        self.assertEqual(
            refusals,
            {"A-t6-char-50-s42-a10c37b9", "A-t6-char-50-s43-40138826", "A-t6-char-50-s44-c7239397"},
        )
        df = plot_mod.load_dataset(pathlib.Path("results/A.csv"), pathlib.Path("runs/log-A.jsonl"))
        self.assertEqual(len(df), 198)
        self.assertEqual(int(df["is_refusal"].sum()), 3)


if __name__ == "__main__":
    unittest.main()
