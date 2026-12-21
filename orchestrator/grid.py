"""Experimental grid generation, route selection, and prompt loading/hashing."""

from __future__ import annotations

import hashlib
import json
import pathlib
from dataclasses import dataclass

TRANSLATOR_NAMES = ("translator-fr", "translator-he", "translator-en")

EN_ROUTE = (
    ("translator-fr", "English -> French"),
    ("translator-he", "French -> Hebrew"),
    ("translator-en", "Hebrew -> English"),
)
HE_ROUTE = (
    ("translator-en", "Hebrew -> English"),
    ("translator-fr", "English -> French"),
    ("translator-he", "French -> Hebrew"),
)

CLASSROOM_TEXTS = ("t1", "t2", "t3", "t4")
CLASSROOM_CONDITIONS = (
    ("none", 0.0),
    ("char", 0.2),
    ("char", 0.4),
    ("word", 0.2),
    ("word", 0.4),
)
CLASSROOM_SEEDS = (42,)

BONUS_TEXTS = ("t1", "t2", "t3", "t4", "t5", "t6")
BONUS_CONDITIONS = (
    ("none", 0.0),
    ("char", 0.1),
    ("char", 0.2),
    ("char", 0.3),
    ("char", 0.4),
    ("char", 0.5),
    ("word", 0.1),
    ("word", 0.2),
    ("word", 0.3),
    ("word", 0.4),
    ("word", 0.5),
)
BONUS_SEEDS = (42, 43, 44)


@dataclass(frozen=True)
class LoopSpec:
    grid: str
    version: str
    text: str
    language: str
    route: tuple[tuple[str, str], ...]
    noise: str
    level: float
    seed: int

    @property
    def key(self) -> str:
        return f"{self.grid}|{self.version}|{self.text}|{self.noise}|{self.level:.1f}|{self.seed}"

    @property
    def route_label(self) -> str:
        return "HE -> EN -> FR -> HE" if self.language == "Hebrew" else "EN -> FR -> HE -> EN"


def _sha256_short(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def load_prompts(
    version: str,
    versions_dir: pathlib.Path = pathlib.Path("versions"),
) -> tuple[dict[str, str], dict[str, str]]:
    """Load exact translator prompts for `version` and the shared judge prompt."""
    if version not in ("A", "B"):
        raise ValueError(f"Unsupported version: {version!r} (expected 'A' or 'B')")
    vdir = versions_dir / version
    if not vdir.is_dir():
        raise FileNotFoundError(f"Prompt version directory not found: {vdir}")

    prompts: dict[str, str] = {}
    hashes: dict[str, str] = {}
    missing: list[str] = []
    for name in TRANSLATOR_NAMES:
        path = vdir / f"{name}.md"
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            missing.append(str(path))
        else:
            body = path.read_text(encoding="utf-8").strip()
            prompts[name] = body
            hashes[name] = _sha256_short(body)

    if missing:
        raise FileNotFoundError(
            f"Version {version} is not ready; missing or empty prompt file(s): {', '.join(missing)}"
        )

    judge_path = versions_dir / "judge.md"
    if not judge_path.is_file() or not judge_path.read_text(encoding="utf-8").strip():
        raise FileNotFoundError(f"Judge prompt file missing or empty: {judge_path}")
    judge_body = judge_path.read_text(encoding="utf-8").strip()
    prompts["judge"] = judge_body
    hashes["judge"] = _sha256_short(judge_body)
    return prompts, hashes


def _load_languages(texts_dir: pathlib.Path) -> dict[str, str]:
    manifest_path = texts_dir / "manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        return {entry["id"]: entry["language"] for entry in manifest.get("texts", [])}
    return {f"t{i}": ("Hebrew" if i == 6 else "English") for i in range(1, 7)}


def build_grid(
    grid: str,
    version: str,
    texts_dir: pathlib.Path = pathlib.Path("texts"),
) -> list[LoopSpec]:
    """Build the exact classroom (20) or bonus (198) experimental grid."""
    if grid == "classroom":
        texts, conditions, seeds = CLASSROOM_TEXTS, CLASSROOM_CONDITIONS, CLASSROOM_SEEDS
        expected_len = 20
    elif grid == "bonus":
        texts, conditions, seeds = BONUS_TEXTS, BONUS_CONDITIONS, BONUS_SEEDS
        expected_len = 198
    else:
        raise ValueError(f"Unsupported grid: {grid!r} (expected 'classroom' or 'bonus')")

    languages = _load_languages(texts_dir)
    specs: list[LoopSpec] = []
    seen: set[str] = set()
    for text_id in texts:
        text_path = texts_dir / f"{text_id}.txt"
        if not text_path.is_file():
            raise FileNotFoundError(f"Missing experimental text file: {text_path}")
        lang = languages.get(text_id, "English")
        route = HE_ROUTE if lang == "Hebrew" else EN_ROUTE
        for noise_type, level in conditions:
            for seed in seeds:
                spec = LoopSpec(
                    grid=grid,
                    version=version,
                    text=text_id,
                    language=lang,
                    route=route,
                    noise=noise_type,
                    level=level,
                    seed=seed,
                )
                if spec.key in seen:
                    raise ValueError(f"Duplicate experimental key detected: {spec.key}")
                seen.add(spec.key)
                specs.append(spec)

    if len(specs) != expected_len:
        raise RuntimeError(f"Grid {grid!r} produced {len(specs)} loops (expected {expected_len})")
    return specs


def filter_specs(
    specs: list[LoopSpec],
    text: str | None = None,
    noise_type: str | None = None,
    level: float | None = None,
    seed: int | None = None,
) -> list[LoopSpec]:
    """Optionally filter a generated grid for targeted integration tests."""
    out = specs
    if text is not None:
        out = [s for s in out if s.text == text]
    if noise_type is not None:
        out = [s for s in out if s.noise == noise_type]
    if level is not None:
        out = [s for s in out if abs(s.level - level) < 1e-9]
    if seed is not None:
        out = [s for s in out if s.seed == seed]
    return out
