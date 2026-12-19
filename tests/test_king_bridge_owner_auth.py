"""Owner job and operational APIs require verified owner sessions."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.v2._test_helpers import load_module  # noqa: E402
from services.owner_job_tracker import OwnerJobTracker  # noqa: E402


class TestKingBridgeOwnerAuth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="king-bridge-auth-")
        cls.module = load_module(
            ROOT / "services" / "king_bridge" / "app" / "main.py",
            "king_bridge_owner_auth_test",
            env_overrides={
                "KING_BRIDGE_DB": str(Path(cls._tmp.name) / "bridge.db"),
                "INTERNAL_SERVICE_TOKEN": "test-service-token-not-for-production",
            },
        )
        cls.client = TestClient(cls.module.app)
        cls.tracker = OwnerJobTracker(Path(cls._tmp.name) / "owner-jobs.db")

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls._tmp.cleanup()

    def test_owner_and_bridge_data_endpoints_reject_anonymous_requests(self):
        endpoints = [
            ("GET", "/api/v2/owner/jobs"),
            ("GET", "/api/v2/owner/jobs/stats"),
            ("GET", "/api/v2/owner/jobs/example"),
            ("POST", "/api/v2/owner/jobs/example/approval"),
            ("GET", "/api/v2/bridge/jobs"),
            ("GET", "/api/v2/bridge/tree"),
            ("GET", "/api/v2/bridge/models"),
            ("GET", "/api/v2/bridge/pulse"),
        ]
        for method, path in endpoints:
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path, json={"decision": "approve"})
                self.assertEqual(response.status_code, 401)

    def test_the_owner_job_page_itself_opens_in_a_browser(self):
        response = self.client.get("/owner_jobs.html")
        self.assertEqual(response.status_code, 200)
        self.assertIn("king.ownerToken", response.text)

    def test_internal_operations_fail_closed_if_service_token_is_unconfigured(self):
        configured, token = self.module._TOKEN_CONFIGURED, self.module.INTERNAL_TOKEN
        self.module._TOKEN_CONFIGURED = False
        self.module.INTERNAL_TOKEN = ""
        try:
            with self.assertRaises(self.module.HTTPException) as ctx:
                self.module._require_internal(None)
            self.assertEqual(ctx.exception.status_code, 503)
        finally:
            self.module._TOKEN_CONFIGURED, self.module.INTERNAL_TOKEN = configured, token

    def test_non_owner_claims_are_rejected(self):
        with mock.patch.object(
            self.module, "require_claims", return_value={"role": "Resident", "sub": "u1"}
        ):
            with self.assertRaises(self.module.HTTPException) as ctx:
                self.module._require_owner_claims("Bearer resident-token")
        self.assertEqual(ctx.exception.status_code, 403)

    def test_override_requires_reason_and_records_owner_audit_for_one_job(self):
        self.tracker.start_job("override-target", "test", "blocked change", 20)
        self.tracker.start_job("untouched-job", "test", "unrelated", 20)
        with mock.patch.object(self.module, "get_tracker", return_value=self.tracker), mock.patch.object(
            self.module, "_require_owner_claims", return_value={"role": "Owner", "sub": "owner@example.test"}
        ):
            missing_reason = self.client.post(
                "/api/v2/owner/jobs/override-target/approval",
                json={"decision": "override", "reason": "  "},
                headers={"Authorization": "Bearer verified-owner-session"},
            )
            self.assertEqual(missing_reason.status_code, 400)
            response = self.client.post(
                "/api/v2/owner/jobs/override-target/approval",
                json={"decision": "override", "reason": "Reviewed this specific blocker"},
                headers={"Authorization": "Bearer verified-owner-session"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.tracker.get_job("override-target")["status"], "overridden")
        self.assertEqual(self.tracker.get_job("untouched-job")["status"], "running")
        with self.tracker._db() as conn:
            audit = conn.execute(
                "SELECT job_id, approval_type, approved_by, note FROM owner_job_approvals WHERE job_id = ?",
                ("override-target",),
            ).fetchone()
        self.assertEqual(tuple(audit), (
            "override-target", "owner-overridden", "owner@example.test", "Reviewed this specific blocker"
        ))

    def test_missing_job_does_not_create_override_audit(self):
        self.assertFalse(self.tracker.override_job("missing-job", "owner@example.test", "reason"))
        with self.tracker._db() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM owner_job_approvals WHERE job_id = ?", ("missing-job",)
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_private_dashboard_has_no_service_credential(self):
        source = (ROOT / "element_lotus_public" / "owner_jobs.html").read_text(encoding="utf-8")
        self.assertNotIn("dev-internal-token", source)
        self.assertNotIn('"X-Service-Token"', source)
        self.assertIn('"Authorization": "Bearer " + token', source)
        self.assertIn('window.location.origin + "/king-bridge/api/v2"', source)
        self.assertIn('escapeHtml(e.message)', source)


if __name__ == "__main__":
    unittest.main()
