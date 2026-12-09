"""Code-rendered answers. Anything that reaches the user passes validators: no promises about money, no credential requests."""
from __future__ import annotations

import re

PROMISE = re.compile(r"\b((?:i|we)(?: have| will| 'll|'ll| can| shall)? (?:reverse|refund|recall|retry|approve|release|freeze|cancel|reversed|refunded|recalled)\b|"
                     r"your (?:money|payment|funds) (?:will|has|have) (?:be|been) (?:returned|reversed|recovered|refunded)|guarantee)", re.I)
ASKS_SECRET = re.compile(r"\b(share|send|give|tell|enter|provide|type)\b[^.?!]{0,40}\b(otp|pin|password|passcode|token|cvv)\b", re.I)


def violations(text: str) -> list[str]:
    out = []
    if PROMISE.search(text):
        out.append("promises a payment action or outcome")
    if ASKS_SECRET.search(text) and not re.search(r"\b(never|don't|do not|not)\b", text, re.I):
        out.append("asks for a credential")
    return out


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def verify(body: str, used: list[dict]) -> list[str]:
    """Check an answer against the records it claims to quote. Every error code, number and numbered step in the reply must appear in those records."""
    src = norm(" ".join(f"{u['title']} {u['text']} {u['steps']} {u['escalate']} {' '.join(u.get('rur', {}).values())}" for u in used))
    problems = [f"code {c} not in the cited records" for c in set(re.findall(r"\bE\d{3}\b", body, re.I)) if c.lower() not in src]
    for line in body.splitlines():
        m = re.match(r"^\d+\. (.+)$", line)
        if m and norm(m.group(1)) not in src:
            problems.append(f"step not found in source: {m.group(1)[:40]}")
        elif not m:
            problems += [f"number {n} not in the cited records" for n in re.findall(r"\d[\d,.]*\d|\d", line) if n not in src]
    return list(dict.fromkeys(problems))


def render_answer(hits: list[dict], lang: str) -> tuple[str, list[dict]]:
    """Build the answer from the best grounded items; return (text, items used). Steps are quoted from the pack, never invented."""
    if not hits:
        return "", []
    best = hits[0]
    lines, used = [], []
    if best["kind"] in {"issue", "error"}:
        rur = best.get("rur", {}) if lang == "rur" and best.get("rur", {}).get("steps") else {}     # Roman Urdu text if the pack has it, else English
        steps = [s.strip() for s in re.split(r";|\.\s", rur.get("steps") or best["steps"]) if s.strip()]
        lines.append(f"**{rur.get('title') or best['title']}**")
        lines += [f"{n}. {s.rstrip('.')}" for n, s in enumerate(steps, 1)]
        if esc := rur.get("escalate") or best.get("escalate"):
            if lang == "en":
                esc = re.sub(r"^If\s+", "", esc)
                esc = esc[0].lower() + esc[1:] if len(esc) > 1 and esc[1].islower() else esc
                lines.append(f"\nTell me if {esc}")
            else:
                lines.append(f"\n{'Aisa ho to mujhe batayein' if rur else 'ایسا ہو تو مجھے بتائیں'}: {esc}")
    else:
        lines.append(best["text"])
    used.append(best)
    for h in hits[1:2]:
        if h["grounding"] >= max(0.6, best["grounding"] - 0.1) and h["id"] != best["id"] and h["kind"] in {"doc", "limit"}:
            lines.append("\n" + h["text"])
            used.append(h)
    return "\n".join(lines), used
