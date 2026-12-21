"""Unit tests for judge_tools.py (stdlib unittest, offline cached MiniLM)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import judge_tools

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestJudgeTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = judge_tools.get_model()

    def test_line_limit_and_inline_script_metadata(self) -> None:
        src = (ROOT / "judge_tools.py").read_text(encoding="utf-8")
        lines = src.splitlines()
        self.assertLessEqual(len(lines), 150, f"judge_tools.py has {len(lines)} lines (>150)")
        self.assertIn("# /// script", src)
        self.assertIn("sentence-transformers", src)
        self.assertIn("rapidfuzz", src)
        self.assertIn("local_files_only=True", src)

    def test_offline_single_model_load_and_dimension(self) -> None:
        m1 = judge_tools.get_model()
        m2 = judge_tools.get_model()
        self.assertIs(m1, m2)
        self.assertEqual(m1.get_embedding_dimension(), 384)

    def test_levenshtein_formula_exact(self) -> None:
        self.assertAlmostEqual(judge_tools.levenshtein_sim("kitten", "sitting"), 1.0 - 3 / 7, places=12)
        self.assertAlmostEqual(judge_tools.levenshtein_sim("cat", "cart"), 0.75, places=12)
        self.assertEqual(judge_tools.levenshtein_sim("abc", "xyz"), 0.0)

    def test_identical_strings(self) -> None:
        s = "Working memory capacity correlates with selective attention."
        res = judge_tools.evaluate(s, s)
        self.assertEqual(res["levenshtein_similarity"], 1.0)
        self.assertAlmostEqual(res["cosine_similarity"], 1.0, places=5)
        self.assertAlmostEqual(res["cosine_distance"], 0.0, places=5)

    def test_completely_different_strings_and_negative_cosine_unclamped(self) -> None:
        self.assertEqual(judge_tools.levenshtein_sim("12345", "abcde"), 0.0)
        a = "The patient experienced severe anxiety."
        c = "The weather was sunny yesterday."
        res = judge_tools.evaluate(a, c)
        self.assertLess(res["levenshtein_similarity"], 0.50)
        self.assertLess(res["cosine_similarity"], 0.0)
        self.assertGreater(res["cosine_distance"], 1.0)
        self.assertGreaterEqual(res["cosine_similarity"], -1.0)
        self.assertLessEqual(res["cosine_similarity"], 1.0)
        self.assertGreaterEqual(res["cosine_distance"], 0.0)
        self.assertLessEqual(res["cosine_distance"], 2.0)

    def test_empty_strings_and_one_empty_string(self) -> None:
        both = judge_tools.evaluate("", "")
        self.assertEqual(both["levenshtein_similarity"], 1.0)
        self.assertEqual(both["cosine_similarity"], 1.0)
        self.assertEqual(both["cosine_distance"], 0.0)

        left = judge_tools.evaluate("", "psychology")
        right = judge_tools.evaluate("psychology", "")
        for res in (left, right):
            self.assertEqual(res["levenshtein_similarity"], 0.0)
            self.assertEqual(res["cosine_similarity"], 0.0)
            self.assertEqual(res["cosine_distance"], 1.0)

    def test_symmetry_and_distance_identity(self) -> None:
        pairs = [
            ("The patient experienced severe anxiety.", "The patient suffered from intense anxiety."),
            ("ויסות רגשי יעיל מאפשר תגובה גמישה.", "ויסות רגשות טוב תומך בתגובה מאוזנת."),
        ]
        for a, b in pairs:
            ab = judge_tools.evaluate(a, b)
            ba = judge_tools.evaluate(b, a)
            self.assertEqual(ab["levenshtein_similarity"], ba["levenshtein_similarity"])
            self.assertAlmostEqual(ab["cosine_similarity"], ba["cosine_similarity"], places=6)
            self.assertAlmostEqual(ab["cosine_distance"], ba["cosine_distance"], places=6)
            self.assertAlmostEqual(ab["cosine_distance"], 1.0 - ab["cosine_similarity"], places=12)
            self.assertAlmostEqual(judge_tools.cosine_dist(a, b), 1.0 - judge_tools.cosine_sim(a, b), places=6)

    def test_english_and_hebrew_semantic_paraphrases(self) -> None:
        en_sim = judge_tools.cosine_sim(
            "The patient experienced severe anxiety.",
            "The patient suffered from intense anxiety.",
        )
        en_diff = judge_tools.cosine_sim(
            "The patient experienced severe anxiety.",
            "The weather was sunny yesterday.",
        )
        self.assertGreater(en_sim, 0.90)
        self.assertGreater(en_sim, en_diff)

        he_sim = judge_tools.cosine_sim(
            "המטופלת חוותה חרדה חמורה לפני המבחן.",
            "המטופלת סבלה מחרדה עזה לקראת הבחינה.",
        )
        he_diff = judge_tools.cosine_sim(
            "המטופלת חוותה חרדה חמורה לפני המבחן.",
            "מזג האוויר אתמול היה שמשי וחמים.",
        )
        self.assertGreater(he_sim, 0.75)
        self.assertGreater(he_sim, he_diff)

    def test_project_english_and_hebrew_files(self) -> None:
        t1 = (ROOT / "texts" / "t1.txt").read_text(encoding="utf-8").strip()
        t6 = (ROOT / "texts" / "t6.txt").read_text(encoding="utf-8").strip()
        self.assertAlmostEqual(judge_tools.evaluate(t1, t1)["cosine_similarity"], 1.0, places=5)
        self.assertAlmostEqual(judge_tools.evaluate(t6, t6)["cosine_similarity"], 1.0, places=5)

    def test_reproducibility_and_no_duplicate_embedding_calls(self) -> None:
        a = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
        b = "Dr. Cohen did not approve the 2025 budget because the report came late."
        r1 = judge_tools.evaluate(a, b)
        r2 = judge_tools.evaluate(a, b)
        for key in ("levenshtein_similarity", "cosine_similarity", "cosine_distance"):
            self.assertAlmostEqual(r1[key], r2[key], places=6)

        with mock.patch.object(self.model, "encode", wraps=self.model.encode) as spy:
            judge_tools.evaluate(a, b)
            self.assertEqual(spy.call_count, 1)

    def test_cli_valid_json_output_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p1 = pathlib.Path(tmp) / "a.txt"
            p2 = pathlib.Path(tmp) / "b.txt"
            p1.write_text("החוקרים הדגישו כי ויסות רגשי יעיל אינו מבטל רגשות שליליים.\n", encoding="utf-8")
            p2.write_text("החוקרים ציינו שוויסות רגשי טוב אינו מוחק רגשות שליליים.\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "judge_tools.py"), str(p1), str(p2)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            data = json.loads(proc.stdout)
            self.assertEqual(
                set(data.keys()),
                {"levenshtein_similarity", "cosine_similarity", "cosine_distance"},
            )
            self.assertAlmostEqual(data["cosine_distance"], 1.0 - data["cosine_similarity"], places=12)
            self.assertGreater(data["cosine_similarity"], 0.85)


if __name__ == "__main__":
    unittest.main()
