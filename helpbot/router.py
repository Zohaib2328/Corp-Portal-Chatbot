"""Category + severity + stakes -> team, priority (P1..P4), SLA. Severity (how bad) and priority (how soon) are separate fields."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .datapack.loader import DataPack
from .rules import ORDER, raise_severity, severity_hits

CUTOFF_SENSITIVE = {"failed_disbursement", "pending_batch", "insufficient_funds", "approval_limits", "beneficiary_issue"}
PRIORITY_BY_SCORE = {0: "P4", 1: "P3", 2: "P2", 3: "P1"}


@dataclass
class Route:
    category: str
    severity: str
    priority: str
    team: str
    sla_hours: float
    complaint_class: str
    fast_path: bool
    wording_key: str
    notify_immediately: bool
    reasons: list[str]


def _minutes_to_cutoff(pack: DataPack, now: datetime) -> int | None:
    c = pack.config.get("payroll_cutoff_local")
    if not c:
        return None
    try:
        h, m = (int(x) for x in str(c).split(":"))
    except ValueError:
        return None
    cutoff = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return int((cutoff - now).total_seconds() // 60)


def route(pack: DataPack, text: str, category: str, proposed_severity: str | None = None, *, rows: int | None = None,
          client_tier: str = "standard", now: datetime | None = None) -> Route:
    now = now or datetime.now()
    cat = category if category in pack.routing else "general_question"
    rule = pack.routing[cat]
    severity = rule["default_severity"]
    if proposed_severity in ORDER:
        severity = raise_severity(severity, proposed_severity)   # a model proposal may raise, never lower
    reasons = [f"category={cat}"]
    team, wording, fast, notify = rule["default_team"], "", False, False
    for hit in severity_hits(pack, text):
        before = severity
        severity = raise_severity(severity, hit["severity"])
        if ORDER[hit["severity"]] >= ORDER["critical"] or (not wording and ORDER[hit["severity"]] > ORDER[before]):
            team, wording = hit["route_to"], hit.get("required_wording_key", "")
        notify = notify or hit.get("notify_immediately", "").lower() == "yes"
        reasons.append(f"rule {hit['rule_id']} -> {hit['severity']}")
    fast = severity == "critical"
    score = ORDER[severity]
    big = rows is not None and rows >= int(pack.config.get("stakes", {}).get("large_batch_rows", 500))
    minutes = _minutes_to_cutoff(pack, now)
    near_cutoff = minutes is not None and 0 <= minutes <= int(pack.config.get("stakes", {}).get("cutoff_warning_minutes", 90))
    bumps = [(big, f"large batch ({rows} rows)"), (near_cutoff and cat in CUTOFF_SENSITIVE, f"{minutes} min to payroll cut-off"),
             (client_tier.lower() in {"premium", "strategic"}, f"client tier {client_tier}")]
    for hit, why in bumps:                       # each stake raises urgency (priority) one step, never beyond P1
        if hit:
            score, reasons = min(score + 1, 3), reasons + [why]
    priority = PRIORITY_BY_SCORE[score]
    sla = rule["sla_hours"] * float(pack.config.get("priority_sla_multiplier", {}).get(priority, 1.0))
    return Route(cat, severity, priority, team, round(sla, 2), rule["complaint_class"], fast, wording, notify or fast, reasons)
