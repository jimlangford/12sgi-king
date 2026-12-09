import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.v2._test_helpers import load_module  # noqa: E402


class TestAiGatewayExecutionBoundary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.module = load_module(
            ROOT / "services" / "ai_gateway" / "app" / "main.py",
            f"ai_gateway_execution_{time.time_ns()}",
            env_overrides={"AI_GATEWAY_DB_PATH": str(Path(self.tmp.name) / "gateway.db")},
        )
        self.module.init_db()
        self.module.require_claims = lambda **kwargs: {
            "sub": "owner-test", "role": "Owner", "tenant_id": "tenant-test",
            "scopes": ["civic:read", "documents:read", "actions:approve", "actions:reject", "audit:read"],
        }
        self.client = TestClient(self.module.app)

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def test_tool_invocation_fails_closed_without_executor(self):
        self.module.TOOL_EXECUTOR_URL = ""
        response = self.client.post(
            "/api/v2/tools/civic.search/invoke", json={"parameters": {"q": "records"}}
        )
        self.assertEqual(response.status_code, 503)
        self.assertIn("executor", response.json()["detail"])

    def test_workboard_create_uses_owner_authenticated_builtin_without_generic_executor(self):
        self.module.TOOL_EXECUTOR_URL = ""
        self.module.WORKBOARD_API_URL = "http://board.test"
        response_body = b'{"ok":true,"id":"wb1797000000000"}'

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1): return response_body if size < 0 else response_body[:size]

        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            response = self.client.post(
                "/api/v2/tools/workboard.create/invoke",
                headers={"Authorization": "Bearer owner-token"},
                json={"parameters": {"lane": "ENGINEERING", "title": "Local AI work item",
                                      "payload": {"body": "Bounded task detail", "kind": "fix"}}},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"]["item"], {
            "id": "wb1797000000000", "title": "Local AI work item", "lane": "ENGINEERING", "status": "open",
        })
        call = urlopen.call_args.args[0]
        self.assertEqual(call.full_url, "http://board.test/api/items")
        self.assertEqual(call.get_header("Authorization"), "Bearer owner-token")
        self.assertEqual(json.loads(call.data), {
            "title": "Local AI work item", "system": "ENGINEERING", "lane": "ENGINEERING",
            "body": "Bounded task detail", "kind": "fix", "origin": "ai-gateway",
        })

    def test_workboard_create_rejects_non_owner_and_unbounded_payload(self):
        self.module.TOOL_EXECUTOR_URL = ""
        self.module.require_claims = lambda **kwargs: {
            "sub": "resident", "role": "Resident", "tenant_id": "tenant-test",
            "scopes": ["workboard:write"],
        }
        with patch.object(self.module.request, "urlopen") as urlopen:
            denied = self.client.post(
                "/api/v2/tools/workboard.create/invoke",
                json={"parameters": {"lane": "ENGINEERING", "title": "Should not write"}},
            )
        self.assertEqual(denied.status_code, 403)
        urlopen.assert_not_called()

        self.module.require_claims = lambda **kwargs: {
            "sub": "owner-test", "role": "Owner", "tenant_id": "tenant-test", "scopes": [],
        }
        malformed = self.client.post(
            "/api/v2/tools/workboard.create/invoke",
            json={"parameters": {"lane": "ENGINEERING", "title": "Bad payload",
                                  "payload": {"verb": "local_selfdev", "selfdev_targets": ["x"]}}},
        )
        self.assertEqual(malformed.status_code, 422)

    def test_workboard_create_forwards_only_bounded_local_selfdev_scope(self):
        self.module.TOOL_EXECUTOR_URL = ""
        self.module.WORKBOARD_API_URL = "http://board.test"
        response_body = b'{"ok":true,"id":"wb1797000000001","verb":"local_selfdev"}'

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1): return response_body if size < 0 else response_body[:size]

        payload = {"body": "Repair only the selected source and run its current test.",
                   "kind": "fix", "verb": "local_selfdev",
                   "selfdev_targets": ["app/workboard/workboard_server.py"],
                   "selfdev_new_files": [], "selfdev_tests": ["tests/test_local_selfdev_intake.py"]}
        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            response = self.client.post(
                "/api/v2/tools/workboard.create/invoke",
                headers={"Authorization": "Bearer owner-token"},
                json={"parameters": {"lane": "ENGINEERING", "title": "Repair local Work Board", "payload": payload}},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"]["item"], {
            "id": "wb1797000000001", "title": "Repair local Work Board", "lane": "ENGINEERING",
            "status": "open", "verb": "local_selfdev",
        })
        sent = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(sent["verb"], "local_selfdev")
        self.assertEqual(sent["selfdev_targets"], payload["selfdev_targets"])
        self.assertEqual(sent["selfdev_new_files"], [])
        self.assertEqual(sent["selfdev_tests"], payload["selfdev_tests"])
        self.assertEqual(urlopen.call_args.args[0].get_header("Authorization"), "Bearer owner-token")

    def test_workboard_create_rejects_unsafe_local_selfdev_scope_before_network(self):
        self.module.TOOL_EXECUTOR_URL = ""
        payload = {"verb": "local_selfdev", "selfdev_targets": ["tools/ops/../outside.py"],
                   "selfdev_new_files": [], "selfdev_tests": ["tests/test_sample.py"]}
        with patch.object(self.module.request, "urlopen") as urlopen:
            response = self.client.post(
                "/api/v2/tools/workboard.create/invoke",
                headers={"Authorization": "Bearer owner-token"},
                json={"parameters": {"lane": "ENGINEERING", "title": "Unsafe repair", "payload": payload}},
            )
        self.assertEqual(response.status_code, 422)
        urlopen.assert_not_called()

    def test_tool_catalog_reports_configuration_without_claiming_target_health(self):
        self.module.TOOL_EXECUTOR_URL = ""
        self.module.CLAUDE_BRIDGE_TOKEN = ""
        response = self.client.get("/api/v2/tools")

        self.assertEqual(response.status_code, 200)
        catalog = {tool["tool_id"]: tool for tool in response.json()["tools"]}
        self.assertEqual(catalog["ops.status"]["execution"]["path"], "gateway_builtin")
        self.assertTrue(catalog["ops.status"]["execution"]["configured"])
        self.assertEqual(catalog["assets.list"]["execution"]["required_role"], "Owner")
        self.assertEqual(catalog["studio.get_project"]["execution"]["required_role"], "Owner")
        self.assertEqual(catalog["workboard.create"]["execution"]["path"], "gateway_builtin")
        self.assertEqual(catalog["workboard.create"]["execution"]["required_role"], "Owner")
        self.assertFalse(catalog["assets.list"]["execution"]["requires_owner_approval"])
        self.assertEqual(catalog["civic.search"]["execution"]["path"], "none")
        self.assertFalse(catalog["civic.search"]["execution"]["configured"])
        self.assertEqual(catalog["civic.search"]["execution"]["readiness_scope"], "gateway_configuration")
        self.assertTrue(catalog["civic.delete_case"]["execution"]["requires_owner_approval"])
        summary = response.json()["execution_summary"]
        self.assertEqual(summary["gateway_builtin"], 10)
        self.assertEqual(summary["trusted_executor"], 0)
        self.assertEqual(summary["fail_closed"], response.json()["total"] - 10)
        self.assertIn("does not verify target-service health", summary["scope"])

    def test_tool_catalog_marks_configured_trusted_executor_as_configuration_only(self):
        self.module.TOOL_EXECUTOR_URL = "http://executor.test"
        self.module.CLAUDE_BRIDGE_TOKEN = "x" * 64
        response = self.client.get("/api/v2/tools", params={"risk_class": "read"})

        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()["total"], 0)
        summary = response.json()["execution_summary"]
        self.assertEqual(summary["gateway_builtin"], 10)
        self.assertEqual(summary["trusted_executor"], response.json()["total"] - 10)
        self.assertTrue(all(tool["execution"]["configured"] for tool in response.json()["tools"]))
        self.assertTrue(all(tool["execution"]["readiness_scope"] == "configuration_only" for tool in response.json()["tools"]))

    def test_dispatch_sends_registry_contract_and_returns_real_executor_result(self):
        self.module.TOOL_EXECUTOR_URL = "http://executor.test"
        response_body = b'{"records":[]}'

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return response_body

        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            result = self.module._dispatch_tool(
                {"tool_id": "civic.search", "endpoint": "/api/v2/civic/search", "http_method": "GET"},
                {"q": "records"}, "Bearer test", actor="owner-test",
            )
        self.assertEqual(result, {"records": []})
        sent = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(sent["endpoint"], "/api/v2/civic/search")
        self.assertEqual(sent["parameters"], {"q": "records"})

    def test_builtin_ops_status_uses_local_health_without_generic_executor(self):
        self.module.TOOL_EXECUTOR_URL = ""
        response_body = json.dumps(
            {
                "status": "ready",
                "timestamp": "2026-11-28T00:00:00Z",
                "services": {
                    "auth": {"ok": True, "reported_status": "ready"},
                    "studio": {"ok": False, "detail": "not configured"},
                },
            }
        ).encode("utf-8")

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return response_body

        with patch.object(self.module.request, "urlopen", return_value=Response()):
            response = self.client.post(
                "/api/v2/tools/ops.status/invoke", json={"parameters": {}}
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()["result"]
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["service_count"], 2)
        self.assertEqual(result["ready_count"], 1)
        self.assertEqual(result["unavailable_services"], ["studio"])

    def test_builtin_document_read_forwards_authenticated_request_to_tenant_guard(self):
        self.module.TOOL_EXECUTOR_URL = ""
        response_body = b'{"id":"doc-1","tenant_id":"tenant-test","status":"generated"}'

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return response_body

        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            response = self.client.post(
                "/api/v2/tools/documents.get/invoke",
                headers={"Authorization": "Bearer owner-token"},
                json={"parameters": {"id": "doc/1"}},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"]["id"], "doc-1")
        call = urlopen.call_args.args[0]
        self.assertEqual(call.full_url, "http://documents:8103/api/v2/documents/doc%2F1")
        self.assertEqual(call.get_header("Authorization"), "Bearer owner-token")

    def test_asset_list_is_owner_only_bounded_and_withholds_local_paths(self):
        response_body = json.dumps({"total": 101, "limit": 2, "offset": 0, "assets": [
            {"key": "asset-1", "name": "shot.png", "ext": "png", "host_path": "C:\\private\\shot.png"},
            {"key": "asset-2", "name": "cover.png", "container_path": "/data/private/cover.png"},
        ]}).encode("utf-8")

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return response_body

        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            result = self.module._call_asset_read("assets.list", {"limit": 1000}, "Owner")
        self.assertEqual(len(result["assets"]), 2)
        self.assertNotIn("host_path", result["assets"][0])
        self.assertNotIn("container_path", result["assets"][1])
        self.assertEqual(result["next_cursor"], "2")
        self.assertIn("limit=100", urlopen.call_args.args[0].full_url)

        with self.assertRaises(self.module.HTTPException) as denied:
            self.module._call_asset_read("assets.list", {}, "Resident")
        self.assertEqual(denied.exception.status_code, 403)

    def test_civic_case_read_forwards_token_to_tenant_scoped_service(self):
        self.module.TOOL_EXECUTOR_URL = ""
        response_body = b'{"id":"case-1","tenant_id":"tenant-test","status":"open"}'

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return response_body

        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            response = self.client.post(
                "/api/v2/tools/civic.get_case/invoke",
                headers={"Authorization": "Bearer tenant-user"},
                json={"parameters": {"id": "case/1"}},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"]["id"], "case-1")
        call = urlopen.call_args.args[0]
        self.assertEqual(call.full_url, "http://tenant:8102/api/v2/cases/case%2F1")
        self.assertEqual(call.get_header("Authorization"), "Bearer tenant-user")

    def test_studio_project_read_is_owner_only_and_returns_path_free_summary(self):
        response_body = json.dumps({
            "id": "film_12stones", "name": "12 Stones", "kind": "film", "status": "forming",
            "open_job_count": 2, "open_job_ids": ["job-1", "job-2"],
            "project_path": "C:\\private\\12stones", "secret": "not-for-tool-output",
        }).encode("utf-8")

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return response_body

        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            result = self.module._call_studio_project_read(
                "studio.get_project", {"id": "film_12stones"}, "Owner"
            )
        self.assertEqual(result["open_job_count"], 2)
        self.assertNotIn("project_path", result)
        self.assertNotIn("secret", result)
        self.assertEqual(urlopen.call_args.args[0].full_url,
                         "http://host.docker.internal:8108/api/v2/projects/film_12stones")

        with self.assertRaises(self.module.HTTPException) as denied:
            self.module._call_studio_project_read("studio.get_project", {"id": "film_12stones"}, "Partner")
        self.assertEqual(denied.exception.status_code, 403)

    def test_workboard_list_is_owner_only_bounded_and_withholds_card_content(self):
        response_body = json.dumps({"items": [
            {"id": "wb-1", "title": "Repair queue", "status": "open", "lane": "ENGINEERING",
             "body": "private card body", "verification_evidence": "private proof", "receipt": "private receipt"},
            {"id": "wb-2", "title": "Archived work", "status": "archived", "lane": "CIVIC"},
        ]}).encode("utf-8")

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1): return response_body if size < 0 else response_body[:size]

        self.module.TOOL_EXECUTOR_URL = ""
        self.module.WORKBOARD_API_URL = "http://board.test"
        with patch.object(self.module.request, "urlopen", return_value=Response()) as urlopen:
            response = self.client.post(
                "/api/v2/tools/workboard.list/invoke",
                json={"parameters": {"status": "open", "limit": 1000}},
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()["result"]
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["limit"], 100)
        self.assertTrue(result["items"][0]["has_receipt"])
        self.assertNotIn("body", result["items"][0])
        self.assertNotIn("verification_evidence", result["items"][0])
        self.assertEqual(urlopen.call_args.args[0].full_url, "http://board.test/api/items")
        catalog = self.client.get("/api/v2/tools").json()
        tool = next(item for item in catalog["tools"] if item["tool_id"] == "workboard.list")
        self.assertEqual(tool["execution"]["required_role"], "Owner")

        self.module.require_claims = lambda **kwargs: {"sub": "resident", "role": "Resident", "tenant_id": "tenant-test", "scopes": []}
        denied = self.client.post("/api/v2/tools/workboard.list/invoke", json={"parameters": {}})
        self.assertEqual(denied.status_code, 403)

    def test_workboard_get_returns_only_summary_and_unknown_id_is_404(self):
        response_body = json.dumps({"items": [
            {"id": "wb-1", "title": "Repair queue", "status": "open", "body": "do not expose", "secret": "hidden"},
        ]}).encode("utf-8")

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1): return response_body if size < 0 else response_body[:size]

        self.module.TOOL_EXECUTOR_URL = ""
        with patch.object(self.module.request, "urlopen", return_value=Response()):
            response = self.client.post(
                "/api/v2/tools/workboard.get/invoke", json={"parameters": {"id": "wb-1"}}
            )
            missing = self.client.post(
                "/api/v2/tools/workboard.get/invoke", json={"parameters": {"id": "unknown"}}
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"]["item"]["title"], "Repair queue")
        self.assertNotIn("body", response.json()["result"]["item"])
        self.assertNotIn("secret", response.json()["result"]["item"])
        self.assertEqual(missing.status_code, 404)

    def test_builtin_claude_status_does_not_require_generic_executor(self):
        self.module.TOOL_EXECUTOR_URL = ""
        with patch.object(
            self.module, "_call_claude_bridge", return_value={"status": "complete"}
        ) as bridge:
            job_id = "1234567890abcdef1234567890abcdef"
            response = self.client.post(
                "/api/v2/tools/claude_code.status/invoke",
                json={"parameters": {"job_id": job_id}},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"], {"status": "complete"})
        bridge.assert_called_once_with("claude_code.status", {"job_id": job_id})


if __name__ == "__main__":
    unittest.main()
