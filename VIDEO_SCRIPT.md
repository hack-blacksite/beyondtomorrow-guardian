# Demo Video Script — BeyondTomorrow Guardian (target: 2 minutes)

Record in VS Code on the project folder. Terminal font large. One take is fine.

## 0:00–0:20 — Hook (face or title slide)
> "Every day, fleets and smart cities generate thousands of events. One missed
> event — a disabled camera, an unauthorized gate — can become an incident.
> I'm HACK-BLACKSITE, from Panama, and this is BeyondTomorrow Guardian."

## 0:20–0:50 — The demo (terminal)
Run: `python3 run.py demo`
> "Four real scenarios. A normal delivery: ALLOW, risk zero. A van leaving its
> geofence at speed: REVIEW — a human decides. Someone trying to disable a
> gate camera with no authentication and tamper detected: BLOCK, risk 100.
> And an unknown sensor trying to export data: BLOCK. Fail closed, always."

Point at the reasons under each verdict.
> "Every decision explains itself in plain language."

## 0:50–1:20 — Audit trail (terminal)
Run: `python3 run.py evaluate examples/events.json --audit audit.jsonl`
Then: `python3 run.py verify audit.jsonl`
> "Each decision is sealed into a SHA-256 hash chain. If anyone rewrites
> history, verification fails. Operators, auditors and cities can prove
> exactly what the system decided, and why."

(Optional, if time: edit one character in audit.jsonl, re-run verify, show it fail, undo.)

## 1:20–1:45 — Live API + tests
Run: `python3 run.py serve --port 8765` in one terminal; `curl` the /evaluate
endpoint in another. Then: `python3 -m unittest discover -s tests`
> "Same engine over HTTP for live systems, and 25 tests covering every verdict
> path. Pure Python standard library — no cloud, no keys, runs anywhere,
> even offline at a depot or a port gate."

## 1:45–2:00 — Close
> "BeyondTomorrow Guardian: safer fleets, accountable smart cities.
> Thank you."

## Recording checklist
- [ ] VS Code open on the project, README visible first, then terminal
- [ ] Terminal font ≥ 16, window maximized, notifications off
- [ ] `python3 run.py demo` rehearsed once; audit.jsonl deleted before recording
- [ ] Export MP4, upload (YouTube unlisted or Devpost-accepted host), paste URL in SUBMISSION.md
