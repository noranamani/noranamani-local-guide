from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from localguide.core import now_jst
from localguide.missing_page import NOT_FOUND
from localguide.site import create_files
from scripts import live_site_probe as probe

ROOT = Path(__file__).resolve().parents[1]


class MissingPageTests(TestCase):
    def test_only_use_known_destinations_off_the_sitemap(self):
        files, _ = create_files(ROOT, now_jst())
        self.assertEqual(files['404.html'], NOT_FOUND)
        self.assertNotIn('/404', files['sitemap.xml'])
        self.assertIn('name="robots" content="noindex,follow"', NOT_FOUND)
        self.assertNotRegex(NOT_FOUND, r'<script|canonical|iframe|<form|<img|http-equiv|google|rakuten')
        self.assertEqual(probe.local_reference_errors('/bad/deep/path', NOT_FOUND, set(files)), [])
        self.assertEqual(probe.url_path('404.html'), probe.MISSING_ROUTE)

    def test_live_requires_404_only_on_reserved_probe_path(self):
        path = probe.MISSING_ROUTE
        def response(url, code):
            return HTTPError(url, code, 'status', {'Content-Type': 'text/html'}, BytesIO(NOT_FOUND.encode()))
        for target, code in [(path, 200), ('/', 404), (path, 403), (path + '/redirected', 404)]:
            with self.subTest(target=target, code=code), patch.object(probe, 'urlopen') as remote:
                error = response(probe.BASE + target, code)
                if code == 200:
                    remote.return_value = error
                else:
                    remote.side_effect = error
                with self.assertRaises((ValueError, HTTPError)):
                    probe.fetch('/' if target == '/' else path)
                error.close()
        with patch.object(probe, 'urlopen', side_effect=response(probe.BASE + path, 404)):
            self.assertEqual(probe.fetch(path)[0], NOT_FOUND.encode())

    def test_live_body_mismatch_raises_finding(self):
        with TemporaryDirectory() as tmp:
            docs = Path(tmp) / 'docs'
            docs.mkdir()
            (docs / '404.html').write_bytes(NOT_FOUND.encode())
            names = {'404.html', 'index.html', 'travel-budget.html', 'about.html'}
            def result(t):
                return probe.check('404.html', tmp, names, lambda _: (t.encode(), {'Content-Type': 'text/html'}))
            self.assertEqual(result(NOT_FOUND), [])
            self.assertTrue(result(NOT_FOUND.replace('404', '200')))
            self.assertTrue(result(NOT_FOUND.replace('</body>', '<script>bad</script></body>')))
            self.assertTrue(result(NOT_FOUND.replace('noindex', 'index')))
