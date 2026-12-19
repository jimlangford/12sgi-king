import json
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from watchers import deploy_elementlotus_wp  # noqa: E402


class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.extend(value for key, value in attrs if key == "href" and value)


class TestDeployElementLotusWp(unittest.TestCase):
    def test_rewrite_url_preserves_wordpress_and_static_boundaries(self):
        self.assertEqual(deploy_elementlotus_wp.rewrite_url('index.html'), '/')
        self.assertEqual(deploy_elementlotus_wp.rewrite_url('about.html'), '/about/')
        self.assertEqual(deploy_elementlotus_wp.rewrite_url('partner.html'), '/partner/')
        self.assertEqual(deploy_elementlotus_wp.rewrite_url('studio.html'), '/studio/')
        self.assertEqual(deploy_elementlotus_wp.rewrite_url('games/'), 'https://12sgi.com/games/')
        self.assertEqual(
            deploy_elementlotus_wp.rewrite_url('games/mahjong_crosswalk.html'),
            'https://12sgi.com/games/mahjong_crosswalk.html',
        )
        self.assertEqual(
            deploy_elementlotus_wp.rewrite_url('../site/games/mahjong_crosswalk.html'),
            'https://12sgi.com/games/mahjong_crosswalk.html',
        )
        self.assertEqual(
            deploy_elementlotus_wp.rewrite_url('../govos-shell.js'),
            'https://12sgi.com/govos-shell.js',
        )
        self.assertEqual(
            deploy_elementlotus_wp.rewrite_url('reports.html'),
            'https://12sgi.com/reports.html',
        )
        self.assertEqual(
            deploy_elementlotus_wp.rewrite_url('https://elementlotus.com/join/'),
            'https://elementlotus.com/join/',
        )

    def test_navigation_fragment_has_grouped_public_paths(self):
        navigation = deploy_elementlotus_wp.build_navigation_fragment()
        self.assertIn('<nav class="nav" aria-label="Primary">', navigation)
        self.assertIn('<details><summary>Explore</summary>', navigation)
        self.assertIn('https://12sgi.com/games/', navigation)
        self.assertIn('href="/membership/"', navigation)
        self.assertIn('href="/my-account/"', navigation)
        self.assertIn('href="/studio/"', navigation)
        self.assertNotIn('/king/', navigation)
        self.assertNotIn('/owner', navigation.lower())

    def test_wordpress_fragment_does_not_duplicate_theme_header_or_load_private_shell(self):
        source = (
            '<!doctype html><html><head><title>Sample</title>'
            '<meta name="description" content="desc"></head><body>'
            '<header><nav>Duplicate</nav></header><main><h1>Content</h1></main>'
            '<footer>Duplicate footer</footer><a class="skip-link" href="#main-content">Skip</a>'
            '<script src="../govos-shell.js" defer></script></body></html>'
        )
        fragment = deploy_elementlotus_wp.build_page_fragment(
            "sample.html", "/sample/", "default", source
        )["fragment"]
        self.assertIn("Content", fragment)
        self.assertNotIn("Duplicate", fragment)
        self.assertNotIn("govos-shell.js", fragment)
        self.assertNotIn("<main", fragment)
        self.assertNotIn("skip-link", fragment)

    def test_generated_bundle_links_resolve_to_preserved_routes_or_public_bridge(self):
        tracked = ROOT / 'content' / 'wordpress' / 'element_lotus'
        html_names = [page['output'] for page in deploy_elementlotus_wp.PAGES]
        html_names.append('primary-navigation.html')
        allowed_routes = set(deploy_elementlotus_wp.LEGACY_WORDPRESS_ROUTES)
        for name in html_names:
            markup = (tracked / name).read_text(encoding='utf-8')
            parser = LinkCollector()
            parser.feed(markup)
            with self.subTest(name=name):
                self.assertNotIn('king.tail', markup)
                self.assertNotIn('localhost', markup)
                self.assertNotIn('/api/v2/civic/', markup)
                self.assertNotIn('govos-shell.js', markup)
                self.assertNotIn('href="../', markup)
                for href in parser.hrefs:
                    parsed = urlsplit(href)
                    if parsed.scheme in {'http', 'https'} and parsed.hostname not in {
                        'elementlotus.com', 'www.elementlotus.com'
                    }:
                        continue
                    path = parsed.path or '/'
                    if path.startswith('/'):
                        self.assertIn(path, allowed_routes, f'{name}: {href}')

    def test_prefix_css_scopes_root_and_media_rules(self):
        css = ':root{--gold:#fff} html,body{margin:0} a,.card{color:gold}@media (max-width:600px){body{padding:0}}'
        scoped = deploy_elementlotus_wp.prefix_css(css)
        self.assertIn('.element-lotus-shell{--gold:#fff}', scoped)
        self.assertIn('.element-lotus-shell{margin:0}', scoped)
        self.assertIn('.element-lotus-shell a, .element-lotus-shell .card{color:gold}', scoped)
        self.assertIn('@media (max-width:600px){.element-lotus-shell{padding:0}', scoped)

    def test_build_writes_manifest_fragments_and_scoped_css(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / 'src'
            out = base / 'out'
            src.mkdir()
            (src / 'studio.css').write_text(':root{--bg:#000} body{margin:0}', encoding='utf-8')
            sample = (
                '<!doctype html><html><head><title>Sample</title>'
                '<meta name="description" content="desc"></head>'
                '<body><div class="shell"><a href="games/">Games</a>'
                '<a href="about.html">About</a><a href="reports.html">Reports</a></div></body></html>'
            )
            for page in deploy_elementlotus_wp.PAGES:
                markup = sample
                if page['slug'] == '/contact/':
                    markup = sample.replace('</body>', '<section class="section panel"><h2>Send a public inquiry</h2>'
                                            '<a href="/contact/#public-inquiry">Send an inquiry</a></section></body>')
                (src / page['source']).write_text(markup, encoding='utf-8')
            manifest = deploy_elementlotus_wp.build(src_dir=src, out_dir=out)
            self.assertEqual(len(manifest['pages']), len(deploy_elementlotus_wp.PAGES))
            self.assertIn('/partner/', [page['slug'] for page in manifest['pages']])
            self.assertIn('/studio/', [page['slug'] for page in manifest['pages']])
            fragment = (out / 'front-page.html').read_text(encoding='utf-8')
            self.assertIn('https://12sgi.com/games/', fragment)
            self.assertIn('/about/', fragment)
            self.assertIn('https://12sgi.com/reports.html', fragment)
            contact = (out / 'contact.html').read_text(encoding='utf-8')
            self.assertLess(contact.index('<!-- /wp:html -->'), contact.index('<!-- wp:jetpack/contact-form'))
            self.assertIn('<!-- wp:jetpack/input {"type":"textarea"} /-->', contact)
            self.assertNotIn('href="/contact/#public-inquiry"', contact)
            self.assertFalse(any(line != line.rstrip() for line in fragment.splitlines()))
            css_out = (out / 'additional-css.css').read_text(encoding='utf-8')
            self.assertIn('.element-lotus-shell{--bg:#000}', css_out)
            self.assertIn('.element-lotus-shell{margin:0}', css_out)
            saved_manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(saved_manifest['pages'][0]['output'], 'front-page.html')
            self.assertEqual(saved_manifest['source'], 'element_lotus_public/')
            self.assertTrue((out / 'primary-navigation.html').is_file())
            self.assertTrue((out / 'INSTALLATION.md').is_file())

    def test_contact_fragment_uses_native_jetpack_form_and_explicit_games_links(self):
        contact = (ROOT / 'element_lotus_public' / 'contact.html').read_text(encoding='utf-8')
        fragment = deploy_elementlotus_wp.build_page_fragment(
            'contact.html', '/contact/', 'default', contact
        )['fragment']
        self.assertIn('wp:jetpack/contact-form', fragment)
        self.assertIn('wp:jetpack/field-email', fragment)
        self.assertNotIn('Open the contact form', fragment)
        self.assertIn('href="https://elementlotus.com/membership/"', fragment)
        self.assertIn('href="/my-account/"', fragment)
        self.assertNotIn('/join/', fragment)
        home = (ROOT / 'element_lotus_public' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('Open SAGE learning', home)
        self.assertNotIn('/join/', home)
        self.assertNotIn('href="/join/"', deploy_elementlotus_wp.build_navigation_fragment())
        self.assertIn('/join/', deploy_elementlotus_wp.LEGACY_WORDPRESS_ROUTES)

    def test_public_pages_send_visitors_to_membership_and_sign_in(self):
        """The Join page on elementlotus.com is under review, so no public page links to it."""
        for name in ('about', 'civic', 'contact', 'films', 'index', 'login', 'music', 'partner', 'studio'):
            with self.subTest(page=name):
                page = (ROOT / 'element_lotus_public' / f'{name}.html').read_text(encoding='utf-8')
                nav = page.split('aria-label="Primary"', 1)[1].split('</nav>', 1)[0]
                self.assertNotIn('/join/', page)
                self.assertIn('href="https://elementlotus.com/membership/"', nav)
                self.assertIn('href="login.html"', nav)

    def test_checked_in_bundle_matches_current_public_shell(self):
        tracked = ROOT / 'content' / 'wordpress' / 'element_lotus'
        with tempfile.TemporaryDirectory() as tmp:
            manifest = deploy_elementlotus_wp.build(out_dir=Path(tmp))
            tracked_files = {'additional-css.css', 'manifest.json', 'primary-navigation.html', 'INSTALLATION.md'}
            tracked_files.update(page['output'] for page in manifest['pages'])
            for name in sorted(tracked_files):
                with self.subTest(name=name):
                    generated = (Path(tmp) / name).read_text(encoding='utf-8')
                    committed = (tracked / name).read_text(encoding='utf-8')
                    if name == 'manifest.json':
                        generated_json = json.loads(generated)
                        committed_json = json.loads(committed)
                        generated_json['source'] = committed_json.get('source')
                        generated_json['output'] = committed_json.get('output')
                        generated = json.dumps(generated_json, indent=2, ensure_ascii=False) + '\n'
                        committed = json.dumps(committed_json, indent=2, ensure_ascii=False) + '\n'
                    self.assertEqual(
                        generated,
                        committed,
                        f"{name} is out of sync with element_lotus_public/. Run "
                        "python watchers/deploy_elementlotus_wp.py "
                        "and re-apply the bundle in WordPress.",
                    )


if __name__ == '__main__':
    unittest.main()
