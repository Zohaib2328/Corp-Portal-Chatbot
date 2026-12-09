"""SQLite case store: cases, events (audit trail) and notification attempts. Raw identifiers live here only."""
from __future__ import annotations

import functools
import json
import threading
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases(
  ref TEXT PRIMARY KEY, client_id TEXT, user_id TEXT, created_at TEXT, category TEXT, severity TEXT, priority TEXT,
  team TEXT, sla_hours REAL, complaint_class TEXT, status TEXT, language TEXT, summary TEXT, transcript TEXT,
  tried TEXT, batch_id TEXT, notified INTEGER DEFAULT 0, notify_error TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT, ts TEXT, actor TEXT, event TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, client_id TEXT, ts TEXT, value TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, client_id TEXT, question TEXT, answer TEXT, evidence TEXT, pack TEXT);
CREATE TABLE IF NOT EXISTS gaps(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, language TEXT, question TEXT, category TEXT);
"""
STATUSES = ["new", "acknowledged", "in_progress", "waiting_on_client", "resolved", "closed"]


def _locked(fn):
    """One lock for the shared SQLite connection: web servers call the store from many threads at once."""
    @functools.wraps(fn)
    def wrap(self, *a, **k):
        with self.lock:
            return fn(self, *a, **k)
    return wrap


class CaseStore:
    def __init__(self, path: str | Path = "data/cases.db"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    @_locked
    def _ref(self) -> str:
        year = time.strftime("%Y")
        n = (self.db.execute("SELECT MAX(CAST(SUBSTR(ref, 9) AS INTEGER)) FROM cases WHERE ref LIKE ?", (f"HB-{year}-%",)).fetchone()[0] or 0) + 1
        return f"HB-{year}-{n:06d}"

    @_locked
    def event(self, ref: str, actor: str, event: str, detail: str = "") -> None:
        self.db.execute("INSERT INTO events(ref,ts,actor,event,detail) VALUES(?,?,?,?,?)", (ref, time.strftime("%Y-%m-%d %H:%M:%S"), actor, event, detail))
        self.db.commit()

    @_locked
    def create(self, *, client_id: str, user_id: str, route, language: str, summary: str, transcript: list[dict], tried: list[str], batch_id: str = "") -> str:
        ref = self._ref()
        self.db.execute("INSERT INTO cases(ref,client_id,user_id,created_at,category,severity,priority,team,sla_hours,complaint_class,status,language,summary,transcript,tried,batch_id)"
                        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (ref, client_id, user_id, time.strftime("%Y-%m-%d %H:%M:%S"), route.category, route.severity, route.priority, route.team, route.sla_hours,
                         route.complaint_class, "new", language, summary, json.dumps(transcript, ensure_ascii=False), json.dumps(tried), batch_id))
        self.db.commit()
        self.event(ref, "bot", "created", f"{route.category}/{route.severity}/{route.priority} -> {route.team}")
        return ref

    @_locked
    def get(self, ref: str, client_id: str | None = None, actor: str = "system") -> dict | None:
        """Tenant-scoped: a client_id is required for client reads, so one client can never open another's case."""
        q, args = "SELECT * FROM cases WHERE ref=?", [ref]
        if client_id is not None:
            q += " AND client_id=?"
            args.append(client_id)
        row = self.db.execute(q, args).fetchone()
        if row:
            self.event(ref, actor, "viewed")
        return dict(row) if row else None

    @_locked
    def list(self, status: str | None = None) -> list[dict]:
        rows = self.db.execute("SELECT * FROM cases" + (" WHERE status=?" if status else "") + " ORDER BY created_at DESC", ([status] if status else [])).fetchall()
        return [dict(r) for r in rows]

    @_locked
    def set_status(self, ref: str, status: str, actor: str) -> None:
        if status not in STATUSES:
            raise ValueError(status)
        self.db.execute("UPDATE cases SET status=? WHERE ref=?", (status, ref))
        self.db.commit()
        self.event(ref, actor, "status", status)

    @_locked
    def mark_notified(self, ref: str, ok: bool, info: str = "") -> None:
        self.db.execute("UPDATE cases SET notified=?, notify_error=? WHERE ref=?", (1 if ok else 0, "" if ok else info, ref))
        self.db.commit()
        self.event(ref, "bot", "notified" if ok else "notify_failed", info)

    @_locked
    def events(self, ref: str) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM events WHERE ref=? ORDER BY id", (ref,)).fetchall()]

    @_locked
    def log_answer(self, client_id: str, question: str, answer: str, evidence: list[dict], pack: str) -> None:
        """Audit trail: what was said, which exact records it quoted, and which data version produced it."""
        self.db.execute("INSERT INTO answers(ts,client_id,question,answer,evidence,pack) VALUES(?,?,?,?,?,?)",
                        (time.strftime("%Y-%m-%d %H:%M:%S"), client_id, question, answer, json.dumps(evidence, ensure_ascii=False), pack))
        self.db.commit()

    @_locked
    def add_gap(self, question: str, language: str, category: str) -> None:
        self.db.execute("INSERT INTO gaps(ts,language,question,category) VALUES(?,?,?,?)", (time.strftime("%Y-%m-%d %H:%M:%S"), language, question, category))
        self.db.commit()

    @_locked
    def add_feedback(self, client_id: str, value: str, note: str = "") -> None:
        self.db.execute("INSERT INTO feedback(client_id,ts,value,note) VALUES(?,?,?,?)", (client_id, time.strftime("%Y-%m-%d %H:%M:%S"), value, note))
        self.db.commit()

    @_locked
    def breach_risk(self, now_ts: float | None = None, threshold: float = 0.9) -> list[dict]:
        now_ts = now_ts or time.time()
        out = []
        for c in self.list():
            if c["status"] in {"resolved", "closed"}:
                continue
            age_h = (now_ts - time.mktime(time.strptime(c["created_at"], "%Y-%m-%d %H:%M:%S"))) / 3600
            if c["sla_hours"] and age_h / c["sla_hours"] >= threshold:
                out.append({**c, "sla_used": round(age_h / c["sla_hours"], 2)})
        return out
