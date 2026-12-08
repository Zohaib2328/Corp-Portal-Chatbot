"""Loads and validates the plug-and-play knowledge pack (a folder of CSV/YAML/Markdown files).

Only a valid pack is activated. The last good pack is kept as a snapshot so a bad edit can be rolled back.
A SQL-backed source would be a second class with the same `load()` contract.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REQUIRED = {
    "teams.csv": ["team_id", "name", "email"],
    "routing_rules.csv": ["category", "default_team", "default_severity", "sla_hours"],
    "severity_rules.csv": ["rule_id", "severity", "route_to"],
    "issue_catalog.csv": ["issue_id", "title", "category", "steps"],
    "error_codes.csv": ["code", "meaning", "fix_steps"],
    "limits_fees.csv": ["item", "value"],
}
SEVERITIES = {"low", "medium", "high", "critical"}


class PackError(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass
class DataPack:
    root: Path
    config: dict
    teams: dict[str, dict]
    routing: dict[str, dict]
    severity_rules: list[dict]
    issues: list[dict]
    error_codes: dict[str, dict]
    limits: list[dict]
    batches: list[dict]
    documents: list[dict]
    synonyms: dict[str, list[str]] = field(default_factory=dict)
    fingerprint: str = ""
    warnings: list[str] = field(default_factory=list)

    def team_name(self, team_id: str) -> str:
        return self.teams.get(team_id, {}).get("name", team_id)


def _rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def _split(value: str) -> list[str]:
    return [p.strip().lower() for p in (value or "").split("|") if p.strip()]


def _doc(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    meta: dict = {}
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, flags=re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        text = m.group(2)
    return {"doc_id": str(meta.get("doc_id", path.stem)), "title": str(meta.get("title", path.stem)), "team": str(meta.get("team", "")),
            "audience": str(meta.get("audience", "client")), "language": str(meta.get("language", "en")), "version": str(meta.get("version", "1")),
            "text": text.strip(), "path": path.name}


def fingerprint(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def load_pack(root: str | Path) -> DataPack:
    root = Path(root)
    problems: list[str] = []
    warnings: list[str] = []
    tables: dict[str, list[dict]] = {}
    for name, cols in REQUIRED.items():
        p = root / name
        if not p.exists():
            problems.append(f"{name}: file is missing")
            continue
        rows = _rows(p)
        tables[name] = rows
        if not rows:
            problems.append(f"{name}: has no rows")
            continue
        for c in cols:
            if c not in rows[0]:
                problems.append(f"{name}: missing column '{c}'")
    cfg_path = root / "config.yaml"
    config = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else None
    if not isinstance(config, dict):
        problems.append("config.yaml: missing or not a mapping")
        config = {}
    if problems:
        raise PackError(problems)

    def unique(name: str, key: str) -> None:
        seen = set()
        for r in tables[name]:
            if r[key] in seen:
                problems.append(f"{name}: duplicate {key} '{r[key]}'")
            seen.add(r[key])

    unique("teams.csv", "team_id")
    unique("routing_rules.csv", "category")
    unique("severity_rules.csv", "rule_id")
    unique("issue_catalog.csv", "issue_id")
    unique("error_codes.csv", "code")
    teams = {r["team_id"]: r for r in tables["teams.csv"]}
    for t in teams.values():
        if "@" not in t.get("email", "") and not t.get("webhook_url"):
            problems.append(f"teams.csv: team {t['team_id']} has no email or webhook")
        bt = t.get("backup_team", "")
        if bt and bt not in teams:
            problems.append(f"teams.csv: team {t['team_id']} backup_team '{bt}' is unknown")
    routing = {}
    for r in tables["routing_rules.csv"]:
        if r["default_team"] not in teams:
            problems.append(f"routing_rules.csv: category {r['category']} routes to unknown team '{r['default_team']}'")
        if r["default_severity"] not in SEVERITIES:
            problems.append(f"routing_rules.csv: category {r['category']} has invalid severity '{r['default_severity']}'")
        try:
            r["sla_hours"] = float(r["sla_hours"])
            r["min_grounding"] = float(r.get("min_grounding") or 0.3)
            r["auto_handoff_after"] = int(r.get("auto_handoff_after") or 2)
        except ValueError:
            problems.append(f"routing_rules.csv: category {r['category']} has a non-numeric sla_hours/min_grounding/auto_handoff_after")
        r["kw_en"], r["kw_ur"], r["kw_ro"] = _split(r.get("keywords_en", "")), [k.strip() for k in (r.get("keywords_ur") or "").split("|") if k.strip()], _split(r.get("keywords_roman", ""))
        routing[r["category"]] = r
    if "general_question" not in routing:
        problems.append("routing_rules.csv: a 'general_question' category is required as the fallback")
    sev_rules = []
    for r in tables["severity_rules.csv"]:
        if r["route_to"] not in teams:
            problems.append(f"severity_rules.csv: rule {r['rule_id']} routes to unknown team '{r['route_to']}'")
        if r["severity"] not in SEVERITIES:
            problems.append(f"severity_rules.csv: rule {r['rule_id']} has invalid severity '{r['severity']}'")
        if not (r.get("phrases_en") or r.get("phrases_ur") or r.get("phrases_roman")):
            problems.append(f"severity_rules.csv: rule {r['rule_id']} has no phrases")
        r["en"], r["ur"], r["ro"] = _split(r.get("phrases_en", "")), [k.strip() for k in (r.get("phrases_ur") or "").split("|") if k.strip()], _split(r.get("phrases_roman", ""))
        sev_rules.append(r)
    for i in tables["issue_catalog.csv"]:
        if i["category"] not in routing:
            problems.append(f"issue_catalog.csv: {i['issue_id']} uses unknown category '{i['category']}'")
    for l in tables["limits_fees.csv"]:
        eff = l.get("effective_from", "")
        if eff and eff > time.strftime("%Y-%m-%d"):
            warnings.append(f"limits_fees.csv: '{l['item']}' is not effective until {eff}")
    docs = []
    for sub in ("faq", "policies"):
        for p in sorted((root / sub).glob("*")) if (root / sub).exists() else []:
            if p.suffix.lower() in {".md", ".txt"}:
                d = _doc(p)
                d["path"] = f"{sub}/{p.name}"
                if d["team"] and d["team"] not in teams:
                    problems.append(f"{sub}/{p.name}: team '{d['team']}' is unknown")
                docs.append(d)
    if problems:
        raise PackError(problems)
    batches = _rows(root / "batch_status.csv") if (root / "batch_status.csv").exists() else []
    synonyms = {}
    if (root / "synonyms.csv").exists():
        for r in _rows(root / "synonyms.csv"):
            if r.get("canonical"):
                synonyms.setdefault(r["canonical"].lower(), []).extend(_split(r.get("variants", "")))
    return DataPack(root, config, teams, routing, sev_rules, tables["issue_catalog.csv"], {r["code"]: r for r in tables["error_codes.csv"]},
                    tables["limits_fees.csv"], batches, docs, synonyms, fingerprint(root), warnings)


class PackManager:
    """Serves the active pack; reload() swaps to a new pack only if it validates, keeping a snapshot for rollback."""

    def __init__(self, root: str | Path, snapshot_dir: str | Path):
        self.root, self.snap = Path(root), Path(snapshot_dir)
        self.snap.mkdir(parents=True, exist_ok=True)
        self.pack = load_pack(self.root)
        self.last_error: list[str] = []
        self.log_path = self.snap / "changes.jsonl"
        self._snapshot()

    def _snapshot(self) -> None:
        dest = self.snap / self.pack.fingerprint
        if not dest.exists():
            shutil.copytree(self.root, dest)

    def _log(self, event: str, detail: str = "") -> None:
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "event": event, "fingerprint": self.pack.fingerprint, "detail": detail}) + "\n")

    def reload(self) -> tuple[bool, list[str]]:
        """Return (changed, problems). A broken edit is rejected and the old pack keeps serving."""
        if fingerprint(self.root) == self.pack.fingerprint:
            return False, []
        try:
            new = load_pack(self.root)
        except PackError as e:
            self.last_error = e.problems
            self._log("rejected", "; ".join(e.problems))
            return False, e.problems
        self.pack, self.last_error = new, []
        self._snapshot()
        self._log("activated")
        return True, []

    def snapshots(self) -> list[str]:
        return sorted(p.name for p in self.snap.iterdir() if p.is_dir())

    def rollback(self, fingerprint_id: str) -> None:
        src = self.snap / fingerprint_id
        if not src.exists():
            raise PackError([f"snapshot {fingerprint_id} not found"])
        for p in list(self.root.iterdir()):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        for p in src.iterdir():
            shutil.copytree(p, self.root / p.name) if p.is_dir() else shutil.copy2(p, self.root / p.name)
        self.pack = load_pack(self.root)
        self._log("rolled_back", fingerprint_id)

    def health(self) -> dict:
        p = self.pack
        return {"fingerprint": p.fingerprint, "teams": len(p.teams), "categories": len(p.routing), "severity_rules": len(p.severity_rules),
                "issues": len(p.issues), "error_codes": len(p.error_codes), "documents": len(p.documents), "warnings": p.warnings,
                "last_rejected_edit": self.last_error}
