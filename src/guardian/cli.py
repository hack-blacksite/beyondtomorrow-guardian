"""CLI: demo | evaluate <file.json> | serve [--port N] | verify <audit.jsonl>"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import AuditLog
from .engine import evaluate
from .scenarios import SCENARIOS

ICON = {"ALLOW": "[ALLOW ]", "REVIEW": "[REVIEW]", "BLOCK": "[BLOCK ]"}


def _show(event: dict, audit: AuditLog) -> dict:
    decision = evaluate(event)
    entry = audit.append(event, decision)
    print(f"{ICON[decision.verdict]} {decision.event_id}  "
          f"risk={decision.risk_score}/100  audit#{entry['seq']} {entry['hash'][:12]}...")
    for reason in decision.reasons:
        print(f"         - {reason}")
    return decision.to_dict()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="guardian",
                                     description="BeyondTomorrow Guardian")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="Run the 4 built-in scenarios")
    p_eval = sub.add_parser("evaluate", help="Evaluate events from a JSON file")
    p_eval.add_argument("file")
    p_eval.add_argument("--audit", default=None, help="Append to this audit .jsonl")
    p_serve = sub.add_parser("serve", help="Local HTTP demo server")
    p_serve.add_argument("--port", type=int, default=8765)
    p_verify = sub.add_parser("verify", help="Verify a hash-chained audit file")
    p_verify.add_argument("file")
    args = parser.parse_args(argv)

    if args.cmd == "demo":
        print("=== BeyondTomorrow Guardian — demo ===")
        audit = AuditLog()
        verdicts = [_show(e, audit)["verdict"] for e in SCENARIOS]
        ok, msg = audit.verify()
        print(f"\nSummary: {verdicts.count('ALLOW')} ALLOW, "
              f"{verdicts.count('REVIEW')} REVIEW, {verdicts.count('BLOCK')} BLOCK")
        print(f"Audit chain: {msg} (valid={ok})")
        return 0 if ok else 1
    if args.cmd == "evaluate":
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        events = data if isinstance(data, list) else [data]
        audit = AuditLog(args.audit)
        for event in events:
            _show(event, audit)
        ok, msg = audit.verify()
        print(f"Audit chain: {msg} (valid={ok})")
        return 0 if ok else 1
    if args.cmd == "serve":
        from .server import serve
        serve(args.port)
        return 0
    if args.cmd == "verify":
        ok, msg = AuditLog(args.file).verify()
        print(msg)
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
