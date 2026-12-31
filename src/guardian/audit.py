"""Hash-chained audit log: every decision is tamper-evident."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import Decision, chain_hash

GENESIS = "0" * 64


class AuditLog:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self.entries: list[dict[str, Any]] = []
        if self.path and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self.entries.append(json.loads(line))

    @property
    def head(self) -> str:
        return self.entries[-1]["hash"] if self.entries else GENESIS

    def append(self, event: dict[str, Any], decision: Decision) -> dict[str, Any]:
        prev = self.head
        entry = {
            "seq": len(self.entries) + 1,
            "prev_hash": prev,
            "event": event,
            "decision": decision.to_dict(),
            "hash": chain_hash(prev, event, decision),
        }
        self.entries.append(entry)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def verify(self) -> tuple[bool, str]:
        prev = GENESIS
        for i, entry in enumerate(self.entries, 1):
            if entry.get("prev_hash") != prev:
                return False, f"Entry {i}: prev_hash mismatch (chain broken)"
            decision = Decision(**entry["decision"])
            expected = chain_hash(prev, entry["event"], decision)
            if entry.get("hash") != expected:
                return False, f"Entry {i}: hash mismatch (tampered)"
            prev = entry["hash"]
        return True, f"OK: {len(self.entries)} entries, head={prev[:16]}..."
