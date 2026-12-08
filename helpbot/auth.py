"""Signed portal token: the portal tells us who the client is, so the bot never asks users to type credentials."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time


def _b(x: bytes) -> str:
    return base64.urlsafe_b64encode(x).rstrip(b"=").decode()


def sign(payload: dict, secret: str, ttl: int = 3600) -> str:
    body = _b(json.dumps({**payload, "exp": int(time.time()) + ttl}).encode())
    return body + "." + _b(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest())


def verify(token: str, secret: str) -> dict | None:
    try:
        body, sig = token.split(".")
        good = _b(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return None
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        return data if data.get("exp", 0) > time.time() and data.get("client_id") else None
    except Exception:  # noqa: BLE001
        return None
