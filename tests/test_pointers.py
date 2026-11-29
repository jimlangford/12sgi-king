"""No unfinished merge text in tracked files, and the private mirror carries every subfolder its pages link to."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_no_unresolved_merge_markers():
    found = subprocess.run(["git", "grep", "-l", "-E", "^(<<<<<<< |>>>>>>> )", "--", "."], cwd=ROOT,
                           capture_output=True, text=True)
    assert found.returncode == 1, "merge markers left in: " + found.stdout


def test_private_mirror_includes_the_legislator_pages():
    source = (ROOT / "build_site.py").read_text(encoding="utf-8")
    mirrored = re.search(r"for sub in \(([^)]*)\):\s*# \+king", source)
    assert mirrored and '"lege"' in mirrored.group(1)
