from html.parser import HTMLParser
from pathlib import Path

PAGE = (
    Path(__file__).resolve().parents[1]
    / "king_public_src"
    / "civic"
    / "templates"
    / "mauios-gov"
    / "MauiOS Government OS.html"
)


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.items.append((" ".join(" ".join(self._text).split()), self._href))
            self._href = None
            self._text = []


def test_civic_reference_cards_use_public_routes_on_every_host():
    parser = Anchors()
    parser.feed(PAGE.read_text(encoding="utf-8"))
    expected = {
        "Charter Explainer": "https://12sgi.com/king/charter-explainer.html",
        "Charter Map": "https://12sgi.com/king/charter-map.html",
        "County Audit": "https://12sgi.com/king/county-audit.html",
        "govOS Plans": "https://12sgi.com/king/govos_signup.html",
    }

    for label, href in expected.items():
        matches = [
            (text, target) for text, target in parser.items if text.startswith(label)
        ]
        assert len(matches) == 1, f"expected one {label} card, found {len(matches)}"
        assert matches[0][1] == href
