"""Text utilities: Korean-aware tokenising, modifiers, token estimates, stable picks.

The agents must be deterministic: the same photo + memo must always produce the
same report. Every "creative" choice therefore comes from ``stable_seed`` rather
than from randomness.
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from typing import Iterable, Sequence, TypeVar

from src.knowledge.lexicon import (
    ALL_MODIFIER_GROUPS,
    EN_STOPWORDS,
    KO_STOPWORDS,
    Modifier,
)

T = TypeVar("T")

_HANGUL = re.compile(r"[가-힣]")
_TOKEN_SPLIT = re.compile(r"[^0-9A-Za-z가-힣]+")
_JOSA = (
    "에서는", "에게서", "이라고", "라는", "이라는", "에서", "으로", "에게", "한테", "부터",
    "까지", "처럼", "보다", "만큼", "마다", "조차", "마저", "밖에", "이랑", "하고", "거나",
    "이나", "은", "는", "이", "가", "을", "를", "의", "에", "도", "만", "과", "와", "로",
    "들", "께",
)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize(text: str) -> str:
    """NFKC + whitespace/control cleanup; safe for display and JSON."""
    cleaned = _CONTROL.sub("", unicodedata.normalize("NFKC", text or ""))
    cleaned = re.sub(r"[ \t\u00a0]+", " ", cleaned)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def detect_language(text: str) -> str:
    hangul = len(_HANGUL.findall(text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if hangul and hangul >= latin * 0.5:
        return "ko" if latin < hangul else "mixed"
    if latin:
        return "en"
    return "mixed"


def _strip_josa(token: str) -> str:
    for suffix in _JOSA:
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            return token[: -len(suffix)]
    return token


def tokens(text: str) -> list[str]:
    raw = [t for t in _TOKEN_SPLIT.split(text) if t]
    out: list[str] = []
    for token in raw:
        lowered = token.lower()
        if lowered in KO_STOPWORDS or lowered in EN_STOPWORDS:
            continue
        if len(lowered) < 2 or lowered.isdigit():
            continue
        out.append(_strip_josa(lowered))
    return out


def keyword_candidates(text: str, limit: int = 8) -> list[str]:
    """Unique content tokens, longest-first (long Korean compounds are specific)."""
    seen: dict[str, int] = {}
    for token in tokens(text):
        if token in KO_STOPWORDS or token in EN_STOPWORDS or len(token) < 2:
            continue
        seen[token] = seen.get(token, 0) + 1
    ranked = sorted(seen.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return [token for token, _ in ranked[:limit]]


def detect_modifiers(text: str) -> dict[str, list[Modifier]]:
    found: dict[str, list[Modifier]] = {}
    for group, modifiers in ALL_MODIFIER_GROUPS.items():
        hits = [m for m in modifiers if any(signal in text for signal in m.signals)]
        if hits:
            found[group] = hits[:2]
    return found


def pick_modifier(text: str, group: str) -> Modifier | None:
    hits = detect_modifiers(text).get(group) or []
    return hits[0] if hits else None


def estimate_tokens(text: str) -> int:
    """Rough token estimate (Korean ≈ 1 token / 1.6 chars, Latin ≈ 1 / 4)."""
    hangul = len(_HANGUL.findall(text))
    other = max(0, len(text) - hangul)
    return max(1, math.ceil(hangul / 1.6 + other / 4.0))


def stable_seed(*parts: object) -> int:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(str(part).encode("utf-8", "ignore"))
        digest.update(b"|")
    return int.from_bytes(digest.digest()[:8], "big")


def choose(options: Sequence[T], seed: int, salt: str = "") -> T:
    if not options:
        raise ValueError("choose() needs at least one option")
    index = stable_seed(seed, salt) % len(options)
    return options[index]


def choose_many(options: Sequence[T], count: int, seed: int, salt: str = "") -> list[T]:
    """Deterministic, order-preserving subset of ``options``."""
    if count >= len(options):
        return list(options)
    scored = sorted(options, key=lambda item: stable_seed(seed, salt, item), reverse=True)
    chosen = scored[:count]
    return [item for item in options if item in chosen]


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def round_half(value: float) -> float:
    return round(value * 2) / 2


def dedupe(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def clip(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


def sentence_case(text: str) -> str:
    text = text.strip()
    return text[:1].upper() + text[1:] if text else text
