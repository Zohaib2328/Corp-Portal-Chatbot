"""Masks identifiers and secret-like input BEFORE any model call, and in logs. Raw values only go to the case database."""
from __future__ import annotations

import re

PATTERNS = [
    ("CNIC", re.compile(r"\b\d{5}-?\d{7}-?\d\b")),
    ("IBAN", re.compile(r"\bPK\d{2}[A-Z]{4}\d{16}\b", re.I)),
    ("MSISDN", re.compile(r"(?<!\d)(?:\+?92|0)3\d{2}[- ]?\d{7}(?!\d)")),
    ("ACCOUNT", re.compile(r"(?<![\w-])\d{10,20}(?!\w)")),
    ("CARD", re.compile(r"(?<![\d-])(?:\d{4}[ -]){3}\d{1,7}(?!\d)")),
]
# something that looks like the user is handing us a credential
# A credential is a keyword followed by a value. To avoid destroying real complaints ("our token was stolen", "password reset"),
# the value must contain a digit or symbol, or follow an explicit "=" or ":".
_VAL = r"(?=[\w@#$!%*&-]*[\d@#$!%*&])[\w@#$!%*&-]{3,}"
SECRET = re.compile(rf"\b(otp|pin|password|passcode|token|cvv)\b\s*(?:(?:is|=|:|-)\s*{_VAL}|{_VAL}|[=:]\s*[\w@#$!%*&-]{{3,}})", re.I)
SECRET_UR = re.compile(r"(پن|او ٹی پی|پاس ورڈ|ٹوکن)\s*(?:ہے|:|=)?\s*\d{3,}")


def mask(text: str) -> tuple[str, list[str]]:
    """Return (masked_text, kinds_found). Batch IDs are left readable: they are references, not personal data."""
    kinds: list[str] = []
    out = text
    if SECRET.search(out) or SECRET_UR.search(out):
        kinds.append("SECRET")
        out = SECRET_UR.sub("[REMOVED-SECRET]", SECRET.sub("[REMOVED-SECRET]", out))
    for name, pat in PATTERNS:
        if pat.search(out):
            kinds.append(name)
            out = pat.sub(f"[{name}]", out)
    return out, kinds
