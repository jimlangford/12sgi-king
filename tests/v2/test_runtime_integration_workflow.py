import io
import json
import os
import subprocess
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / ".github"
    / "workflows"
    / "runtime-integration-king-server.yml"
)


class RuntimeIntegrationCheckoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        cls.steps = workflow["jobs"]["runtime-integration"]["steps"]

    def step(self, name):
        return next(step for step in self.steps if step.get("name") == name)

    def resolve(self, ref, payload, output, error=None):
        env = {
            "TESTED_REF": ref,
            "GITHUB_API_URL": "https://api.github.example",
            "GITHUB_REPOSITORY": "example/repo",
            "GH_TOKEN": "test-token",
            "GITHUB_OUTPUT": str(output),
        }
        response = io.BytesIO(json.dumps(payload).encode())
        with (
            patch.dict(os.environ, env),
            patch("urllib.request.urlopen", return_value=response, side_effect=error) as urlopen,
            redirect_stdout(io.StringIO()),
        ):
            exec(compile(self.step("Resolve tested ref to commit")["run"], "workflow", "exec"), {})
        return urlopen.call_args.args[0]

    def test_selected_refs_resolve_to_checkout_sha(self):
        resolver = self.step("Resolve tested ref to commit")
        checkout = self.step("Checkout tested ref")
        self.assertLess(self.steps.index(resolver), self.steps.index(checkout))
        self.assertEqual(resolver["env"]["TESTED_REF"], "${{ inputs.ref || github.sha }}")
        self.assertEqual(checkout["with"]["ref"], "${{ steps.resolve_ref.outputs.sha }}")
        self.assertFalse(checkout["with"]["persist-credentials"])

        sha = "a" * 40
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            for ref, encoded in (
                ("main", "main"),
                ("refs/heads/feature/example", "refs%2Fheads%2Ffeature%2Fexample"),
                (sha, sha),
            ):
                with self.subTest(ref=ref):
                    output.write_text("", encoding="utf-8")
                    request = self.resolve(ref, {"sha": sha}, output)
                    self.assertEqual(
                        request.full_url,
                        f"https://api.github.example/repos/example/repo/commits/{encoded}",
                    )
                    self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
                    self.assertEqual(output.read_text(encoding="utf-8"), f"sha={sha}\n")

    def test_invalid_or_unavailable_ref_fails_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            output.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "commit SHA"):
                self.resolve("main", {"sha": "main\nextra=bad"}, output)
            self.assertEqual(output.read_text(encoding="utf-8"), "")

            error = urllib.error.HTTPError("https://api.github.example", 404, "not found", {}, None)
            with self.assertRaises(urllib.error.HTTPError):
                self.resolve("missing-branch", {}, output, error=error)
            self.assertEqual(output.read_text(encoding="utf-8"), "")

    def test_failed_checkout_cannot_publish_stale_evidence(self):
        for name in ("Upload evidence", "Publish summary"):
            with self.subTest(step=name):
                condition = self.step(name)["if"]
                self.assertIn("always()", condition)
                self.assertIn("steps.checkout_tested.outcome == 'success'", condition)

    def test_checkout_does_not_claim_an_owner_worktree_branch(self):
        env = os.environ.copy()
        env.update({
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "CI Test",
            "GIT_AUTHOR_EMAIL": "ci-test@example.invalid",
            "GIT_COMMITTER_NAME": "CI Test",
            "GIT_COMMITTER_EMAIL": "ci-test@example.invalid",
            "LC_ALL": "C",
        })

        def git(*args, check=True):
            options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
            return subprocess.run(
                ["git", *map(str, args)],
                env=env,
                capture_output=True,
                text=True,
                check=check,
                **options,
            )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            owner, runner = root / "owner", root / "runner"
            git("init", "--quiet", "-b", "main", owner)
            (owner / "tracked").write_text("test\n", encoding="utf-8")
            git("-C", owner, "add", "tracked")
            git("-C", owner, "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "test")
            sha = git("-C", owner, "rev-parse", "HEAD").stdout.strip()
            git("-C", owner, "worktree", "add", "--quiet", "--detach", runner, "HEAD")

            collision = git("-C", runner, "checkout", "--force", "-B", "main", sha, check=False)
            self.assertNotEqual(collision.returncode, 0)
            self.assertIn("already used by worktree", collision.stderr)

            output = root / "output"
            output.write_text("", encoding="utf-8")
            self.resolve("main", {"sha": sha}, output)
            resolved = output.read_text(encoding="utf-8").strip().removeprefix("sha=")
            git("-C", runner, "checkout", "--force", resolved)
            self.assertNotEqual(git("-C", runner, "symbolic-ref", "-q", "HEAD", check=False).returncode, 0)
            self.assertEqual(git("-C", owner, "branch", "--show-current").stdout.strip(), "main")
            self.assertEqual(git("-C", owner, "rev-parse", "HEAD").stdout.strip(), sha)


if __name__ == "__main__":
    unittest.main()
