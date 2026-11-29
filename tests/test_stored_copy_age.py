"""A stored copy replaces a local report only when its content is more than a day newer.

2026-11-28: the build compared file dates. Updating the code rewrites stored copies, so older pages would
have replaced the current rebuild permit and oversight pages on the public site.
"""

import os
import subprocess

import pytest

import build_site

NOW = 1_800_000_000
HOUR = 3600


@pytest.fixture
def trees(tmp_path, monkeypatch):
    local, repo = tmp_path / "reports", tmp_path / "repo"
    seeds = repo / "seed_reports" / "mauios"
    local.mkdir()
    seeds.mkdir(parents=True)
    monkeypatch.setattr(build_site, "MAUIOS", str(local))
    monkeypatch.setattr(build_site, "SEED_MAUIOS", str(seeds))
    monkeypatch.setattr(build_site, "_SEED_TIMES", False)
    return local, repo, seeds


def put(folder, stamp, text="x"):
    path = folder / "page.html"
    path.write_text(text, encoding="utf-8")
    os.utime(path, (stamp, stamp))
    return str(path)


def commit(repo, stamp):
    env = dict(os.environ, GIT_AUTHOR_DATE="%d +0000" % stamp, GIT_COMMITTER_DATE="%d +0000" % stamp,
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid")
    for args in (["init", "-q"], ["add", "."], ["-c", "commit.gpgsign=false", "commit", "-qm", "seed"]):
        subprocess.run(["git", "-C", str(repo)] + args, check=True, env=env)


@pytest.mark.parametrize("committed_after_report, chosen", [(-5 * HOUR, "local"), (5 * HOUR, "local"),
                                                            (9 * 24 * HOUR, "stored")])
def test_commit_date_decides_not_file_date(trees, committed_after_report, chosen):
    local, repo, seeds = trees
    report = put(local, NOW)
    stored = put(seeds, NOW + committed_after_report)
    commit(repo, NOW + committed_after_report)
    os.utime(stored, (NOW + 30 * 24 * HOUR,) * 2)  # an update rewrote the file
    assert build_site.mauios_src("page.html") == (report if chosen == "local" else stored)
    assert build_site.source_time(stored) == NOW + committed_after_report


def test_a_stored_copy_edited_here_counts_from_its_file_date(trees):
    local, repo, seeds = trees
    put(local, NOW)
    put(seeds, NOW - 9 * 24 * HOUR)
    commit(repo, NOW - 9 * 24 * HOUR)
    stored = put(seeds, NOW + 2 * 24 * HOUR, "edited")
    assert build_site.mauios_src("page.html") == stored


def test_local_report_stays_when_git_cannot_say(trees):
    local, _repo, seeds = trees
    report = put(local, NOW)
    put(seeds, NOW + 30 * 24 * HOUR)
    assert build_site.mauios_src("page.html") == report


def test_the_only_copy_is_used(trees):
    _local, repo, seeds = trees
    stored = put(seeds, NOW)
    commit(repo, NOW)
    assert build_site.mauios_src("page.html") == stored
