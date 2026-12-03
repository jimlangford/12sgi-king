# -*- coding: utf-8 -*-
"""Shared-asset depth fix for the PRIVATE king-local copy (UX audit 2026-12-02).

WHY: the civic templates (king_public_src/civic) and the owner pages (king_private_src) are written for the
PUBLIC tree, where they sit one folder deeper (site/king/civic/templates/x/ -> "../../../../govos-shell.js",
and for the owner cap table "../govos-shell.js"). In the private king-local copy the same pages sit one level
shallower, so those paths climb past the /king/ mount and the script is requested from the host root:
404 /govos-shell.js on 31 pages (29 civic templates + cap_table). The stylesheet was rescued some other way, the
script was not.

WHAT: re-base every govos / legibility asset reference to the page's real depth inside king-local. Only
references that already climb (start with ../) are touched, so bare references and the public build are
unchanged. Idempotent: a second run changes nothing.
"""
import os
import re

ASSET_RE = re.compile(
    r'((?:src|href)=")((?:\.\./)+)'
    r'(govos-shell\.js|govos\.css|legibility_fix\.css|legibility_guard\.js)(?=[?"])')


def rebase_html(html, depth):
    """Return html with every climbing shared-asset reference rewritten to climb exactly `depth` folders."""
    want = "../" * depth
    return ASSET_RE.sub(lambda m: m.group(1) + want + m.group(3), html)


def _depth(root, path):
    rel = os.path.relpath(os.path.dirname(path), root)
    return 0 if rel == "." else rel.count(os.sep) + 1


def rebase_tree(root, subtrees=("civic",)):
    """Rewrite the html files directly in `root` and everywhere under each of `subtrees`.
    Returns how many files changed. Bytes are read and written as UTF-8 with line endings untouched."""
    root = os.path.abspath(root)
    paths = [os.path.join(root, n) for n in os.listdir(root)
             if n.lower().endswith(".html") and os.path.isfile(os.path.join(root, n))]
    for sub in subtrees:
        for dirpath, _dirs, files in os.walk(os.path.join(root, sub)):
            paths += [os.path.join(dirpath, f) for f in files if f.lower().endswith(".html")]
    changed = 0
    for path in paths:
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        fixed = rebase_html(text, _depth(root, path))
        if fixed != text:
            with open(path, "wb") as fh:
                fh.write(fixed.encode("utf-8"))
            changed += 1
    return changed


if __name__ == "__main__":
    # One-shot entry point. The Claude desktop app is MSIX-sandboxed: a write under AppData\Local from inside
    # a session lands in a sandbox copy the real king_serve never reads. Run THIS through Task Scheduler (outside
    # the sandbox) and read the log it leaves next to the script (Documents is not redirected).
    import datetime
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        os.path.join("~", "AppData", "Local", "king-extract", "deploy", "king-local"))
    first = rebase_tree(target)
    second = rebase_tree(target)
    msg = "%s rebased %d page(s) under %s (second pass %d, expect 0)" % (
        datetime.datetime.now().isoformat(timespec="seconds"), first, target, second)
    print(msg)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "private_asset_depth.log"), "a",
              encoding="utf-8") as fh:
        fh.write(msg + "\n")
