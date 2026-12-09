"""Plain-language retrieval over issues, error codes, limits and documents. No external search library: the pack is small,
so each item's words are precomputed once and a search is a few set operations (well under a millisecond per message)."""
from __future__ import annotations

import difflib
import math
import re
from collections import Counter

from .datapack.loader import DataPack

STOP = set("a an the is are was were be been am i me my we our you your it its this that these those of in on at to for from by with and or but not no do does did "
           "what which who whom how when where why can could should would will shall may might if then so as about into than too very just also any all some there here have has had "
           "mera meri mere hai hain nahi nahin nhi ja jaa rahi raha rahe ho hota hoti kar karo diya kiya hum aap masla mushkil ho gaya gayi hua ka ki ke ko mein se kya aur bhi abhi please tell show give get need want help problem problems issue issues error errors working work wrong trouble question hello hi morning salam sir kindly advise thanks thank affecting yesterday anyway asking wondering کو کا کی کے میں سے اور نہیں ہے ہیں ہو پر یہ وہ ایک کر".split())
CODE = re.compile(r"\bE\d{3}\b", re.I)
EXTRA = " freeze reverse refund recall release cancel retry speak talk someone anyone representative connect there their these about month months statement statements create ticket case complaint person agent human fraud unauthorised unauthorized hacked stolen wrong money pages page checker maker completes payouts payout payments salary salaries employees employee batch upload file portal login reconcile reconciling approve approver transaction history beneficiary wallet duplicate balance funding limit".lower()


def stem(t: str) -> str:
    if not t.isascii():
        return t
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            t = t[: -len(suf)]
            break
    return t[:6]     # crude: approves/approval/approver -> approv, matching -> match


def words(s: str) -> set[str]:
    return {stem(t) for t in re.findall(r"[\w؀-ۿ]+", s.lower()) if t not in STOP and len(t) > 1}


