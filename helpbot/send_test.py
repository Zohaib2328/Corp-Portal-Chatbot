"""Sends ONE real test ticket (team copy + client copy) to an address you choose, using the SMTP settings in .env.
Run: python -m helpbot.send_test you@example.com
Both emails go to that address only: team addresses in the pack are replaced for this test, and the data pack is not modified."""
import copy
import os
import sys

from .cases import CaseStore
from .conversation import Helpbot, Session
from .runtime import build

NEEDED = ["SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM"]


def main(to: str) -> int:
    missing = [k for k in NEEDED if not os.environ.get(k)]
    if missing:
        print("Not sent. Set these in .env first:", ", ".join(missing))
        return 2
    mgr, _, _ = build()
    pack = copy.deepcopy(mgr.pack)
    pack.config["notifications"] = {"mode": "live"}
    for t in pack.teams.values():
        t["email"], t["webhook_url"], t["escalation_manager"] = to, "", to
    bot = Helpbot(pack, CaseStore(":memory:"))
    s = Session("TEST-CLIENT", email=to)
    bot.handle(s, "TEST ONLY: my batch is stuck in processing BATCH-1002")
    case = bot.handle(s, "please raise a ticket for this")
    c = bot.store.get(case.case_ref, actor="test")      # creating the case already sent the team ticket and the client copy: do not send again
    print(f"{'Sent' if c['notified'] else 'FAILED'} test ticket {c['ref']} to {to}: 2 emails expected (team ticket + client copy)" + ("" if c["notified"] else f" - {c['notify_error']}"))
    return 0 if c["notified"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]) if len(sys.argv) > 1 else print(__doc__) or 2)
