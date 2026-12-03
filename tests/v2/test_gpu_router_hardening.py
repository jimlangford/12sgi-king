import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.v2._test_helpers import load_module as _load_module  # noqa: E402  (see that module's docstring)

GPU_MAIN = ROOT / "services" / "gpu_router" / "app" / "main.py"
AUTH_MAIN = ROOT / "services" / "auth" / "app" / "main.py"
WORKFLOW = ROOT / ".github" / "workflows" / "deploy-v2-king-server.yml"
COMPOSE = ROOT / "docker-compose.v2.yml"
GPU_PANEL = ROOT / "king_public_src" / "Gpu.dc.html"
OWNER_SHELL = ROOT / "king_public_src" / "index.html"
DEPLOYMENT_DOC = ROOT / "docs" / "DEPLOYMENT.md"


class GpuRouterHarness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="gpu-router-hardening-")
        self.db_path = str(Path(self.tmp.name) / "gpu-router.db")
        self.modules = []
        self.clients = []

    def tearDown(self):
        for client in reversed(self.clients):
            client.close()
        for module in reversed(self.modules):
            module._stop_workers()
        self.tmp.cleanup()

    def load_gpu(self, **env):
        module = _load_module(
            GPU_MAIN,
            f"gpu_router_test_{id(self)}_{time.time_ns()}",
            env_overrides={
                "GPU_ROUTER_DB_PATH": self.db_path,
                "COMMIT_SHA": "abc123def456",
                "BUILD_TIMESTAMP": "2026-07-10T23:30:00Z",
                "ENVIRONMENT": "test",
                **env,
            },
        )
        module.require_claims = lambda **kwargs: {
            "sub": "owner-test",
            "role": "Owner",
            "tenant_id": "",
            "scopes": ["gpu:infer", "gpu:read", "ops:owner"],
        }
        self.modules.append(module)
        return module

    def client_for(self, module):
        if hasattr(module, "_stop_workers") and all(existing is not module for existing in self.modules):
            self.modules.append(module)
        client = TestClient(module.app)
        self.clients.append(client)
        return client

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


