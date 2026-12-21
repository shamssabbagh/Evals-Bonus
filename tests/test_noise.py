"""Reproducibility and correctness unit tests for noise.py (stdlib unittest)."""

from __future__ import annotations

import ast
import hashlib
import math
import pathlib
import string
import subprocess
import sys
import unittest

import noise

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXT_DIR = ROOT / "texts"
LEVELS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
NONZERO_LEVELS = (0.1, 0.2, 0.3, 0.4, 0.5)
SEEDS = (42, 43, 44)
STEP3_HASHES = {
    "t1.txt": "06ea3261ce3b",
    "t2.txt": "8a31e90b30ff",
    "t3.txt": "e6618d7f3cb8",
    "t4.txt": "66bee18bd28f",
    "t5.txt": "c4a108cae137",
    "t6.txt": "d2f1dfef8d9d",
}
PUNCT = set(string.punctuation)


def _extract_punct(text: str) -> str:
    return "".join(ch for ch in text if ch in PUNCT)


def _extract_digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


class TestNoiseInjector(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.texts = {
            name: (TEXT_DIR / name).read_text(encoding="utf-8")
            for name in sorted(STEP3_HASHES)
        }

    def test_line_limit_and_stdlib_only(self) -> None:
        src = (ROOT / "noise.py").read_text(encoding="utf-8")
        lines = src.splitlines()
        self.assertLessEqual(len(lines), 150, f"noise.py has {len(lines)} lines (>150)")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_mod = alias.name.split(".")[0]
                    self.assertIn(root_mod, sys.stdlib_module_names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                root_mod = node.module.split(".")[0]
                self.assertIn(root_mod, sys.stdlib_module_names)

    def test_zero_noise_exact_preservation(self) -> None:
        for name, text in self.texts.items():
            for seed in SEEDS:
                self.assertEqual(noise.char_noise(text, 0.0, seed), text, name)
                self.assertEqual(noise.word_noise(text, 0.0, seed), text, name)
                self.assertEqual(noise.apply_noise(text, "none", 0.0, seed), text, name)

    def test_deterministic_same_seed_all_texts_levels_seeds(self) -> None:
        for name, text in self.texts.items():
            for level in LEVELS:
                for seed in SEEDS:
                    self.assertEqual(
                        noise.char_noise(text, level, seed),
                        noise.char_noise(text, level, seed),
                        f"char mismatch {name} {level} {seed}",
                    )
                    self.assertEqual(
                        noise.word_noise(text, level, seed),
                        noise.word_noise(text, level, seed),
                        f"word mismatch {name} {level} {seed}",
                    )

    def test_different_seeds_produce_different_outputs(self) -> None:
        for name in ("t1.txt", "t4.txt", "t6.txt"):
            text = self.texts[name]
            for level in NONZERO_LEVELS:
                char_outs = {noise.char_noise(text, level, s) for s in SEEDS}
                word_outs = {noise.word_noise(text, level, s) for s in SEEDS}
                self.assertEqual(len(char_outs), len(SEEDS), f"char seed collision {name} {level}")
                self.assertEqual(len(word_outs), len(SEEDS), f"word seed collision {name} {level}")
                for out in char_outs | word_outs:
                    self.assertNotEqual(out, text)

    def test_punctuation_and_digits_preserved_across_all_conditions(self) -> None:
        for name, text in self.texts.items():
            orig_punct = _extract_punct(text)
            orig_digits = _extract_digits(text)
            for level in LEVELS:
                for seed in SEEDS:
                    c_out = noise.char_noise(text, level, seed)
                    w_out = noise.word_noise(text, level, seed)
                    self.assertEqual(_extract_punct(c_out), orig_punct, f"char punct {name} {level} {seed}")
                    self.assertEqual(_extract_punct(w_out), orig_punct, f"word punct {name} {level} {seed}")
                    self.assertEqual(_extract_digits(c_out), orig_digits, f"char digits {name} {level} {seed}")
                    self.assertEqual(_extract_digits(w_out), orig_digits, f"word digits {name} {level} {seed}")

    def test_english_and_hebrew_script_integrity(self) -> None:
        en_text = self.texts["t4.txt"]
        he_text = self.texts["t6.txt"]
        en_char = noise.char_noise(en_text, 0.2, 42)
        he_char = noise.char_noise(he_text, 0.2, 42)
        self.assertFalse(any("\u05D0" <= c <= "\u05EA" for c in en_char))
        self.assertTrue(any("\u05D0" <= c <= "\u05EA" for c in he_char))
        self.assertFalse(any("A" <= c <= "Z" or "a" <= c <= "z" for c in he_char))

        en_word = noise.word_noise(en_text, 0.2, 42)
        he_word = noise.word_noise(he_text, 0.2, 42)
        self.assertTrue(any(w in en_word for w in noise.EN_WORDS))
        self.assertTrue(any(w in he_word for w in noise.HE_WORDS))
        self.assertFalse(any(w in he_word for w in noise.EN_WORDS))

    def test_invalid_noise_levels_and_types_rejected(self) -> None:
        bad_levels = (-0.1, -1e-6, 0.5001, 0.6, 1.0, math.nan, math.inf, -math.inf, True, "0.2")
        for bad in bad_levels:
            with self.assertRaises(ValueError):
                noise.char_noise("hello world", bad, 42)  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                noise.word_noise("hello world", bad, 42)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            noise.apply_noise("hello", "none", 0.1, 42)
        with self.assertRaises(ValueError):
            noise.apply_noise("hello", "invalid", 0.2, 42)

    def test_empty_and_non_alphabetic_text_safe(self) -> None:
        for sample in ("", "   ", "12345, 67% (2026)!!"):
            for level in LEVELS:
                self.assertEqual(noise.char_noise(sample, level, 42), sample)
                self.assertEqual(noise.word_noise(sample, level, 42), sample)

    def test_cli_execution_matches_api_and_preserves_utf8(self) -> None:
        cases = [
            ("texts/t4.txt", "char", "0.2", "42"),
            ("texts/t4.txt", "word", "0.4", "42"),
            ("texts/t6.txt", "char", "0.2", "42"),
            ("texts/t6.txt", "word", "0.2", "42"),
        ]
        for rel_path, ntype, lvl, seed in cases:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "noise.py"), str(ROOT / rel_path), "--type", ntype, "--level", lvl, "--seed", seed],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            expected = noise.apply_noise((ROOT / rel_path).read_text(encoding="utf-8"), ntype, float(lvl), int(seed))
            self.assertEqual(proc.stdout, expected)

    def test_original_texts_remain_unchanged(self) -> None:
        for name, expected_sha in STEP3_HASHES.items():
            actual = hashlib.sha256((TEXT_DIR / name).read_bytes()).hexdigest()[:12]
            self.assertEqual(actual, expected_sha, f"{name} was modified!")


if __name__ == "__main__":
    unittest.main()
