"""Deterministic character-level and word-level noise injector (English & Hebrew)."""

from __future__ import annotations

import argparse
import math
import pathlib
import random
import re
import sys

EN_ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm")
HE_ROWS = ("/'קראטוןםפ", "שדגכעיחלךף", "זסבהנמצתץ")

EN_WORDS = (
    "banana", "spaceship", "violin", "umbrella", "cactus", "submarine",
    "pancake", "glacier", "trumpet", "flamingo", "lighthouse", "avocado",
    "boomerang", "teapot", "volcano", "squirrel", "accordion", "pineapple",
    "lantern", "penguin", "tractor", "marble", "giraffe", "compass",
    "pretzel", "tornado", "hammock", "anchor", "dolphin", "windmill",
)
HE_WORDS = (
    "בננה", "חללית", "כינור", "מטרייה", "קקטוס", "צוללת",
    "פנקייק", "קרחון", "חצוצרה", "פלמינגו", "מגדלור", "אבוקדו",
    "בומרנג", "קומקום", "געש", "סנאי", "אקורדיון", "אננס",
    "פנס", "פינגווין", "טרקטור", "גולה", "גירפה", "מצפן",
    "בייגלה", "טורנדו", "ערסל", "עוגן", "דולפין", "טחנה",
)

WORD_RE = re.compile(r"[A-Za-z]+|[\u05D0-\u05EA]+")


def _build_neighbors(rows: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
    grid = {(r, c): ch for r, row in enumerate(rows) for c, ch in enumerate(row)}
    out: dict[str, tuple[str, ...]] = {}
    for (r, c), ch in grid.items():
        if not ch.isalpha():
            continue
        nbrs = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                cand = grid.get((r + dr, c + dc))
                if cand and cand.isalpha() and cand != ch:
                    nbrs.append(cand)
        out[ch] = tuple(nbrs)
    return out


NEIGHBORS = {**_build_neighbors(EN_ROWS), **_build_neighbors(HE_ROWS)}


def validate_level(level: float) -> float:
    """Validate that noise level is a finite float in [0.0, 0.5]."""
    if isinstance(level, bool) or not isinstance(level, (int, float)):
        raise ValueError(f"Noise level must be numeric, got {type(level).__name__}")
    val = float(level)
    if math.isnan(val) or val < 0.0 or val > 0.5:
        raise ValueError(f"Noise level must be within [0.0, 0.5], got {level}")
    return val


def char_noise(text: str, level: float, seed: int) -> str:
    """Apply deterministic keyboard-replace, delete, or adjacent-swap to letters."""
    lvl = validate_level(level)
    if not text or lvl == 0.0:
        return text
    chars = list(text)
    eligible = [i for i, ch in enumerate(chars) if ch.isalpha()]
    if not eligible:
        return text
    rng = random.Random(seed)
    count = min(len(eligible), max(1, round(len(eligible) * lvl)))
    targets = sorted(rng.sample(eligible, count), reverse=True)
    for idx in targets:
        ch = chars[idx]
        low = ch.lower()
        nbrs = NEIGHBORS.get(low)
        op = rng.choice(("replace", "delete", "swap"))
        if op == "swap" and idx + 1 < len(chars) and chars[idx + 1].isalpha():
            chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
        elif op == "delete":
            del chars[idx]
        elif nbrs:
            rep = rng.choice(nbrs)
            chars[idx] = rep.upper() if ch.isupper() else rep
        else:
            del chars[idx]
    return "".join(chars)


def word_noise(text: str, level: float, seed: int) -> str:
    """Replace a deterministic fraction of alphabetic words with unrelated words."""
    lvl = validate_level(level)
    if not text or lvl == 0.0:
        return text
    matches = list(WORD_RE.finditer(text))
    if not matches:
        return text
    rng = random.Random(seed)
    count = min(len(matches), max(1, round(len(matches) * lvl)))
    chosen = set(rng.sample(range(len(matches)), count))
    parts: list[str] = []
    pos = 0
    for idx, m in enumerate(matches):
        parts.append(text[pos:m.start()])
        word = m.group(0)
        if idx in chosen:
            vocab = HE_WORDS if "\u05D0" <= word[0] <= "\u05EA" else EN_WORDS
            cand = rng.choice(vocab)
            if cand.lower() == word.lower():
                cand = vocab[(vocab.index(cand) + 1) % len(vocab)]
            parts.append(cand)
        else:
            parts.append(word)
        pos = m.end()
    parts.append(text[pos:])
    return "".join(parts)


def apply_noise(text: str, noise_type: str, level: float, seed: int) -> str:
    """Dispatch noise injection by type ('none', 'char', or 'word')."""
    lvl = validate_level(level)
    if noise_type == "none":
        if lvl != 0.0:
            raise ValueError("Noise type 'none' requires level 0.0")
        return text
    if noise_type == "char":
        return char_noise(text, lvl, seed)
    if noise_type == "word":
        return word_noise(text, lvl, seed)
    raise ValueError(f"Unsupported noise type: {noise_type!r}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Deterministic EN/HE noise injector.")
    parser.add_argument("file", type=pathlib.Path, help="Input UTF-8 text file.")
    parser.add_argument("--type", choices=("none", "char", "word"), required=True)
    parser.add_argument("--level", type=float, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    text = args.file.read_text(encoding="utf-8")
    sys.stdout.write(apply_noise(text, args.type, args.level, args.seed))


if __name__ == "__main__":
    main()
