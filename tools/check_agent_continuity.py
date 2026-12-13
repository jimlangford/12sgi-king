"""Check that multi-file changes carry shared handoff evidence."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


HANDOFF = "docs/ACTIVE_AGENT_HANDOFF.md"
FEED = "docs/AI_CHANGE_FEED.jsonl"
EVENT_FIELDS = ("event_id", "timestamp", "actor", "summary", "evidence", "delivery")


class ContinuityError(RuntimeError):
    """A repository or ref could not be checked safely."""


def git(repo: Path, *command: str, allow=(0,)) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", "-C", str(repo), *command],
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode not in allow:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise ContinuityError("git %s failed%s" % (
            command[0], ": " + detail[-1][:240] if detail else " (exit %d)" % result.returncode))
    return result


def resolve(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").stdout.strip()


def _feed_events(lines):
    events = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except (ValueError, TypeError) as exc:
            raise ContinuityError("shared feed line %d is not valid JSON" % number) from exc
        if not isinstance(event, dict):
            raise ContinuityError("shared feed line %d is not an event object" % number)
        events.append(event)
    return events


def _validate_new_event(event, index):
    prefix = "new feed event %d" % index
    if event.get("schema") != "12sgi-ai-change-v1":
        return prefix + " has an invalid schema."
    if event.get("boundary") not in {"PUBLIC", "BRIDGE"}:
        return prefix + " has an invalid boundary."
    if not all(isinstance(event.get(key), str) and event[key].strip() for key in EVENT_FIELDS):
        return prefix + " lacks required metadata."
    if not isinstance(event.get("audiences"), list) or not event["audiences"]:
        return prefix + " lacks audiences."
    if not isinstance(event.get("changed_paths"), list) or not event["changed_paths"]:
        return prefix + " lacks changed paths."
    return ""


def validate(repo: Path, base_ref: str, head_ref: str) -> list[str]:
    """Return findings for explicit refs in one local Git repository."""
    repo = repo.resolve()
    base_sha, head_sha = resolve(repo, base_ref), resolve(repo, head_ref)
    merge = git(repo, "merge-base", base_sha, head_sha, allow=(0, 1))
    common = merge.stdout.strip()
    if not common:
        raise ContinuityError("base and head have no common history in the selected repository")

    changed = set(git(repo, "diff", "--name-only", common, head_sha).stdout.splitlines())
    material = changed - {HANDOFF, FEED}
    if len(material) < 2 and FEED not in changed:
        return []

    errors = []
    if len(material) >= 2 and HANDOFF not in changed:
        errors.append("Multi-file change lacks an updated active handoff.")
    if FEED not in changed:
        errors.append("Multi-file change lacks a shared feed update.")
        return errors

    before = _feed_events(git(repo, "show", "%s:%s" % (common, FEED)).stdout.splitlines())
    after = _feed_events(git(repo, "show", "%s:%s" % (head_sha, FEED)).stdout.splitlines())
    before_lines = git(repo, "show", "%s:%s" % (common, FEED)).stdout.splitlines()
    after_lines = git(repo, "show", "%s:%s" % (head_sha, FEED)).stdout.splitlines()
    if after_lines[:len(before_lines)] != before_lines:
        errors.append("Shared feed must preserve existing entries in order.")
        return errors
    new_lines = after_lines[len(before_lines):]
    new_events = after[len(before):]
    if not new_events:
        errors.append("No appended feed event.")
        return errors

    ids = [event.get("event_id") for event in after]
    ids = [event_id for event_id in ids if isinstance(event_id, str) and event_id]
    if len(ids) != len(set(ids)):
        errors.append("Duplicate feed event IDs.")
    if len(new_events) != len([line for line in new_lines if line.strip()]):
        errors.append("Appended feed rows could not be parsed as events.")
    for index, event in enumerate(new_events, 1):
        problem = _validate_new_event(event, index)
        if problem:
            errors.append(problem)
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Read-only committed agent continuity check")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base", required=True, help="Explicit ref in the selected local repository")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args(argv)
    try:
        errors = validate(args.repo, args.base, args.head)
    except (ContinuityError, OSError, ValueError) as exc:
        print("Continuity check could not verify the selected refs: %s" % exc)
        return 2
    for error in errors:
        print(error)
    if errors:
        return 1
    print("Shared handoff and append-only feed evidence present." if FEED in git(
        args.repo.resolve(), "diff", "--name-only", resolve(args.repo, args.base), resolve(args.repo, args.head)
    ).stdout.splitlines() else "Multi-file continuity check not applicable.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
