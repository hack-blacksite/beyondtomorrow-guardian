# Devpost Submission — BeyondTomorrow Summit Chapter 02

> Ready to paste into Devpost. Do not submit until the GitHub repo is public
> and the demo video is uploaded (see checklist at the bottom).

## Project name
BeyondTomorrow Guardian

## Tagline (≤ 200 chars)
Fail-closed ALLOW / REVIEW / BLOCK decisions for fleet and smart-city events, with a tamper-evident hash-chained audit trail. Python stdlib only — runs anywhere.

## Tracks
- Cybersecurity
- Smart Cities

## Inspiration
Fleets and city infrastructure emit thousands of events a day. Operators cannot
review them all, and one missed event — a disabled camera, an unauthorized gate
opening, a truck leaving its corridor at speed — can become a safety incident.
Afterwards, teams often cannot prove what the system decided or why.

## What it does
BeyondTomorrow Guardian evaluates every fleet/city event (vehicle telemetry,
gate access, camera events, route changes, data exports) and returns:
- a verdict: **ALLOW**, **REVIEW** (human in the loop), or **BLOCK**;
- a transparent 0–100 risk score with plain-language reasons;
- an entry in a SHA-256 hash-chained audit log, so any later tampering with
  past decisions is detected.

It is **fail-closed**: malformed events, unknown types, tamper signals,
unauthorized access, extreme anomalies, and sensitive actions without strong
authentication are blocked by default.

## How we built it
Pure Python 3 standard library — zero dependencies, zero API keys, offline
capable. A deterministic rule engine (`engine.py`), a hash-chained audit log
(`audit.py`), a CLI (`demo | evaluate | serve | verify`) and a local HTTP API
bound to 127.0.0.1. 25 unit/integration tests cover every verdict path, audit
tamper detection, the CLI and the HTTP server.

## Challenges we ran into
Balancing safety with usability: blocking everything is safe but useless.
We solved it with graded risk points and a REVIEW band, so borderline events
(geofence exit + speeding + mid anomaly) go to a human instead of being
silently allowed or hard-blocked.

## Accomplishments that we're proud of
- Deterministic, explainable decisions — same event, same verdict, every time.
- Tamper-evident audit that a judge can verify in one command.
- Runs in 30 seconds on any machine with Python 3: `python3 run.py demo`.

## What we learned
Explainability is a security feature: operators trust a system that shows its
reasons, and auditors trust a log that cannot be quietly rewritten.

## What's next
Signed policy bundles, MQTT/webhook ingest for live telemetry, an operator
review-queue UI, and per-zone policies (port corridor vs. school zone).

## Built with
Python 3 (standard library only), SHA-256 hash chaining, unittest, VS Code.

## Try it out
- GitHub repo: _(paste public repo URL after publishing)_
- Demo video: _(paste video URL after recording — script in VIDEO_SCRIPT.md)_
- Run locally: `python3 run.py demo` · Tests: `python3 -m unittest discover -s tests -v`

## Team
HACK-BLACKSITE (Panama) — solo, 1 member.

---

## Submission checklist (internal — delete before pasting if desired)
- [ ] Register on Devpost for BeyondTomorrow Summit Chapter 02 (account holder, in Chrome)
- [ ] Publish GitHub repo (public) and paste URL above
- [ ] Record + upload demo video (VIDEO_SCRIPT.md), paste URL above
- [ ] Presentation/slides if the form requires them (export README highlights)
- [ ] Submit **by 2027-01-01** (safe early date; listings disagree: Jan 3 17:00 EST vs Jan 10 — do not trust the later date)
- [ ] Verify "Submitted" state + confirmation email before announcing
