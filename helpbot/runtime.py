from __future__ import annotations

import os
from pathlib import Path

from .cases import CaseStore
from .conversation import Helpbot
from .datapack.loader import PackManager
from .llm import get_model

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path = ROOT / ".env") -> None:
    """Read KEY=value lines from .env into the environment (real environment variables win). The file is git-ignored and never leaves your machine."""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip() and not k.lstrip().startswith("#"):
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


load_env()


def build(pack_dir: str | None = None, db: str | None = None):
    mgr = PackManager(pack_dir or os.getenv("HELPBOT_PACK", ROOT / "knowledge_pack"), ROOT / "data" / "snapshots")
    store = CaseStore(db or os.getenv("HELPBOT_DB", ROOT / "data" / "cases.db"))
    bot = Helpbot(mgr.pack, store, get_model(mgr.pack.config))
    return mgr, store, bot


def reload_if_changed(mgr: PackManager, bot: Helpbot) -> tuple[bool, list[str]]:
    changed, problems = mgr.reload()
    if changed:
        bot.set_pack(mgr.pack)
    return changed, problems
