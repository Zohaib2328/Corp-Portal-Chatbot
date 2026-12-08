"""Sign-off report: asks the bot about every error code, issue and fee, checks each answer against its source record, and writes a CSV a person can review.
Run: python -m helpbot.verify   (writes docs/verification_report.csv)"""
import csv
from datetime import datetime

from .cases import CaseStore
from .composer import verify
from .conversation import Helpbot, Session
from .runtime import ROOT, build


def main() -> int:
    mgr, _, _ = build()
    bot = Helpbot(mgr.pack, CaseStore(":memory:"))
    rows = []
    for it in bot.index.items:
        if it["kind"] == "doc":
            continue
        q = it["title"].split(" ", 1)[1] if it["kind"] == "error" else it["title"]
        r = bot.handle(Session("CLIENT-A"), q if it["kind"] != "error" else f"{it['id']} {q}", now=datetime(2026, 12, 8, 9, 0))
        shown = [e["id"] for e in r.evidence]
        ok = r.kind == "answer" and it["id"] in shown and not verify(r.quoted, [i for i in bot.index.items if i["id"] in shown])
        rows.append({"kind": it["kind"], "id": it["id"], "source": it["src"], "asked": q, "bot_cited": ",".join(shown), "answer_start": r.text[:120].replace("\n", " "), "verified": ok})
    for it in bot.index.items:                      # the same check for the Roman Urdu text of every error code and issue
        if it.get("rur", {}).get("steps"):
            r = bot.handle(Session("CLIENT-A", language="rur"), (f"{it['id']} {it['rur']['title'].split(' ', 1)[-1]}" if it["kind"] == "error" else it["rur"]["title"]), now=datetime(2026, 12, 8, 9, 0))
            shown = [e["id"] for e in r.evidence]
            ok = r.kind == "answer" and it["id"] in shown and it["rur"]["steps"].split(";")[0].strip() in r.quoted and not verify(r.quoted, [i for i in bot.index.items if i["id"] in shown])
            rows.append({"kind": it["kind"] + "_roman", "id": it["id"], "source": it["src"], "asked": it["rur"]["title"], "bot_cited": ",".join(shown), "answer_start": r.text[:120].replace("\n", " "), "verified": ok})
    path = ROOT / "docs" / "verification_report.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if not r["verified"]]
    print(f"{len(rows) - len(bad)}/{len(rows)} verified against their source records. Report: {path}")
    for r in bad:
        print("NOT VERIFIED:", r["id"], r["source"], "->", r["bot_cited"] or "no answer")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
