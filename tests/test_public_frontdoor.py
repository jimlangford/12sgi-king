import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from build_site import COMING_UP, add_coming_up, recolor_tree

ROOT = Path(__file__).resolve().parents[1]


class _HrefCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for name, value in attrs:
                if name == "href" and value:
                    self.hrefs.add(value)


class TestPublicFrontDoor(unittest.TestCase):
    def test_current_explainer_front_door_leads_to_share_cards_and_keeps_video_route(self):
        self.assertIn('href="agenda_explainer.html"', COMING_UP)
        self.assertIn('href="maui_explainers.html"', COMING_UP)
        self.assertIn("Browse &amp; share explainers", COMING_UP)

        with TemporaryDirectory() as root:
            for name in ("agenda_explainer.html", "maui_explainers.html", "meeting_money.html"):
                (Path(root) / name).touch()
            page = add_coming_up("<html><body><section>Existing front door</section></body></html>", root)
        self.assertLess(page.index('href="agenda_explainer.html"'), page.index("Existing front door"))

    def test_frontdoor_describes_current_public_lanes(self):
        source = (ROOT / "education.html").read_text(encoding="utf-8")
        self.assertNotIn("in development", source.lower())
        self.assertIn("not a claim of state or district approval", source)
        self.assertNotIn("govos-shell.js", source)
        self.assertNotIn('href="govos.css"', source)

        parser = _HrefCollector()
        parser.feed(source)
        self.assertTrue({
            "site/reports.html",
            "site/news_record.html",
            "site/studio.html",
            "site/games/",
            "site/contact.html",
        }.issubset(parser.hrefs))

    def test_education_leads_the_front_door_by_hand_first(self):
        source = (ROOT / "education.html").read_text(encoding="utf-8")
        hero = source[source.index('<main id="main"'):source.index('id="learn"')]
        self.assertIn("by hand", hero)
        self.assertIn("digital twin", hero)
        self.assertIn('href="#learn"', hero)
        self.assertLess(source.index('id="curriculum-downloads"'), source.index("Start with the record"))

    def test_elementlotus_home_leads_with_the_free_lessons(self):
        source = (ROOT / "element_lotus_public" / "index.html").read_text(encoding="utf-8")
        self.assertIn("by hand", source)
        self.assertLess(source.index("by hand"), source.index("<h3>Studio</h3>"))
        for name in ("iao-water", "lahaina-school", "hawaii-water-energy"):
            self.assertIn(f"https://12sgi.com/assets/curriculum/{name}-curriculum.pdf", source)
        self.assertNotIn("elementlotus.com/join/", source)

    def test_studio_link_opens_the_studio_page_not_the_home_page(self):
        build = (ROOT / "build_site.py").read_text(encoding="utf-8")
        self.assertNotIn('os.path.join(SITE, "studio.html")', build)

    def test_publish_workflow_runs_full_site_build(self):
        workflow = (ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("python tools/local_validation.py --stage build", workflow)

    def test_curriculum_downloads_reference_public_pdfs(self):
        parser = _HrefCollector()
        parser.feed((ROOT / "education.html").read_text(encoding="utf-8"))
        filenames = ("iao-water-curriculum.pdf", "lahaina-school-curriculum.pdf",
                     "hawaii-water-energy-curriculum.pdf")
        for name in filenames:
            with self.subTest(file=name):
                self.assertIn(f"site/assets/curriculum/{name}", parser.hrefs)
                self.assertTrue((ROOT / "assets" / "curriculum" / name).read_bytes().startswith(b"%PDF-"))

    def test_civic_recolor_preserves_frontdoor_documents(self):
        source = (ROOT / "education.html").read_bytes()
        self.assertIn(b"standalone-aurora", source[:400])
        with TemporaryDirectory() as root:
            for name in ("index.html", "education.html"):
                (Path(root) / name).write_bytes(source)
            (Path(root) / "reports.html").write_text(
                "<!doctype html><html><head><title>Civic reports</title></head><body><h1>Civic reports</h1></body></html>",
                encoding="utf-8",
            )
            recolor_tree(root)
            for name in ("index.html", "education.html"):
                self.assertEqual((Path(root) / name).read_bytes(), source)
            self.assertIn("legibility_fix.css", (Path(root) / "reports.html").read_text(encoding="utf-8"))

    def test_public_root_pages_do_not_link_to_private_launcher(self):
        for name in ("grants.html", "platform.html"):
            with self.subTest(page=name):
                source = (ROOT / name).read_text(encoding="utf-8")
                parser = _HrefCollector()
                parser.feed(source)
                self.assertNotIn("go.html", parser.hrefs)
                self.assertIn("site/index.html", parser.hrefs)


if __name__ == "__main__":
    unittest.main()
