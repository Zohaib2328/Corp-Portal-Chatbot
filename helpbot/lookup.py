"""Read-only, tenant-scoped batch status. The real portal API implements the same interface later."""
from __future__ import annotations

from typing import Protocol

from .datapack.loader import DataPack


class PortalLookup(Protocol):
    def batch(self, client_id: str, batch_id: str) -> dict | None: ...


class SimulatedLookup:
    """DEMO DATA ONLY, backed by knowledge_pack/batch_status.csv."""

    def __init__(self, pack: DataPack):
        self.pack = pack

    def batch(self, client_id: str, batch_id: str) -> dict | None:
        for r in self.pack.batches:
            if r["client_id"] == client_id and r["batch_id"].lower() == batch_id.lower():
                return r
        return None   # a batch owned by another client looks exactly like "not found"
