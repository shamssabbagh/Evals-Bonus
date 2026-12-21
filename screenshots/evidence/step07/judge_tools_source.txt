# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#     "numpy",
#     "rapidfuzz",
#     "scikit-learn==1.8.0",
#     "sentence-transformers",
# ]
# ///
"""Deterministic lexical (Levenshtein) and semantic (Cosine) evaluation metrics."""

from __future__ import annotations

import argparse
import functools
import json
import pathlib
import sys
from typing import TYPE_CHECKING

import numpy as np
from rapidfuzz.distance import Levenshtein

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


@functools.lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    """Load the locally cached multilingual embedding model once per process."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME, local_files_only=True)


def levenshtein_sim(a: str, b: str) -> float:
    """Normalized Levenshtein similarity: 1 - distance(a, b) / max(len(a), len(b))."""
    if not a and not b:
        return 1.0
    max_len = max(len(a), len(b))
    return 1.0 - (Levenshtein.distance(a, b) / max_len)


def cosine_sim(a: str, b: str) -> float:
    """Cosine similarity in [-1.0, 1.0] via normalized MiniLM embeddings.

    Empty-string policy:
    - Both empty: returns 1.0 (identical empty inputs).
    - Exactly one empty: returns 0.0 (no semantic overlap).
    """
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    model = get_model()
    emb = model.encode([a, b], normalize_embeddings=True)
    raw = float(np.dot(emb[0], emb[1]))
    return max(-1.0, min(1.0, raw))


def cosine_dist(a: str, b: str) -> float:
    """Cosine distance defined as 1 - cosine_sim(a, b), in [0.0, 2.0]."""
    return 1.0 - cosine_sim(a, b)


def evaluate(a: str, b: str) -> dict[str, float]:
    """Compute all three deterministic metrics without duplicating embeddings."""
    lev = levenshtein_sim(a, b)
    cos = cosine_sim(a, b)
    return {
        "levenshtein_similarity": lev,
        "cosine_similarity": cos,
        "cosine_distance": 1.0 - cos,
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Compute Levenshtein and multilingual Cosine metrics for two UTF-8 files."
    )
    parser.add_argument("file_a", type=pathlib.Path, help="First UTF-8 text file.")
    parser.add_argument("file_b", type=pathlib.Path, help="Second UTF-8 text file.")
    args = parser.parse_args()
    text_a = args.file_a.read_text(encoding="utf-8").strip()
    text_b = args.file_b.read_text(encoding="utf-8").strip()
    print(json.dumps(evaluate(text_a, text_b), indent=2))


if __name__ == "__main__":
    main()
