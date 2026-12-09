"""REST API for embedding the Helpbot in the portal. Run: uvicorn helpbot.api:app --port 8000
Env: PORTAL_SIGNING_SECRET (required), HELPBOT_ADMIN_TOKEN (for /admin/*), GOOGLE_API_KEY (optional)."""
from __future__ import annotations

import os
import time

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import auth
from .conversation import Session
from .runtime import build, reload_if_changed

app = FastAPI(title="Corporate Portal Helpbot API")
mgr, store, bot = build()
SESSIONS: dict[str, Session] = {}
STAMPS: dict[str, list[float]] = {}       # per-client request times: rotating session ids must not dodge the rate limit


class ChatIn(BaseModel):
    session_id: str = Field(max_length=100)
    message: str = Field(max_length=5000)


class FeedbackIn(BaseModel):
    value: str
    note: str = ""


def _who(authorization: str | None) -> dict:
    secret = os.getenv("PORTAL_SIGNING_SECRET")
    if not secret:
        raise HTTPException(503, "PORTAL_SIGNING_SECRET is not configured")
    data = auth.verify((authorization or "").removeprefix("Bearer ").strip(), secret)
    if not data:
        raise HTTPException(401, "invalid or expired portal token")
    return data


def _expire() -> None:
    idle = mgr.pack.config.get("limits", {}).get("idle_session_minutes", 20) * 60
    for k in [k for k, s in SESSIONS.items() if time.time() - s.last_active > idle]:
        del SESSIONS[k]


@app.get("/health")
def health():
    return {"status": "ok", "pack": mgr.health()}


@app.post("/chat")
def chat(body: ChatIn, authorization: str | None = Header(None)):
    who = _who(authorization)
    _expire()
    lim = mgr.pack.config.get("limits", {})
    now = time.time()
    hits = STAMPS[who["client_id"]] = [x for x in STAMPS.get(who["client_id"], []) if now - x < 60]
    if len(hits) >= lim.get("client_messages_per_minute", 120):
        raise HTTPException(429, "too many requests for this client, please slow down")
    hits.append(now)
    key = f"{who['client_id']}:{who.get('user_id', '')}:{body.session_id}"   # sessions are keyed by tenant: no cross-client reuse
    mine = [k for k in SESSIONS if k.startswith(who["client_id"] + ":")]
    if key not in SESSIONS and len(mine) >= lim.get("max_sessions_per_client", 200):
        del SESSIONS[min(mine, key=lambda k: SESSIONS[k].last_active)]      # drop the client's oldest idle chat
    s = SESSIONS.setdefault(key, Session(who["client_id"], who.get("user_id", "user"), who.get("tier", "standard"), email=who.get("email", "")))
    r = bot.handle(s, body.message)
    return {"text": r.text, "chips": r.chips, "kind": r.kind, "case_ref": r.case_ref, "sources": r.sources, "evidence": r.evidence, "pack": mgr.pack.fingerprint, "language": s.language,
            "priority": r.route.priority if r.route else None, "team": mgr.pack.team_name(r.route.team) if r.route else None}


@app.get("/case/{ref}")
def case(ref: str, authorization: str | None = Header(None)):
    who = _who(authorization)
    c = store.get(ref, client_id=who["client_id"], actor=f"client:{who.get('user_id', '')}")
    if not c:
        raise HTTPException(404, "case not found")   # same answer for "does not exist" and "belongs to someone else"
    return {k: c[k] for k in ("ref", "status", "category", "priority", "created_at", "sla_hours")} | {"team": mgr.pack.team_name(c["team"])}


@app.post("/feedback")
def feedback(body: FeedbackIn, authorization: str | None = Header(None)):
    who = _who(authorization)
    store.add_feedback(who["client_id"], body.value, body.note[:500])
    return {"ok": True}


@app.post("/admin/reload")
def admin_reload(x_admin_token: str | None = Header(None)):
    expected = os.getenv("HELPBOT_ADMIN_TOKEN")
    if not expected or x_admin_token != expected:
        raise HTTPException(401, "admin token required")
    changed, problems = reload_if_changed(mgr, bot)
    return {"changed": changed, "rejected": problems, "health": mgr.health()}
