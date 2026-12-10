import argparse
import json
import subprocess
import sys
from pathlib import Path


def git(*command):
    return subprocess.check_output(
        ["git", "-C", str(args.repo), *command], text=True, encoding="utf-8",
    )


parser = argparse.ArgumentParser(description="Read-only committed agent continuity check")
parser.add_argument("--repo", type=Path, default=Path.cwd())
parser.add_argument("--base", required=True, help="Explicit ref in the selected local repository")
parser.add_argument("--head", default="HEAD")
args = parser.parse_args()
base_ref = git("rev-parse", "--verify", "--end-of-options", args.base + "^{commit}").strip()
head = git("rev-parse", "--verify", "--end-of-options", args.head + "^{commit}").strip()
base = git("merge-base", base_ref, head).strip()
changed = set(git("diff", "--name-only", base, head).splitlines())
handoff = "docs/ACTIVE_AGENT_HANDOFF.md"
feed = "docs/AI_CHANGE_FEED.jsonl"
material = changed - {handoff, feed}
if len(material) < 2 and feed not in changed:
    print("Multi-file continuity check not applicable.")
    sys.exit(0)
errors = []
if len(material) >= 2 and handoff not in changed:
    errors.append("Multi-file change lacks an updated active handoff.")
if feed not in changed:
    errors.append("Multi-file change lacks a shared feed update.")
else:
    before = git("show", f"{base}:{feed}").splitlines()
    after = git("show", f"{head}:{feed}").splitlines()
    if after[:len(before)] != before:
        errors.append("Shared feed must preserve existing entries in order.")
    new = after[len(before):]
    if not new:
        errors.append("No appended feed event.")
    try:
        events = [json.loads(line) for line in after if line.strip()]
        ids = [event["event_id"] for event in events]
        if len(ids) != len(set(ids)):
            errors.append("Duplicate feed event IDs.")
        for line in new:
            event = json.loads(line)
            if event.get("boundary") not in {"PUBLIC", "BRIDGE"}:
                errors.append("New feed event has an invalid boundary.")
            if event.get("schema") != "12sgi-ai-change-v1":
                errors.append("New feed event has an invalid schema.")
            if not all(event.get(k) for k in ("actor", "summary", "evidence", "event_id")):
                errors.append("New feed event lacks required metadata.")
    except (ValueError, KeyError, TypeError, AttributeError):
        errors.append("Invalid shared feed JSON or event structure.")
for error in errors:
    print(error)
if errors:
    sys.exit(1)
print("Shared handoff and append-only feed evidence present.")
