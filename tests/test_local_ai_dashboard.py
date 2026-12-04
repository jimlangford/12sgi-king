import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "go" / "local-ai-functions.json"
DASHBOARD_PATH = ROOT / "go" / "local-ai.html"
GO_INDEX_PATH = ROOT / "go" / "index.html"
GO_LAUNCHER_PATH = ROOT / "go.html"
DEPLOY_PATH = ROOT / ".github" / "workflows" / "deploy-v2-king-server.yml"
# The private address serves several programs, one per first path segment. Anything outside these lands on the root
# program, which answers every unknown address with its own home page.
MOUNTS = ("/king/", "/board/", "/studio", "/status/")


class _StrictEnoughHtmlParser(HTMLParser):
    def error(self, message):  # pragma: no cover - required by old Python only
        raise AssertionError(message)


class LocalAiDashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.dashboard = DASHBOARD_PATH.read_text(encoding="utf-8")
        cls.go_index = GO_INDEX_PATH.read_text(encoding="utf-8")
        cls.go_launcher = GO_LAUNCHER_PATH.read_text(encoding="utf-8")

    def test_registry_covers_the_required_operating_domains(self):
        self.assertEqual(self.registry["schema"], "quados-local-ai-functions-v1")
        self.assertEqual(self.registry["authority"], "local-primary")
        section_ids = {section["id"] for section in self.registry["sections"]}
        self.assertEqual(
            section_ids,
            {"local-ai", "work", "civic", "studio", "corporate", "knowledge", "system"},
        )
        self.assertGreaterEqual(
            sum(len(section["functions"]) for section in self.registry["sections"]),
            30,
        )

    def test_function_contract_is_unique_safe_and_boundary_labeled(self):
        ids = []
        for section in self.registry["sections"]:
            self.assertTrue(section["description"].strip())
            for function in section["functions"]:
                ids.append(function["id"])
                self.assertIn(function["boundary"], {"PUBLIC", "PRIVATE", "BRIDGE"})
                self.assertIn(
                    function["authority"],
                    {"local-primary", "owner-gated", "optional-bridge"},
                )
                self.assertTrue(function["label"].strip())
                self.assertTrue(function["description"].strip())
                href = function["href"]
                parsed = urlparse(href)
                self.assertFalse(parsed.scheme, href)
                self.assertFalse(parsed.netloc, href)
                self.assertTrue(href.startswith("/"), href)
        self.assertEqual(len(ids), len(set(ids)))

    def test_dashboard_is_private_local_first_and_has_no_embedded_credentials(self):
        parser = _StrictEnoughHtmlParser()
        parser.feed(self.dashboard)
        self.assertIn('meta name="robots" content="noindex,nofollow"', self.dashboard)
        self.assertIn("Your Local AI is the main system.", self.dashboard)
        self.assertIn("./local-ai-functions.json", self.dashboard)
        self.assertIn("optional-bridge", self.dashboard)
        lowered = self.dashboard.lower()
        self.assertNotIn("dev-internal-token", lowered)
        self.assertNotIn("x-service-token", lowered)
        self.assertNotIn("buy.stripe.com", lowered)
        self.assertNotIn("api.anthropic.com", lowered)
        self.assertNotIn("api.openai.com", lowered)

    def test_private_go_route_keeps_the_local_ai_control_center_available(self):
        # /go/ redirects to the King launcher (tests/test_king_go_wrapper_parity.py pins that); the launcher is where the
        # Local AI dashboard is the headline entry.
        self.assertIn("/king/go.html", self.go_index)
        # relative: right at /king/go.html, at /go.html and in the public build, which rewrites it per folder
        self.assertIn('href="go/local-ai.html"', self.go_launcher)
        self.assertIn("Local AI is the primary operating system", self.go_launcher)

    def test_launcher_has_one_live_work_front_door_and_checks_the_actual_queue(self):
        self.assertIn('href="/board/" id="liveWorkPrimary"', self.go_launcher)
        self.assertEqual(self.go_launcher.count('href="/board/"'), 1)
        self.assertNotIn('id="liveBoard"', self.go_launcher)
        self.assertNotIn('id="beBoard"', self.go_launcher)
        self.assertIn("fetch('/board/api/items'", self.go_launcher)
        self.assertIn("d.queue_status.ok!==true", self.go_launcher)
        self.assertNotIn("mode:'no-cors'", self.go_launcher)
        self.assertIn('id="workFreshness"', self.go_launcher)
        for section_id in ("workRunning", "workNeedsYou", "workReceipts"):
            self.assertIn(f'id="{section_id}"', self.go_launcher)
        self.assertIn("Can’t reach King", self.go_launcher)

    def test_every_function_link_names_the_program_that_serves_it(self):
        for section in self.registry["sections"]:
            for function in section["functions"]:
                href = function["href"]
                with self.subTest(function=function["id"], href=href):
                    self.assertTrue(href.startswith(MOUNTS))
                    if href.startswith("/king/go/"):
                        self.assertTrue((ROOT / "go" / href.rsplit("/", 1)[-1]).is_file())

    def test_dashboard_reads_only_addresses_that_exist_under_a_program(self):
        for url in re.findall(r"requestJson\('([^']+)'", self.dashboard):
            with self.subTest(url=url):
                if url.startswith("./"):
                    self.assertTrue((ROOT / "go" / url[2:]).is_file())
                else:
                    self.assertTrue(url.startswith(MOUNTS))

    def test_work_status_is_read_only_and_does_not_claim_completion(self):
        self.assertIn('id="runningWork"', self.dashboard)
        self.assertIn('id="needsWork"', self.dashboard)
        self.assertIn('id="receiptWork"', self.dashboard)
        self.assertIn('id="workReceiptStatus" class="work-updated" role="status"', self.dashboard)
        self.assertIn("Array.isArray(data.items)", self.dashboard)
        self.assertIn("data.queue_status.ok !== true", self.dashboard)
        self.assertIn("working_live === true", self.dashboard)
        self.assertIn("/board/approvals/work?item=", self.dashboard)
        self.assertIn("Can’t reach King", self.dashboard)
        self.assertIn("No open jobs", self.dashboard)
        self.assertNotRegex(self.dashboard, r"method\s*:\s*['\"]POST")

    def test_ops_board_does_not_claim_an_empty_queue_before_the_live_response(self):
        ops = (ROOT / "king_public_src" / "ops_board.html").read_text(encoding="utf-8")
        self.assertIn('id="wb-count" data-state="checking">Checking', ops)
        self.assertIn("fetch('/board/api/items'", ops)
        self.assertIn("data.queue_status.ok!==true", ops)
        self.assertIn("Can’t reach King · queue status not confirmed", ops)
        self.assertIn("Live · No open jobs", ops)

    def test_execution_handoff_uses_existing_private_surfaces(self):
        for href in ("/board/talk", "/board/", "/king/owner_jobs.html", "/board/owner"):
            self.assertIn(f'href="{href}"', self.dashboard)
        self.assertIn("does not grant execution authority", self.dashboard)
        self.assertIn(".finally(function () { clearTimeout(timer); })", self.dashboard)

    def test_the_deploy_step_ships_every_file_the_dashboard_loads(self):
        deploy = DEPLOY_PATH.read_text(encoding="utf-8")
        beside = re.findall(r"requestJson\('\./([^']+)'", self.dashboard)
        self.assertTrue(beside)
        for name in beside + ["local-ai.html"]:
            pattern = "*" + Path(name).suffix
            with self.subTest(name=name):
                self.assertRegex(deploy, r"-Filter \"%s\"|\$goPatterns = [^\n]*\"%s\"" % ((re.escape(pattern),) * 2))


if __name__ == "__main__":
    unittest.main()
