"""The private king-local copy must reach govos-shell.js (UX audit 2026-12-02: 404 /govos-shell.js on 31 pages)."""
import pathlib
import posixpath
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import private_asset_depth as pad  # noqa: E402


def page(prefix):
    return ('<html><head><link rel="stylesheet" href="%sgovos.css?v=1"></head><body>'
            '<script src="%sgovos-shell.js" defer></script></body></html>' % (prefix, prefix))


class PrivateAssetDepth(unittest.TestCase):
    def make(self):
        root = pathlib.Path(tempfile.mkdtemp())
        (root / "govos-shell.js").write_text("//", encoding="utf-8")
        (root / "govos.css").write_text("/**/", encoding="utf-8")
        deep = root / "civic" / "templates" / "title03-service"
        deep.mkdir(parents=True)
        (deep / "Title3 Service.html").write_text(page("../../../../"), encoding="utf-8")   # public-tree depth
        (root / "cap_table.html").write_text(page("../"), encoding="utf-8")                  # owner page
        (root / "ok.html").write_text(page(""), encoding="utf-8")                            # already bare
        (root / "king").mkdir()
        (root / "king" / "stays.html").write_text(page("../../"), encoding="utf-8")          # outside the scan
        return root

    def resolves(self, root, rel_page):
        """Does every govos asset in the page land on a real file, resolving the way a browser would?"""
        html = (root / rel_page).read_text(encoding="utf-8")
        folder = posixpath.dirname(rel_page.replace("\\", "/"))
        ok = True
        for name in ("govos-shell.js", "govos.css"):
            href = html.split(name)[0].rsplit('"', 1)[1] + name
            target = posixpath.normpath(posixpath.join(folder, href))
            ok = ok and not target.startswith("..") and (root / target).exists()
        return ok

    def test_pages_one_level_too_deep_now_resolve(self):
        root = self.make()
        before = self.resolves(root, "civic/templates/title03-service/Title3 Service.html")
        self.assertFalse(before)
        self.assertEqual(pad.rebase_tree(root), 2)
        self.assertTrue(self.resolves(root, "civic/templates/title03-service/Title3 Service.html"))
        self.assertTrue(self.resolves(root, "cap_table.html"))

    def test_second_run_changes_nothing(self):
        root = self.make()
        pad.rebase_tree(root)
        self.assertEqual(pad.rebase_tree(root), 0)

    def test_pages_already_right_or_outside_the_scan_are_left_alone(self):
        root = self.make()
        pad.rebase_tree(root)
        self.assertEqual((root / "ok.html").read_text(encoding="utf-8"), page(""))
        self.assertEqual((root / "king" / "stays.html").read_text(encoding="utf-8"), page("../../"))

    def test_query_string_and_other_text_survive(self):
        out = pad.rebase_html(page("../../../../"), 3)
        self.assertIn('href="../../../govos.css?v=1"', out)
        self.assertIn('src="../../../govos-shell.js" defer', out)


if __name__ == "__main__":
    unittest.main()
