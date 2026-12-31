# BeyondTomorrow Guardian

**Fail-closed ALLOW / REVIEW / BLOCK decisions for fleet and smart-city events — with a tamper-evident audit trail.**

Built for the **BeyondTomorrow Summit Chapter 02** hackathon (Cybersecurity / Smart Cities tracks).

## The problem

Fleets and city infrastructure emit thousands of events a day: vehicle telemetry,
gate access, camera events, route changes, data exports. Operators cannot review
all of them, and a single missed event — a disabled camera, an unauthorized gate
opening, a truck leaving its corridor at speed — can become a safety or security
incident. Worse, after an incident, teams often cannot prove *what the system
decided and why*.

## The solution

BeyondTomorrow Guardian is a small, deterministic decision agent that sits in
front of fleet/city operations:

1. **Every event gets a verdict** — `ALLOW`, `REVIEW` (human in the loop), or
   `BLOCK` — plus a transparent 0–100 risk score and plain-language reasons.
2. **Fail closed.** Malformed events, unknown event types, tamper signals,
   unauthorized access, extreme anomaly scores, and sensitive actions
   (disable camera, open gate, export data, unlock vehicle…) without strong
   authentication are blocked by default, never waved through.
3. **Tamper-evident audit.** Each decision is appended to a SHA-256 hash chain.
   Changing any past entry breaks the chain and is detected by `verify`.

No cloud account, no API keys, no third-party packages: **Python 3 standard
library only**, so it runs anywhere — a depot PC, a city edge box, a judge's laptop.

## Quick start (30 seconds)

```bash
python3 run.py demo
```

```
=== BeyondTomorrow Guardian — demo ===
[ALLOW ] evt-001-normal-delivery  risk=0/100   audit#1 ...
[REVIEW] evt-002-geofence-exit    risk=65/100  audit#2 ...
[BLOCK ] evt-003-camera-disable   risk=100/100 audit#3 ...
[BLOCK ] evt-004-unknown-sensor   risk=100/100 audit#4 ...
Summary: 1 ALLOW, 1 REVIEW, 2 BLOCK
Audit chain: OK: 4 entries ... (valid=True)
```

Evaluate your own events (JSON list or single object):

```bash
python3 run.py evaluate examples/events.json --audit audit.jsonl
python3 run.py verify audit.jsonl
```

Run the local HTTP demo (binds `127.0.0.1` only):

```bash
python3 run.py serve --port 8765
curl http://127.0.0.1:8765/health
curl -X POST http://127.0.0.1:8765/evaluate -H 'Content-Type: application/json' \
  -d '{"id":"ex-1","type":"gate_access","action":"open_gate","auth_level":3,
       "device_trust":95,"anomaly_score":4,"geofence_status":"inside","speed_kmh":0}'
curl http://127.0.0.1:8765/audit
```

Run the tests (25 tests, stdlib `unittest`):

```bash
python3 -m unittest discover -s tests -v
```

## How decisions work

| Signal | Effect |
|---|---|
| Tamper detected / unauthorized access | Hard **BLOCK** |
| Sensitive action with `auth_level < 2` | Hard **BLOCK** |
| Anomaly score ≥ 85, or speed > 140 km/h | Hard **BLOCK** |
| Anomaly ≥ 50, outside geofence, speed > 90, low device trust, unknown type | Risk points → **REVIEW** at ≥ 30 |
| Trusted device, inside geofence, low anomaly | **ALLOW** |
| Missing `id` / malformed event | **BLOCK** (fail closed) |

The engine is deterministic: the same event always produces the same verdict,
score and reasons — which is what makes the audit chain meaningful.

## Project structure

```
run.py                  Zero-install entry point
src/guardian/
  engine.py             Decision engine (ALLOW/REVIEW/BLOCK, risk score, reasons)
  audit.py              SHA-256 hash-chained audit log + verification
  scenarios.py          4 built-in demo scenarios
  cli.py                demo | evaluate | serve | verify
  server.py             Local HTTP API (stdlib, 127.0.0.1 only)
tests/test_guardian.py  25 unit/integration tests
examples/events.json    Sample events
SUBMISSION.md           Devpost submission text (ready to paste)
VIDEO_SCRIPT.md         2-minute demo video script
.vscode/                Tasks (Demo/Tests/Serve), launch configs, extensions
```

## Why it matters for smart cities

- **Safety first:** dangerous or unauthorized actions are stopped before they
  execute, not logged after the fact.
- **Accountability:** the hash-chained audit lets operators, auditors and
  citizens' representatives verify that decisions were not rewritten.
- **Deployable today:** stdlib-only Python, offline-capable, auditable code —
  suitable for depots, ports, municipal fleets and critical-infrastructure gates.

## Roadmap

- Signed policy bundles (versioned rules, hot-swap with audit entry)
- MQTT / webhook ingest adapters for live telemetry
- Operator review queue UI for `REVIEW` verdicts
- Per-zone policies (port corridor vs. school zone vs. depot)

## Team

HACK-BLACKSITE — Panama. Solo team (1 of 1–5 allowed).

## License

MIT
