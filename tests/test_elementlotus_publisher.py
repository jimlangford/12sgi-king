import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services import elementlotus_publisher as publisher


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


class ElementLotusPublisherHoldTests(unittest.TestCase):
    def test_preview_and_publish_leave_held_partner_page_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory)
            pages = []
            for index, slug in enumerate(sorted(publisher.ALLOWED)):
                output = f"page-{index}.html"
                (package / output).write_text(f"new content {slug}", encoding="utf-8")
                pages.append({"slug": slug, "title": slug, "output": output})
            (package / "manifest.json").write_text(json.dumps({"pages": pages}), encoding="utf-8")

            with patch.object(publisher, "PACKAGE", package):
                preview = publisher.preview()
                self.assertEqual(preview["held"], ["/partner/"])
                self.assertEqual(preview["count"], len(publisher.ALLOWED) - 1)
                self.assertNotIn("/partner/", {page["slug"] for page in preview["pages"]})

                with tempfile.TemporaryDirectory() as data_dir:
                    db_path = Path(data_dir) / "publisher.sqlite3"
                    with (
                        patch.object(publisher, "DB", db_path),
                        patch.object(publisher, "get_token", return_value=None),
                    ):
                        status = publisher.status()
                    self.assertEqual(status["held_scope"], ["/partner/"])
                    self.assertNotIn("/partner/", status["scope"])

                    page_ids = {}
                    get_slugs = []

                    def fake_get(_url, _headers, params=None):
                        slug = params["slug"]
                        get_slugs.append(slug)
                        page_id = len(page_ids) + 1
                        page_ids[page_id] = slug
                        return _Response([{
                            "id": page_id,
                            "slug": slug,
                            "status": "publish",
                            "title": {"raw": "Original title"},
                            "content": {"raw": "original content"},
                        }])

                    def fake_put(url, _headers, payload):
                        page_id = int(url.rsplit("/", 1)[-1])
                        return _Response({
                            "slug": page_ids[page_id],
                            "content": {"raw": payload["content"]},
                        })

                    with (
                        patch.object(publisher, "DB", db_path),
                        patch.object(publisher, "_credentials", return_value=("https://elementlotus.com/wp-json/wp/v2/", "Basic test")),
                        patch.object(publisher, "_get", side_effect=fake_get),
                        patch.object(publisher, "_put", side_effect=fake_put),
                        patch.object(publisher, "_verify_contact"),
                    ):
                        result = publisher.publish("held-partner-regression")
                        published_slugs = get_slugs.copy()
                        get_slugs.clear()
                        scoped = publisher.publish("contact-regression", only="/contact/")

                    self.assertEqual(result["status"], "complete")
                    self.assertNotIn("partner", published_slugs)
                    self.assertEqual(len(result["pages"]), len(publisher.ALLOWED) - 1)
                    self.assertEqual(get_slugs, ["contact"])
                    self.assertEqual([page["slug"] for page in scoped["pages"]], ["/contact/"])

    def test_contact_requires_a_real_same_site_post_form(self):
        form = ('<form method="post" action="/contact/#response"><input type="text" required>'
                '<input type="email" required><textarea required></textarea><button>Send</button></form>')
        parser = publisher._ContactForm()
        parser.feed('<a href="/contact/">Open the contact form</a>')
        self.assertFalse(parser.ready)
        parser.feed(form.replace('/contact/#response', 'https://elsewhere.invalid/contact/'))
        self.assertFalse(parser.ready)
        parser.feed(form)
        self.assertTrue(parser.ready)


if __name__ == "__main__":
    unittest.main()
