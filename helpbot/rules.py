"""Deterministic triage. Rules can RAISE severity, never lower it; the model only proposes."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from .datapack.loader import DataPack

ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}
BENIGN = {"payment reference": "reference"}   # file-validation wording ("duplicate payment reference", "payment reference do dafa") that would otherwise trip the duplicate-payment rules


def _clean(text: str) -> str:
    low = text.lower()
    for k, v in BENIGN.items():
        low = low.replace(k, v)
    return low


def _same(a: str, b: str) -> bool:
    """Roman Urdu has no standard spelling (nahi/nahin, tankhwah/tankha): longer words match if they are close enough (0.75 similarity)."""
    return a == b or (len(a) >= 4 and len(b) >= 4 and a[0] == b[0] and abs(len(a) - len(b)) <= 2 and SequenceMatcher(None, a, b).ratio() >= 0.75)


def _roman(tokens: list[str], phrases: list[str]) -> int:
    return sum(all(any(_same(t, p) for t in tokens) for p in ph.split()) for ph in phrases)


def _count(text: str, low: str, tokens: list[str], rule: dict, en: str, ur: str, ro: str) -> int:
    return sum(1 for k in rule[en] if k in low) + sum(1 for k in rule[ur] if k in text) + _roman(tokens, rule[ro])


def severity_hits(pack: DataPack, text: str) -> list[dict]:
    low = _clean(text)
    toks = re.findall(r"[a-z]+", low)
    return [r for r in pack.severity_rules if _count(text, low, toks, r, "en", "ur", "ro")]


def category_scores(pack: DataPack, text: str) -> dict[str, int]:
    low = _clean(text) if text.isascii() else text.lower()
    toks = re.findall(r"[a-z]+", low)
    scores = {c: _count(text, low, toks, r, "kw_en", "kw_ur", "kw_ro") for c, r in pack.routing.items()}
    return {c: n for c, n in scores.items() if n}


def raise_severity(current: str, floor: str) -> str:
    return floor if ORDER[floor] > ORDER[current] else current