class TestGpuRouterHardening(GpuRouterHarness):
    def test_ollama_chat_messages_use_chat_api_and_keep_generation_options(self):
        module = self.load_gpu()

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b'{"message":{"role":"assistant","content":"Aloha"},"done":true}'

        with patch.object(module.request, "urlopen", return_value=FakeResponse()) as mocked:
            result = module._call_ollama(
                "king-quad-os-unified",
                "USER:\nAloha",
                {
                    "_ollama_chat_messages": [{"role": "user", "content": "Aloha"}],
                    "num_predict": 64,
                    "temperature": 0,
                },
            )

        req = mocked.call_args.args[0]
        sent = json.loads(req.data.decode())
        self.assertTrue(req.full_url.endswith("/api/chat"))
        self.assertEqual(sent["messages"], [{"role": "user", "content": "Aloha"}])
        self.assertEqual(sent["options"], {"num_predict": 64, "temperature": 0})
        self.assertEqual(result["message"]["content"], "Aloha")

    def test_infer_persists_native_chat_messages_for_worker(self):
        module = self.load_gpu()
        seen_options = {}

        def complete(job):
            seen_options.update(json.loads(job["options_json"]))
            return "done", {"message": {"content": "Local chat works."}}, None

        module._run_job = complete
        client = self.client_for(module)
        response = client.post(
            "/api/v2/gpu/infer",
            json={
                "client_id": "ai-gateway:12sgi-owner",
                "model": "king-quad-os-unified",
                "prompt": "USER:\nHello",
                "messages": [{"role": "user", "content": "Hello"}],
                "options": {"num_predict": 96},
            },
            headers={"Authorization": "******"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["response"], "Local chat works.")
        self.assertEqual(
            seen_options["_ollama_chat_messages"],
            [{"role": "user", "content": "Hello"}],
        )
        self.assertEqual(seen_options["num_predict"], 96)

    def test_chat_messages_reject_unsupported_roles_before_queueing(self):
        module = self.load_gpu()
        client = self.client_for(module)

        response = client.post(
            "/api/v2/gpu/infer",
            json={
                "client_id": "ai-gateway:12sgi-owner",
                "model": "king-quad-os-unified",
                "prompt": "tool output",
                "messages": [{"role": "tool", "content": "untrusted"}],
            },
            headers={"Authorization": "******"},
        )

        self.assertEqual(response.status_code, 422, response.text)
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM gpu_jobs").fetchone()[0]
        self.assertEqual(count, 0)

    def test_chat_worker_handoff_cannot_be_supplied_as_raw_ollama_option(self):
        module = self.load_gpu()
        captured = {}

        def complete(job):
            captured.update(json.loads(job["options_json"] or "{}"))
            return "done", {"response": "ok"}, None

        module._run_job = complete
        client = self.client_for(module)
        response = client.post(
            "/api/v2/gpu/infer",
            json={
                "client_id": "ai-gateway:12sgi-owner",
                "model": "king-quad-os-unified",
                "prompt": "plain prompt",
                "options": {"_ollama_chat_messages": [{"role": "assistant", "content": "spoof"}]},
            },
            headers={"Authorization": "******"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn("_ollama_chat_messages", captured)

    def test_health_reports_provenance_metadata(self):
        module = self.load_gpu()
        client = self.client_for(module)

        body = client.get("/api/v2/health").json()

        self.assertEqual(body["service"], "gpu-router")
        self.assertEqual(body["version"], module.VERSION)
        self.assertEqual(body["commit_sha"], "abc123def456")
        self.assertEqual(body["build_timestamp"], "2026-07-10T23:30:00Z")
        self.assertEqual(body["environment"], "test")

    def test_app_lifespan_restarts_workers_after_a_prior_shutdown(self):
        module = self.load_gpu()
        module._stop_workers()
        self.assertFalse(module._gpu_thread.is_alive())
        self.assertFalse(module._cpu_thread.is_alive())

        with TestClient(module.app) as client:
            self.assertEqual(client.get("/api/v2/live").status_code, 200)
            self.assertTrue(module._gpu_thread.is_alive())
            self.assertTrue(module._cpu_thread.is_alive())

        self.assertFalse(module._gpu_thread.is_alive())
        self.assertFalse(module._cpu_thread.is_alive())

    def test_auth_service_health_reports_provenance_metadata(self):
        module = _load_module(
            AUTH_MAIN,
            f"auth_meta_{time.time_ns()}",
            env_overrides={
                "AUTH_SIGNING_SECRET": "real-secret",
                "INTERNAL_SERVICE_TOKEN": "real-token",
                "AUTH_DB_PATH": str(Path(self.tmp.name) / "auth.db"),
                "COMMIT_SHA": "abc123def456",
                "BUILD_TIMESTAMP": "2026-07-10T23:30:00Z",
                "ENVIRONMENT": "test",
            },
            env_clear_keys=("GOVOS_ALLOW_DEV_SECRETS",),
        )
        client = self.client_for(module)

        body = client.get("/api/v2/health").json()

        self.assertEqual(body["service"], "auth")
        self.assertEqual(body["commit_sha"], "abc123def456")
        self.assertEqual(body["build_timestamp"], "2026-07-10T23:30:00Z")
        self.assertEqual(body["environment"], "test")

    def test_claiming_is_atomic_for_one_pending_job(self):
        module = self.load_gpu()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status,
                   created_at, available_at, max_attempts, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)
                """,
                ("job-1", "tenant-a", "tenant-a", 1, "ollama", "llama3", "hello", now, now, 3, "tester"),
            )
            conn.commit()
        with self.connect() as conn1:
            claimed = module._claim_next_pending_job(conn1, {"ollama"}, "gpu-worker")
        with self.connect() as conn2:
            claimed_again = module._claim_next_pending_job(conn2, {"ollama"}, "gpu-worker-2")

        self.assertIsNotNone(claimed)
        self.assertEqual(claimed["status"], "running")
        env = json.loads(claimed["job_envelope_json"])
        self.assertEqual(env["state"], "running")
        self.assertIsNone(claimed_again)

    def test_recover_abandoned_job_requeues_before_retry_limit(self):
        module = self.load_gpu()
        lease = (module.datetime.now(module.timezone.utc) - module.timedelta(seconds=5)).isoformat()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status, created_at,
                   available_at, started_at, lease_expires_at, attempt_count, max_attempts, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'running', ?, ?, ?, ?, ?, ?, ?)
                """,
                ("job-1", "tenant-a", "tenant-a", 1, "ollama", "llama3", "hello", now, now, now, lease, 1, 3, "tester"),
            )
            recovered = module._recover_abandoned_jobs(conn)
            conn.commit()
            row = conn.execute("SELECT status, error, started_at, job_envelope_json FROM gpu_jobs WHERE id='job-1'").fetchone()

        self.assertEqual(recovered[0]["event_type"], "job.recovered")
        self.assertEqual(row["status"], "pending")
        self.assertEqual(json.loads(row["job_envelope_json"])["state"], "pending")
        self.assertIn("Recovered abandoned job", row["error"])
        self.assertIsNone(row["started_at"])

    def test_recover_abandoned_job_times_out_at_retry_limit(self):
        module = self.load_gpu()
        lease = (module.datetime.now(module.timezone.utc) - module.timedelta(seconds=5)).isoformat()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status, created_at,
                   available_at, started_at, lease_expires_at, attempt_count, max_attempts, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'running', ?, ?, ?, ?, ?, ?, ?)
                """,
                ("job-1", "tenant-a", "tenant-a", 1, "ollama", "llama3", "hello", now, now, now, lease, 3, 3, "tester"),
            )
            recovered = module._recover_abandoned_jobs(conn)
            conn.commit()
            row = conn.execute("SELECT status, error, finished_at, job_envelope_json FROM gpu_jobs WHERE id='job-1'").fetchone()

        self.assertEqual(recovered[0]["event_type"], "job.timeout")
        self.assertEqual(row["status"], "timeout")
        self.assertEqual(json.loads(row["job_envelope_json"])["state"], "timeout")
        self.assertIn("retry limit", row["error"])
        self.assertIsNotNone(row["finished_at"])

    def test_idempotency_reuses_completed_job(self):
        module = self.load_gpu()
        module._run_job = lambda job: ("done", {"response": f"ok:{job['prompt']}"}, None)
        client = self.client_for(module)
        headers = {"Authorization": "******", "X-Idempotency-Key": "idem-1"}
        payload = {"client_id": "studio", "tenant_id": "studio", "model": "llama3", "prompt": "Aloha"}

        first = client.post("/api/v2/gpu/infer", json=payload, headers=headers)
        second = client.post("/api/v2/gpu/infer", json=payload, headers=headers)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json()["job_id"], second.json()["job_id"])
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM gpu_jobs").fetchone()[0]
            queued_events = conn.execute(
                "SELECT COUNT(*) FROM gpu_events WHERE event_type='job.queued'"
            ).fetchone()[0]
            row = conn.execute("SELECT job_envelope_json FROM gpu_jobs LIMIT 1").fetchone()
        self.assertEqual(count, 1)
        self.assertEqual(queued_events, 1)
        self.assertEqual(json.loads(row["job_envelope_json"])["entity_id"], first.json()["job_id"])

    def test_legacy_row_without_envelope_is_claimable(self):
        module = self.load_gpu()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status,
                   created_at, available_at, max_attempts, created_by, job_envelope_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, NULL)
                """,
                ("legacy-job", "tenant-a", "tenant-a", 1, "ollama", "llama3", "legacy", now, now, 3, "tester"),
            )
            conn.commit()
            claimed = module._claim_next_pending_job(conn, {"ollama"}, "gpu-worker")
            conn.commit()
            row = conn.execute("SELECT status, job_envelope_json FROM gpu_jobs WHERE id='legacy-job'").fetchone()
        self.assertIsNotNone(claimed)
        self.assertEqual(row["status"], "running")
        self.assertEqual(json.loads(row["job_envelope_json"])["state"], "running")

    def test_legacy_partial_envelope_is_normalized_without_state_change(self):
        module = self.load_gpu()
        now = module._now_utc()
        partial = json.dumps({"domain": "gpu-router", "state": "running", "payload": {"tenant_id": "tenant-a"}})
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status,
                   created_at, available_at, max_attempts, created_by, job_envelope_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'running', ?, ?, ?, ?, ?)
                """,
                ("legacy-run", "tenant-a", "tenant-a", 1, "ollama", "llama3", "legacy", now, now, 3, "tester", partial),
            )
            row = conn.execute("SELECT * FROM gpu_jobs WHERE id='legacy-run'").fetchone()
        envelope = module._envelope_for_row(row)
        self.assertEqual(envelope["state"], "running")
        self.assertEqual(envelope["schema"], "canonical-job-envelope-v2")
        self.assertIn("transition_history", envelope)

    def test_failed_claim_transition_rolls_back_status_and_envelope(self):
        module = self.load_gpu()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status,
                   created_at, available_at, max_attempts, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)
                """,
                ("job-rb", "tenant-a", "tenant-a", 1, "ollama", "llama3", "rollback", now, now, 3, "tester"),
            )
            conn.commit()
            original_transition = module.transition_job_envelope
            module.transition_job_envelope = lambda *args, **kwargs: (_ for _ in ()).throw(ValueError("boom"))
            with self.assertRaises(ValueError):
                module._claim_next_pending_job(conn, {"ollama"}, "gpu-worker")
            module.transition_job_envelope = original_transition
        with self.connect() as verify:
            row = verify.execute(
                "SELECT status, attempt_count, job_envelope_json FROM gpu_jobs WHERE id='job-rb'"
            ).fetchone()
        self.assertEqual(row["status"], "pending")
        self.assertEqual(row["attempt_count"], 0)
        self.assertIsNone(row["job_envelope_json"])

    def test_conflicting_idempotency_payload_is_rejected(self):
        module = self.load_gpu()
        module._run_job = lambda job: ("done", {"response": "ok"}, None)
        client = self.client_for(module)
        headers = {"Authorization": "******", "X-Idempotency-Key": "idem-1"}

        first = client.post(
            "/api/v2/gpu/infer",
            json={"client_id": "studio", "tenant_id": "studio", "model": "llama3", "prompt": "Aloha"},
            headers=headers,
        )
        second = client.post(
            "/api/v2/gpu/infer",
            json={"client_id": "studio", "tenant_id": "studio", "model": "llama3", "prompt": "Different"},
            headers=headers,
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.json()["detail"]["error"]["code"], "idempotency_conflict")

    def test_request_timeout_leaves_job_recoverable_for_idempotent_retry(self):
        module = self.load_gpu(GPU_INFER_TIMEOUT="0.2", GPU_JOB_LEASE_SECONDS="2")

        def slow_success(job):
            time.sleep(0.35)
            return ("done", {"response": "eventual"}, None)

        module._run_job = slow_success
        client = self.client_for(module)
        headers = {"Authorization": "******", "X-Idempotency-Key": "idem-2"}
        payload = {"client_id": "studio", "tenant_id": "studio", "model": "llama3", "prompt": "slow"}

        timed_out = client.post("/api/v2/gpu/infer", json=payload, headers=headers)
        time.sleep(0.45)
        retried = client.post("/api/v2/gpu/infer", json=payload, headers=headers)

        self.assertEqual(timed_out.status_code, 504)
        self.assertEqual(retried.status_code, 200)
        self.assertEqual(retried.json()["response"], "eventual")
        with self.connect() as conn:
            row = conn.execute("SELECT status FROM gpu_jobs WHERE tenant_id='studio'").fetchone()
        self.assertEqual(row["status"], "done")

    def test_operational_endpoints_require_auth(self):
        module = _load_module(
            GPU_MAIN,
            f"gpu_router_auth_{time.time_ns()}",
            env_overrides={"GPU_ROUTER_DB_PATH": self.db_path},
        )
        client = self.client_for(module)

        for path in ("/api/v2/gpu/queue", "/api/v2/gpu/usage", "/api/v2/gpu/events"):
            resp = client.get(path)
            self.assertEqual(resp.status_code, 401, path)

    def test_operational_endpoints_can_filter_by_tenant(self):
        module = self.load_gpu()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status,
                   created_at, available_at, max_attempts, created_by)
                VALUES
                  ('job-a', 'tenant-a', 'studio', 1, 'ollama', 'llama3', 'a', 'pending', ?, ?, 3, 'tester'),
                  ('job-b', 'tenant-b', 'reports', 1, 'ollama', 'llama3', 'b', 'pending', ?, ?, 3, 'tester')
                """,
                (now, now, now, now),
            )
            conn.commit()
        module.require_claims = lambda **kwargs: {
            "sub": "owner-test",
            "role": "Owner",
            "tenant_id": "",
            "scopes": ["gpu:infer", "gpu:read", "ops:owner"],
        }
        client = self.client_for(module)

        queue = client.get("/api/v2/gpu/queue?tenant_id=tenant-a", headers={"Authorization": "******"}).json()
        usage = client.get("/api/v2/gpu/usage?tenant_id=tenant-a", headers={"Authorization": "******"}).json()

        self.assertEqual([item["tenant_id"] for item in queue["queue"]], ["tenant-a"])
        self.assertEqual([item["tenant_id"] for item in usage["usage"]], ["tenant-a"])

    def test_non_owner_operational_endpoints_cannot_leak_other_tenants(self):
        module = self.load_gpu()
        now = module._now_utc()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO gpu_jobs
                  (id, tenant_id, client_id, priority, job_type, model, prompt, status,
                   created_at, available_at, max_attempts, created_by)
                VALUES
                  ('job-a', 'tenant-a', 'studio', 1, 'ollama', 'llama3', 'a', 'pending', ?, ?, 3, 'tester'),
                  ('job-b', 'tenant-b', 'reports', 1, 'ollama', 'llama3', 'b', 'pending', ?, ?, 3, 'tester')
                """,
                (now, now, now, now),
            )
            conn.commit()
        module.require_claims = lambda **kwargs: {
            "sub": "resident-a",
            "role": "Resident",
            "tenant_id": "tenant-a",
            "scopes": ["gpu:read"],
        }
        client = self.client_for(module)

        queue = client.get("/api/v2/gpu/queue", headers={"Authorization": "******"}).json()
        usage = client.get("/api/v2/gpu/usage", headers={"Authorization": "******"}).json()
        blocked = client.get("/api/v2/gpu/queue?tenant_id=tenant-b", headers={"Authorization": "******"})

        self.assertEqual([item["tenant_id"] for item in queue["queue"]], ["tenant-a"])
        self.assertEqual([item["tenant_id"] for item in usage["usage"]], ["tenant-a"])
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.json()["detail"]["error"]["code"], "tenant_mismatch")

    def test_gpu_job_keeps_request_tenant_through_claim_and_completion(self):
        module = self.load_gpu()
        module._run_job = lambda job: ("done", {"response": "ok"}, None)
        client = TestClient(module.app)
        headers = {"Authorization": "******", "X-Idempotency-Key": "tenant-flow"}
        payload = {
            "client_id": "studio",
            "tenant_id": "tenant-media",
            "model": "llama3",
            "prompt": "tenant flow",
            "job_type": "ollama",
        }
        resp = client.post("/api/v2/gpu/infer", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 200)
        with self.connect() as conn:
            row = conn.execute(
                "SELECT tenant_id, status, job_envelope_json FROM gpu_jobs WHERE id=?",
                (resp.json()["job_id"],),
            ).fetchone()
        self.assertEqual(row["tenant_id"], "tenant-media")
        self.assertEqual(row["status"], "done")
        env = json.loads(row["job_envelope_json"])
        self.assertEqual(env["payload"]["tenant_id"], "tenant-media")
        self.assertEqual(env["state"], "done")


