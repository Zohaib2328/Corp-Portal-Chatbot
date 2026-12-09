"""Ticket emails. The team always gets the ticket; if the portal gave us the client's email, the client gets a copy as their own record.
dry_run (default) records what WOULD be sent; failures are flagged on the case, never silent."""
from __future__ import annotations

import json
import re
import os
import smtplib
import time
import urllib.request
from email.message import EmailMessage

from .datapack.loader import DataPack


VALID_EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,24}")   # one plain address: no names, lists, quotes or line breaks


def build_message(pack: DataPack, case: dict) -> dict:
    team = pack.teams[case["team"]]
    cc = [team["escalation_manager"]] if case["severity"] == "critical" and team.get("escalation_manager") else []
    body = (f"Case {case['ref']}\nClient: {case['client_id']}  User: {case['user_id']}\nCategory: {case['category']}  Severity: {case['severity']}  "
            f"Priority: {case['priority']}  SLA: {case['sla_hours']}h  Class: {case['complaint_class']}\nBatch: {case.get('batch_id') or '-'}\n\n"
            f"Summary:\n{case['summary']}\n\nOpen the admin queue for the full transcript.")
    return {"to": [team["email"]] if team.get("email") else [], "cc": cc, "webhook": team.get("webhook_url", ""),
            "subject": f"[{case['priority']}] {case['ref']} {case['category']} ({case['severity']}) - {case['client_id']}", "body": body}


def build_client_copy(pack: DataPack, case: dict, email: str) -> dict:
    body = (f"We received your request and opened ticket {case['ref']}.\nTeam: {pack.team_name(case['team'])}\nExpected first response: within {case['sla_hours']:g} hours\n\n"
            f"What we recorded:\n{case['summary']}\n\nQuote {case['ref']} in any follow-up. We will never ask for your PIN, OTP, password or token.")
    return {"to": [email.strip()] if VALID_EMAIL.fullmatch(email.strip()) else [], "cc": [], "webhook": "", "subject": f"Ticket {case['ref']}: we received your request", "body": body}


def _smtp(m: dict) -> None:
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = m["subject"], os.environ["SMTP_FROM"], ", ".join(m["to"])
    if m["cc"]:
        msg["Cc"] = ", ".join(m["cc"])
    msg.set_content(m["body"])
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587")), timeout=15) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)


_SENT: list[float] = []     # timestamps of live sends, for the hourly cap


def _redirect(m: dict, to: str) -> dict:
    return {**m, "to": [to], "cc": [], "webhook": ""}


def send(pack: DataPack, case: dict, client_email: str = "", retries: int = 2) -> tuple[bool, str]:
    msgs = [build_message(pack, case)] + ([build_client_copy(pack, case, client_email)] if VALID_EMAIL.fullmatch(client_email.strip()) else [])
    mode = os.environ.get("HB_NOTIFY_MODE") or pack.config.get("notifications", {}).get("mode", "dry_run")
    test_to = os.environ.get("HB_TEST_TEAM_EMAIL", "").strip()      # test switch (set in secrets, not in the repo): every team email goes to this one address
    if mode == "live" and test_to and VALID_EMAIL.fullmatch(test_to):
        msgs = [_redirect(msgs[0], test_to)] + msgs[1:]
    if mode == "live" and test_to:                                   # public demo: cap real sends so nobody can use it to flood the inbox
        cap = int(os.environ.get("HB_MAX_EMAILS_PER_HOUR", "10"))
        now = time.time()
        _SENT[:] = [t for t in _SENT if now - t < 3600]
        if len(_SENT) + len(msgs) > cap:
            return False, "hourly email cap reached"
        _SENT.extend([now] * len(msgs))
    if mode != "live":
        return True, "dry_run: " + json.dumps([{k: m[k] for k in ("to", "cc", "subject")} for m in msgs], ensure_ascii=False)
    last, pending = "", list(msgs)
    for attempt in range(retries + 1):
        try:
            while pending:                      # a message that went out is never sent again on a retry
                m = pending[0]
                if m["webhook"]:
                    urllib.request.urlopen(urllib.request.Request(m["webhook"], data=json.dumps({"text": m["subject"] + "\n" + m["body"]}).encode(),
                                                                  headers={"Content-Type": "application/json"}), timeout=10).read()
                if m["to"]:
                    _smtp(m)
                pending.pop(0)
            return True, "sent"
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
            time.sleep(1 + attempt)
    return False, last
