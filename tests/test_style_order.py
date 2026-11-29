"""The readability rules load after every other style (owner 2026-11-28: unreadable pages)."""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rebuild_site as rs  # noqa: E402

# the shape most live pages had: readability rules first, shared theme after the page's own colours
PAGE = """<!doctype html>
<html><head><meta charset="utf-8">
<style>body{background:#f4f7fb;color:#13243d}</style>
<link rel="stylesheet" href="legibility_fix.css?v=2026-01-01">
<link rel="stylesheet" href="govos.css?v=2026-01-01">
</head>
<body><p>words</p>
<script src="govos-shell.js" defer></script>
</body></html>
"""


class StyleOrder(unittest.TestCase):
    def build(self, html, name="page.html"):
        folder = pathlib.Path(tempfile.mkdtemp())
        page = folder / name
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(html, encoding="utf-8", newline="\n")
        old, rs.SITE_DIR = rs.SITE_DIR, folder
        try:
            rs.rebuild_page(page, verbose=False)
            once = page.read_text(encoding="utf-8")
            rs.rebuild_page(page, verbose=False)
            return once, page.read_text(encoding="utf-8")
        finally:
            rs.SITE_DIR = old

    def test_the_shared_theme_keeps_its_place_so_layouts_do_not_move(self):
        html, _ = self.build(PAGE)
        self.assertGreater(html.index("govos.css"), html.index("</style>"))

    def test_readability_rules_load_after_every_style(self):
        html, _ = self.build(PAGE)
        self.assertGreater(html.index("legibility_fix.css"), html.index("</style>"))
        self.assertGreater(html.index("legibility_fix.css"), html.index("govos.css"))

    def test_each_shared_file_is_linked_once_and_a_second_build_changes_nothing(self):
        once, twice = self.build(PAGE)
        for name in ("govos.css", "legibility_fix.css", "legibility_guard.js", "govos-shell.js"):
            self.assertEqual(once.count(name), 1, name)
        self.assertEqual(once, twice)

    def test_a_page_in_a_sub_folder_points_up_to_the_shared_files(self):
        html, _ = self.build(PAGE, "king/page.html")
        self.assertIn('href="../legibility_fix.css?v=', html)
        self.assertIn('src="../legibility_guard.js?v=', html)

    def test_a_changed_style_file_gets_a_new_address_the_same_day(self):
        """A phone that saw this morning's file must fetch this afternoon's: the date alone does not change."""
        before = rs.asset_version("legibility_fix.css", content=b"body{}")
        after = rs.asset_version("legibility_fix.css", content=b"body{color:#000}")
        self.assertNotEqual(before, after)
        self.assertTrue(before.startswith(rs.BUILD_V))
        html, _ = self.build(PAGE)
        self.assertIn("legibility_fix.css?v=" + rs.asset_version("legibility_fix.css") + '"', html)
        self.assertIn("legibility_guard.js?v=" + rs.asset_version("legibility_guard.js") + '"', html)

    def test_the_guard_file_is_copied_into_the_built_site(self):
        source = (ROOT / "build_site.py").read_text(encoding="utf-8")
        self.assertTrue('"legibility_fix.css", "legibility_guard.js"' in source, "build_site.py must copy it")
        self.assertTrue((ROOT / "legibility_guard.js").is_file())


if __name__ == "__main__":
    unittest.main()