class TestGpuRouterDeploymentSurfaces(unittest.TestCase):
    def test_workflow_tracks_gpu_router_and_service_metadata(self):
        text = WORKFLOW.read_text()
        self.assertIn("services\\gpu_router\\app\\main.py", text)
        self.assertIn("V2_GPU_ROUTER_PORT", text)
        self.assertIn("SERVICE_METADATA", text)
        self.assertIn("commit_sha", text)

    def test_owner_gpu_panel_surfaces_provenance(self):
        panel = GPU_PANEL.read_text()
        shell = OWNER_SHELL.read_text()
        self.assertIn("gpu-commit", panel)
        self.assertIn("gpu-build-ts", panel)
        self.assertIn("gpu-environment", panel)
        self.assertIn("commit_sha", panel)
        self.assertIn("'gpu'", shell)

    def test_ollama_healthcheck_uses_a_binary_present_in_the_image(self):
        compose = COMPOSE.read_text()
        gpu_runtime = compose.split("  gpu-runtime:", 1)[1].split("  gpu-router:", 1)[0]
        self.assertIn("- CMD\n      - ollama\n      - list", gpu_runtime)
        self.assertNotIn("wget", gpu_runtime)
        self.assertIn("GPU_DEFAULT_MODEL:-llama3.2", compose)
        self.assertIn("GPU_RUNTIME_URL:-http://host.docker.internal:11434", compose)


