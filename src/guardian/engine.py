"""BeyondTomorrow Guardian — fail-closed decision engine.

Evaluates fleet / smart-city events and returns ALLOW, REVIEW or BLOCK
with a transparent risk score and human-readable reasons. Pure stdlib.
No external calls, no hidden state: same event in, same decision out.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from typing import Any

POLICY_VERSION = "1.0.0"
SENSITIVE_ACTIONS = {
    "unlock_vehicle", "disable_camera", "export_data",
    "change_route_critical", "open_gate", "disable_alarm",
}
KNOWN_EVENT_TYPES = {
    "vehicle_telemetry", "gate_access", "camera_event", "route_change",
    "data_export", "device_health", "citizen_report",
}


@dataclass
class Decision:
    event_id: str
    verdict: str  # ALLOW | REVIEW | BLOCK
    risk_score: int
    reasons: list[str] = field(default_factory=list)
    policy_version: str = POLICY_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _num(event: dict, key: str, default: float = 0.0) -> float:
    try:
        return float(event.get(key, default))
    except (TypeError, ValueError):
        return default


def evaluate(event: dict[str, Any]) -> Decision:
    """Fail closed: malformed or unknown input never returns ALLOW."""
    if not isinstance(event, dict) or not event.get("id"):
        return Decision("unknown", "BLOCK", 100,
                        ["Malformed event: missing id — fail closed"])
    event_id = str(event["id"])
    reasons: list[str] = []
    score = 0
    hard_block = False

    etype = str(event.get("type", "unknown"))
    if etype not in KNOWN_EVENT_TYPES:
        score += 40
        reasons.append(f"Unknown event type '{etype}' (+40)")

    action = str(event.get("action", "observe"))
    auth = int(_num(event, "auth_level", 0))
    trust = _num(event, "device_trust", 0)
    anomaly = _num(event, "anomaly_score", 0)
    speed = _num(event, "speed_kmh", 0)
    geofence = str(event.get("geofence_status", "unknown"))

    if event.get("tamper_detected"):
        hard_block = True
        score += 60
        reasons.append("Tamper detected on device (+60, hard block)")
    if event.get("unauthorized_access"):
        hard_block = True
        score += 60
        reasons.append("Unauthorized access attempt (+60, hard block)")
    if action in SENSITIVE_ACTIONS and auth < 2:
        hard_block = True
        score += 55
        reasons.append(
            f"Sensitive action '{action}' with auth_level {auth} < 2 (+55, hard block)")
    if anomaly >= 85:
        hard_block = True
        score += 50
        reasons.append(f"Anomaly score {anomaly:.0f} >= 85 (+50, hard block)")
    elif anomaly >= 50:
        score += 30
        reasons.append(f"Anomaly score {anomaly:.0f} >= 50 (+30)")
    elif anomaly >= 25:
        score += 10
        reasons.append(f"Anomaly score {anomaly:.0f} >= 25 (+10)")

    if speed > 140:
        hard_block = True
        score += 45
        reasons.append(f"Speed {speed:.0f} km/h > 140 (+45, hard block)")
    elif speed > 90:
        score += 25
        reasons.append(f"Speed {speed:.0f} km/h > 90 (+25)")

    if geofence == "outside":
        score += 30
        reasons.append("Asset outside its geofence (+30)")
    elif geofence != "inside":
        score += 15
        reasons.append("Geofence status unknown (+15)")

    if trust < 30:
        score += 30
        reasons.append(f"Device trust {trust:.0f} < 30 (+30)")
    elif trust < 50:
        score += 15
        reasons.append(f"Device trust {trust:.0f} < 50 (+15)")

    if auth == 0 and action != "observe":
        score += 20
        reasons.append("Unauthenticated non-observe action (+20)")

    score = min(score, 100)
    if hard_block or score >= 70:
        verdict = "BLOCK"
    elif score >= 30:
        verdict = "REVIEW"
    else:
        verdict = "ALLOW"
        if not reasons:
            reasons.append("All checks passed: trusted device, inside geofence, low anomaly")
    return Decision(event_id, verdict, score, reasons)


def canonical(event: dict[str, Any], decision: Decision) -> str:
    return json.dumps({"event": event, "decision": decision.to_dict()},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def chain_hash(prev_hash: str, event: dict[str, Any], decision: Decision) -> str:
    payload = prev_hash + canonical(event, decision)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
