"""Local demo server (stdlib http.server). Binds 127.0.0.1 only."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .audit import AuditLog
from .engine import evaluate

AUDIT = AuditLog()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "beyondtomorrow-guardian",
                             "audit_entries": len(AUDIT.entries)})
        elif self.path == "/audit":
            ok, msg = AUDIT.verify()
            self._send(200, {"valid": ok, "detail": msg, "entries": AUDIT.entries})
        elif self.path == "/":
            self._send(200, {"service": "BeyondTomorrow Guardian",
                             "endpoints": ["GET /health", "POST /evaluate", "GET /audit"],
                             "verdicts": ["ALLOW", "REVIEW", "BLOCK"]})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        if self.path != "/evaluate":
            return self._send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            event = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._send(400, {"error": "invalid JSON"})
        decision = evaluate(event)
        entry = AUDIT.append(event, decision)
        self._send(200, {"decision": decision.to_dict(),
                         "audit_seq": entry["seq"], "audit_hash": entry["hash"]})

    def log_message(self, *args):  # keep demo output clean
        pass


def serve(port: int = 8765) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"BeyondTomorrow Guardian on http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