class Index:
    def __init__(self, pack: DataPack):
        items = []
        for i in pack.issues:
            items.append({"id": i["issue_id"], "src": f"issue_catalog.csv, {i['issue_id']}", "kind": "issue", "title": i["title"], "lang": "en", "steps": i["steps"], "escalate": i.get("when_to_escalate", ""),
                          "text": f"{i['title']}. {i['symptoms']}. {i['steps']}. {i.get('title_roman', '')}", "phrases": [i["title"]] + [x for x in i["symptoms"].split(";") if x.strip()],
                          "rur": {"title": i.get("title_roman", ""), "steps": i.get("steps_roman", ""), "escalate": i.get("escalate_roman", "")}})
        for c in pack.error_codes.values():
            say = [x for x in c.get("user_symptoms", "").split("|") if x]
            items.append({"id": c["code"], "src": f"error_codes.csv, {c['code']}", "kind": "error", "title": f"{c['code']} {c['meaning']}", "lang": "en", "steps": c["fix_steps"], "escalate": c.get("escalate_if", ""),
                          "text": f"{c['code']} {c['meaning']}. {c['cause']}. {' '.join(say)}. {c['fix_steps']}. {c.get('meaning_roman', '')}", "phrases": [c["meaning"]] + say,
                          "rur": {"title": f"{c['code']} {c.get('meaning_roman', '')}", "steps": c.get("fix_steps_roman", ""), "escalate": c.get("escalate_roman", "")}})
        for l in pack.limits:
            items.append({"id": "LIM-" + l["item"][:12], "src": f"limits_fees.csv, {l['item']}", "kind": "limit", "title": l["item"], "lang": "en", "steps": "", "escalate": "", "phrases": [],
                          "text": f"{l['item']}: {l['value']} (effective {l.get('effective_from', '')}, {l.get('applies_to', '')})"})
        for d in pack.documents:
            items += [{"id": d["doc_id"], "src": f"{d['path']}, version {d['version']}, paragraph {n}", "kind": "doc", "title": d["title"], "lang": d["language"], "steps": "", "escalate": "", "phrases": [], "text": p.strip()}
                      for n, p in enumerate((x for x in d["text"].split("\n\n") if x.strip()), 1)]
        for it in items:
            it["words"] = words(it["text"])
            it["pwords"] = [w for w in (words(p) for p in it["phrases"]) if len(w) >= 2]
            it["names"] = {it["title"].lower(), it["title"].split(" ", 1)[-1].lower()} | ({it["rur"]["title"].lower(), it["rur"]["title"].split(" ", 1)[-1].lower()} if it.get("rur", {}).get("title") else set())
        df = Counter(w for it in items for w in it["words"])
        self.idf = {w: math.log(1 + len(items) / n) for w, n in df.items()}
        self.items = items
        self.syn = {v: canon for canon, vs in pack.synonyms.items() for v in vs}
        raw = set(re.findall(r"[a-z]{4,}", " ".join(it["text"] for it in items).lower() + " " + " ".join(list(self.syn) + list(pack.synonyms)).lower() + " " + " ".join("|".join(r["phrases_en"] for r in pack.severity_rules) + "|" + "|".join(c["keywords_en"] for c in pack.routing.values()) for _ in (0,)).lower() + EXTRA))
        self.vocab, self.by_first = raw, {}
        raw |= {w for w in STOP if w.isascii() and len(w) >= 4}
        for w in raw:
            self.by_first.setdefault(w[0], []).append(w)

    def fix(self, text: str) -> str:
        """Repair typos in English words ("statemnet" -> statement) by matching against the pack's own vocabulary; digits, ids and known words are left alone."""
        def one(m):
            w = m.group(0)
            lw = w.lower()
            if len(lw) < 5 or lw in self.vocab or lw in STOP:
                return w
            near = difflib.get_close_matches(lw, self.by_first.get(lw[0], ()), n=1, cutoff=0.78)
            ok = near and not near[0].startswith(lw) and not lw.startswith(near[0]) and abs(len(near[0]) - len(lw)) <= 2 and (sorted(near[0]) == sorted(lw) or difflib.SequenceMatcher(None, near[0], lw).ratio() >= 0.84)
            return near[0] if ok else w
        return re.sub(r"[A-Za-z]+(?![\w-]*\d)", one, text)

    def expand(self, query: str) -> str:
        """Add the canonical word for each synonym used ("wages" -> salary) so everyday wording matches the pack."""
        low = query.lower()
        extra = dict.fromkeys(c for v, c in self.syn.items() if re.search(rf"(?<!\w){re.escape(v)}(?!\w)", low))
        return f"{query} {' '.join(extra)}" if extra else query

    def best(self, query: str, language: str = "en", k: int = 3) -> list[dict]:
        out = self.search(query, language, k)
        if len(query.split()) > 10:
            for clause in re.split(r"[.;:!?]|, (?:anyway|but|so|and)\b", query):
                if len(clause.split()) >= 3:
                    alt = self.search(clause, language, k)
                    if alt and (not out or alt[0]["grounding"] > out[0]["grounding"]):
                        out = alt
        return out

    def search(self, query: str, language: str = "en", k: int = 3) -> list[dict]:
        language = "en" if language == "rur" else language       # Roman Urdu is matched through synonyms.csv onto the English pack
        q, codes = words(self.expand(query)), {c.lower() for c in CODE.findall(query)}
        out = []
        for it in self.items:
            if it["lang"] != language and not (language == "ur" and it["lang"] == "en"):
                continue
            hit = q & it["words"]
            exact = query.strip().lower() in it["names"]
            if not hit and not exact:
                continue
            g = min(len(hit) / max(len(q), 1) * 1.4, 1.0)
            if len(q) >= 2 and len(hit) < 2:
                g = min(g, 0.35)                                      # one shared word among several is not grounding
            for pw in it["pwords"]:                                    # the client's words are close to a known description
                pc = len(pw & q) / len(pw)
                g = max(g, 0.95 if pc >= 0.99 else 0.5 + 0.4 * pc if pc >= 0.66 else 0)
            if exact or (it["kind"] == "error" and it["id"].lower() in codes):
                g = 1.0
            out.append({**it, "grounding": round(g, 2), "exact": exact, "weight": sum(self.idf.get(w, 0) for w in hit)})
        return sorted(out, key=lambda x: (-x["grounding"], not x["exact"], -x["weight"]))[:k]
