import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from guardian.audit import AuditLog          # noqa: E402
from guardian.cli import main as cli_main    # noqa: E402
from guardian.engine import evaluate         # noqa: E402
from guardian.scenarios import SCENARIOS     # noqa: E402
from guardian import server as server_mod    # noqa: E402

BASE = {"id": "t1", "type": "vehicle_telemetry", "action": "observe",
        "speed_kmh": 40, "geofence_status": "inside", "auth_level": 2,
        "device_trust": 90, "anomaly_score": 5}


def ev(**kw):
    return {**BASE, **kw}


class TestEngine(unittest.TestCase):
    def test_normal_event_allows(self):
        d = evaluate(ev())
        self.assertEqual(d.verdict, "ALLOW")
        self.assertLess(d.risk_score, 30)

    def test_missing_id_blocks_fail_closed(self):
        self.assertEqual(evaluate({"type": "vehicle_telemetry"}).verdict, "BLOCK")
        self.assertEqual(evaluate("not-a-dict").verdict, "BLOCK")
        self.assertEqual(evaluate({}).risk_score, 100)

    def test_tamper_blocks(self):
        self.assertEqual(evaluate(ev(tamper_detected=True)).verdict, "BLOCK")

    def test_unauthorized_blocks(self):
        self.assertEqual(evaluate(ev(unauthorized_access=True)).verdict, "BLOCK")

    def test_sensitive_action_low_auth_blocks(self):
        d = evaluate(ev(type="camera_event", action="disable_camera", auth_level=1))
        self.assertEqual(d.verdict, "BLOCK")

    def test_sensitive_action_high_auth_can_allow(self):
        d = evaluate(ev(type="gate_access", action="open_gate", auth_level=3,
                        speed_kmh=0))
        self.assertEqual(d.verdict, "ALLOW")

    def test_extreme_anomaly_blocks(self):
        self.assertEqual(evaluate(ev(anomaly_score=90)).verdict, "BLOCK")

    def test_mid_anomaly_reviews(self):
        self.assertEqual(evaluate(ev(anomaly_score=60)).verdict, "REVIEW")

    def test_outside_geofence_reviews(self):
        d = evaluate(ev(geofence_status="outside", speed_kmh=96, anomaly_score=41))
        self.assertEqual(d.verdict, "REVIEW")

    def test_unknown_geofence_adds_risk(self):
        self.assertGreater(evaluate(ev(geofence_status="unknown")).risk_score,
                           evaluate(ev()).risk_score)

    def test_overspeed_blocks(self):
        self.assertEqual(evaluate(ev(speed_kmh=160)).verdict, "BLOCK")

    def test_speeding_reviews(self):
        self.assertEqual(evaluate(ev(speed_kmh=100, anomaly_score=30)).verdict, "REVIEW")

    def test_low_trust_adds_risk(self):
        self.assertGreaterEqual(evaluate(ev(device_trust=10)).risk_score, 30)

    def test_unknown_type_never_allows_quietly(self):
        d = evaluate(ev(type="mystery"))
        self.assertIn(d.verdict, ("REVIEW", "BLOCK"))
        self.assertTrue(any("Unknown event type" in r for r in d.reasons))

    def test_score_capped_at_100(self):
        d = evaluate(ev(tamper_detected=True, unauthorized_access=True,
                        anomaly_score=100, speed_kmh=200,
                        geofence_status="outside", device_trust=0, auth_level=0,
                        action="export_data"))
        self.assertEqual(d.risk_score, 100)
        self.assertEqual(d.verdict, "BLOCK")

    def test_deterministic(self):
        self.assertEqual(evaluate(ev(anomaly_score=60)).to_dict(),
                         evaluate(ev(anomaly_score=60)).to_dict())

    def test_reasons_always_present(self):
        for event in SCENARIOS + [ev(), {}]:
            self.assertTrue(evaluate(event).reasons)

    def test_demo_scenarios_cover_all_verdicts(self):
        verdicts = [evaluate(e).verdict for e in SCENARIOS]
        self.assertEqual(verdicts, ["ALLOW", "REVIEW", "BLOCK", "BLOCK"])


class TestAudit(unittest.TestCase):
    def test_chain_verifies(self):
        log = AuditLog()
        for e in SCENARIOS:
            log.append(e, evaluate(e))
        ok, _ = log.verify()
        self.assertTrue(ok)
        self.assertEqual(len(log.entries), 4)

    def test_tampered_entry_detected(self):
        log = AuditLog()
        log.append(ev(), evaluate(ev()))
        log.entries[0]["decision"]["verdict"] = "BLOCK"
        ok, msg = log.verify()
        self.assertFalse(ok)
        self.assertIn("tampered", msg)

    def test_broken_link_detected(self):
        log = AuditLog()
        for e in SCENARIOS[:2]:
            log.append(e, evaluate(e))
        log.entries[1]["prev_hash"] = "f" * 64
        self.assertFalse(log.verify()[0])

    def test_file_roundtrip(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            log = AuditLog(path)
            log.append(ev(), evaluate(ev()))
            ok, _ = AuditLog(path).verify()
            self.assertTrue(ok)


class TestCliAndServer(unittest.TestCase):
    def test_cli_demo_exit_zero(self):
        self.assertEqual(cli_main(["demo"]), 0)

    def test_cli_evaluate_examples(self):
        examples = Path(__file__).resolve().parents[1] / "examples" / "events.json"
        self.assertEqual(cli_main(["evaluate", str(examples)]), 0)

    def test_server_health_and_evaluate(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server_mod.Handler)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health") as r:
                self.assertEqual(json.load(r)["status"], "ok")
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/evaluate",
                data=json.dumps(ev()).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as r:
                body = json.load(r)
            self.assertEqual(body["decision"]["verdict"], "ALLOW")
            self.assertEqual(len(body["audit_hash"]), 64)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/audit") as r:
                self.assertTrue(json.load(r)["valid"])
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
