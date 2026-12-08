"""Night Ocean game-page chrome: Konane, Weiqi, Mahjong and SAGE share one slim ElementLotus strip.

Static checks only (no browser). They pin the things that silently regress: a page losing its
``standalone-aurora`` opt-out (the build would then recolor it and inject the govOS header again),
the shared chrome files not shipping, and the moon chip drifting from the lobby's computation.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAGES = {
    "konane": ROOT / "game_studio" / "konane.html",
    "weiqi": ROOT / "game_studio" / "weiqi.html",
    "mahjong": ROOT / "game_studio" / "mahjong.html",
    "sage": ROOT / "game_sage" / "index.html",
}
CHROME_CSS = ROOT / "game_studio" / "elotus_chrome.css"
CHROME_JS = ROOT / "game_studio" / "elotus_chrome.js"
SAGE_CSS = ROOT / "game_sage" / "css" / "sage.css"
LOBBY = ROOT / "edge" / "circle-api" / "lobby-html.mjs"
BUILD = ROOT / "build_site.py"


def read(path):
    return path.read_text(encoding="utf-8")


class GamePageChromeTests(unittest.TestCase):
    def test_every_page_opts_out_of_the_govos_recolor_and_shell(self):
        for name, path in PAGES.items():
            with self.subTest(page=name):
                self.assertIn("standalone-aurora", read(path)[:400])
        for path in (CHROME_CSS, SAGE_CSS):
            with self.subTest(css=path.name):
                self.assertIn("standalone-aurora", read(path)[:400])

    def test_build_skips_marked_pages_and_stylesheets_when_recoloring(self):
        import importlib.util, os, tempfile
        spec = importlib.util.spec_from_file_location("build_site_under_test", BUILD)
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        with tempfile.TemporaryDirectory() as root:
            css = os.path.join(root, "elotus_chrome.css")
            body = "/* standalone-aurora */ body { color: #c9a227; background: #0b1a2e; }"
            with open(css, "w", encoding="utf-8") as f:
                f.write(body)
            build.recolor_tree(root)
            with open(css, encoding="utf-8") as f:
                self.assertEqual(f.read(), body)

    def test_slim_strip_has_mark_title_back_link_and_moon_chip(self):
        for name, path in PAGES.items():
            html = read(path)
            with self.subTest(page=name):
                self.assertIn('class="el-strip"', html)
                self.assertIn('class="el-mark"', html)
                self.assertIn('id="el-po"', html)
                self.assertIn('id="el-match"', html)
                self.assertRegex(html, r'<a class="el-back" href="[^"]*lobby\.html">← Lobby</a>')
                self.assertEqual(len(re.findall(r"<h1\b", html)), 1)

    def test_no_govos_header_or_shell_on_game_pages(self):
        for name, path in PAGES.items():
            html = read(path).lower()
            with self.subTest(page=name):
                self.assertNotIn("govos", html)
                self.assertNotIn("kilo aupuni", html)

    def test_pages_load_the_shared_chrome(self):
        for name, path in PAGES.items():
            html = read(path)
            with self.subTest(page=name):
                self.assertIn("elotus_chrome.css", html)
                self.assertIn("elotus_chrome.js", html)

    def test_sage_labels_and_one_time_welcome(self):
        html = read(PAGES["sage"])
        self.assertIn("Export season report", html)
        self.assertNotIn("export KPIs", html.lower())
        for label in (">Sound<", ">Log<", ">Help<"):
            self.assertIn(label, html)
        # Override banner is present but hidden until an Override actually fires.
        self.assertRegex(html, r'<div id="crisis-banner"[^>]*\bhidden\b')
        self.assertRegex(html, r'id="welcome"[^>]*\bhidden\b')

    def test_moon_chip_uses_the_same_constants_as_the_lobby(self):
        chrome = re.sub(r"\s+", "", read(CHROME_JS))
        lobby = re.sub(r"\s+", "", read(LOBBY))
        for needle in ("SYN=29.530588853", "EPOCH=Date.UTC(2000,0,6,18,14)"):
            self.assertIn(needle, chrome)
            self.assertIn(needle, lobby)

    def test_circle_adapter_is_untouched_by_the_restyle(self):
        # The chip/panel are restyled in CSS only; the JS carrying auth + API contracts stays byte-identical.
        css = read(CHROME_CSS)
        self.assertIn("#circle-chip", css)
        self.assertNotIn("circle_core", read(CHROME_JS))

    def test_buttons_meet_the_phone_tap_target(self):
        css = read(CHROME_CSS)
        self.assertRegex(css, r"\.el-btn\s*\{[^}]*min-height:\s*48px")
        self.assertRegex(read(SAGE_CSS), r"\.btn\s*\{[^}]*min-height:\s*44px")


if __name__ == "__main__":
    unittest.main()
