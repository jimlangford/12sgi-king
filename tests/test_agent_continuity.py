import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "tools" / "check_agent_continuity.py"
FEED = "docs/AI_CHANGE_FEED.jsonl"
HANDOFF = "docs/ACTIVE_AGENT_HANDOFF.md"


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def event(event_id):
    return {
        "schema": "12sgi-ai-change-v1",
        "event_id": event_id,
        "timestamp": "2026-12-13T12:00:00Z",
        "actor": "continuity test",
        "boundary": "BRIDGE",
        "audiences": ["local-ai"],
        "summary": "A test event.",
        "changed_paths": ["a.py", "b.py", HANDOFF],
        "evidence": "The isolated continuity check passed.",
        "delivery": "test only",
    }


def make_repo(path):
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "Continuity test")
    git(path, "config", "user.email", "continuity@example.invalid")
    (path / "a.py").write_text("VALUE = 1\n", encoding="utf-8")
    (path / "b.py").write_text("VALUE = 1\n", encoding="utf-8")
    (path / HANDOFF).parent.mkdir(parents=True)
    (path / HANDOFF).write_text("# Handoff\n", encoding="utf-8")
    (path / FEED).write_text(json.dumps(event("prior")) + "\n", encoding="utf-8")
    git(path, "add", ".")
    git(path, "commit", "-m", "base")
    return git(path, "rev-parse", "HEAD")


def append_event(repo, event_id="new-event"):
    with (repo / FEED).open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event(event_id)) + "\n")


def run_check(repo, base, head="HEAD"):
    return subprocess.run(
        [sys.executable, str(CHECKER), "--repo", str(repo), "--base", base, "--head", head],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class ContinuityCheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name) / "repo"
        self.base = make_repo(self.repo)

    def tearDown(self):
        self.temp.cleanup()

    def _multi_file_edit(self, handoff=True):
        (self.repo / "a.py").write_text("VALUE = 2\n", encoding="utf-8")
        (self.repo / "b.py").write_text("VALUE = 2\n", encoding="utf-8")
        if handoff:
            (self.repo / HANDOFF).write_text("# Handoff\nUpdated.\n", encoding="utf-8")

    def _commit(self, message):
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", message)

    def test_valid_multi_file_handoff_and_appended_feed_pass(self):
        self._multi_file_edit()
        append_event(self.repo)
        self._commit("valid change")
        result = run_check(self.repo, self.base)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("evidence present", result.stdout)

    def test_multi_file_change_without_handoff_fails(self):
        self._multi_file_edit(handoff=False)
        append_event(self.repo)
        self._commit("missing handoff")
        result = run_check(self.repo, self.base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("lacks an updated active handoff", result.stdout)

    def test_rewritten_feed_fails_append_only_check(self):
        self._multi_file_edit()
        rows = [json.loads(line) for line in (self.repo / FEED).read_text(encoding="utf-8").splitlines()]
        rows[0]["summary"] = "Rewritten prior entry."
        (self.repo / FEED).write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
        append_event(self.repo)
        self._commit("rewrite feed")
        result = run_check(self.repo, self.base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("preserve existing entries", result.stdout)

    def test_duplicate_event_id_fails(self):
        self._multi_file_edit()
        append_event(self.repo, "prior")
        self._commit("duplicate event")
        result = run_check(self.repo, self.base)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Duplicate feed event IDs", result.stdout)

    def test_malformed_feed_fails_with_a_plain_diagnostic(self):
        self._multi_file_edit()
        with (self.repo / FEED).open("a", encoding="utf-8") as handle:
            handle.write("{bad json}\n")
        self._commit("malformed feed")
        result = run_check(self.repo, self.base)
        self.assertEqual(result.returncode, 2)
        self.assertIn("line 2 is not valid JSON", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_unrelated_histories_fail_closed_with_a_plain_diagnostic(self):
        git(self.repo, "checkout", "--orphan", "isolated")
        for child in self.repo.iterdir():
            if child.name != ".git" and child.is_file():
                child.unlink()
        (self.repo / "isolated.txt").write_text("separate history\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "unrelated root")
        result = run_check(self.repo, self.base)
        self.assertEqual(result.returncode, 2)
        self.assertIn("no common history", result.stdout)
        self.assertNotIn("Traceback", result.stderr)