class TestDeployWorkflowHardening(unittest.TestCase):
    def test_workflow_validates_compose_before_restart(self):
        text = WORKFLOW.read_text()
        self.assertIn("- name: Validate V2 compose plan and print inventory", text)
        self.assertIn("docker compose -f docker-compose.v2.yml config", text)
        self.assertLess(
            text.index("- name: Validate V2 compose plan and print inventory"),
            text.index("- name: Deploy V2 Docker services"),
        )

    def test_workflow_declares_explicit_service_inventory_and_ports(self):
        text = WORKFLOW.read_text()
        # "gpu-runtime" removed 2026-07-15 (commit e6ffb43 "remove retired gpu-runtime from
        # inventory") -- gpu-router is its replacement. This assertion was stale, still checking
        # for a service the same PR that added board-api/connector-runner deliberately retired.
        for service in (
            "neo4j",
            "auth",
            "tenant",
            "documents",
            "gpu-router",
            "ai",
            "storage",
            "health",
        ):
            self.assertIn(service, text)
        for port in (
            "auth=8101",
            "tenant=8102",
            "documents=8103",
            "storage=8104",
            "ai=8105",
            "health=8106",
            "gpu-router=8107",
        ):
            self.assertIn(port, text)

    def test_workflow_validates_provenance_fields_sha_timestamp_and_environment(self):
        text = WORKFLOW.read_text()
        for field in (
            "service",
            "version",
            "commit_sha",
            "build_timestamp",
            "environment",
        ):
            self.assertIn(field, text)
        self.assertIn("ConvertFrom-Json", text)
        self.assertIn("mismatched_commit_sha", text)
        self.assertIn("Test-Iso8601", text)
        self.assertIn("king-server-private", text)

    def test_workflow_fails_on_high_or_critical_findings(self):
        text = WORKFLOW.read_text()
        self.assertIn("service_unreachable", text)
        self.assertIn("malformed_metadata", text)
        self.assertIn("mixed_commit_sha", text)
        self.assertIn('if ($severityRank[$maxSeverity] -ge $severityRank["high"])', text)
        self.assertIn("exit 1", text)


class TestDeploymentRollbackDocs(unittest.TestCase):
    def test_v2_rollback_section_covers_required_triggers_and_safeguards(self):
        text = DEPLOYMENT_DOC.read_text()
        self.assertIn("king-server V2 rollback", text)
        for trigger in (
            "mixed commit SHAs",
            "persistent readiness failure",
            "authentication failure",
            "tenant data exposure",
            "queue corruption",
            "database damage",
            "core service outage",
        ):
            self.assertIn(trigger, text)
        for safeguard in (
            "docker compose down -v",
            "docker system prune",
            "docker volume prune",
            "named volumes",
            "queue/dispatch",
            "previously known-good commit",
            "docker compose -f docker-compose.v2.yml config",
        ):
            self.assertIn(safeguard, text)


if __name__ == "__main__":
    unittest.main()
