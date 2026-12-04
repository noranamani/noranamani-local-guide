"""GA4 production-only installation and private calculator contract."""
import shutil
import subprocess
import unittest
from pathlib import Path

from localguide.analytics import GA4_ID, GA4_TAG, analytics_tag, without_approved_analytics
from localguide.core import GuideError, now_jst
from localguide.search_console import SEARCH_CONSOLE_FILE, SEARCH_CONSOLE_CONTENT
from localguide.site import create_files, Document

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://harima-yorimichi.pages.dev"


class AnalyticsTests(unittest.TestCase):
    def test_production_all_content_except_budget_and_owner_file(self):
        files, _ = create_files(ROOT, now_jst())
        self.assertEqual(GA4_ID, "G-MZ1SH2N3JH")
        self.assertEqual(files[SEARCH_CONSOLE_FILE], SEARCH_CONSOLE_CONTENT)
        self.assertNotIn("googletagmanager", files["travel-budget.html"])
        self.assertNotIn("gtag", files["travel-budget.js"])
        for name, content in files.items():
            if not name.endswith(".html") or name == SEARCH_CONSOLE_FILE:
                continue
            with self.subTest(name=name):
                self.assertEqual(content.count(GA4_TAG), 0 if name == "travel-budget.html" else 1)
                parser = Document()
                parser.feed(without_approved_analytics(content, SITE, name))
                parser.close()
                self.assertFalse(parser.errors)
        self.assertIn("Google Analyticsオプトアウトアドオン", files["about.html"])
        self.assertIn("旅行費用計算ツールのページにはGoogle Analyticsタグを設置せず", files["about.html"])
        self.assertNotIn("google", files["sitemap.xml"].lower())

    def test_no_arbitrary_tag_or_wrong_origin(self):
        html = "<html><head>" + GA4_TAG + "</head><body></body></html>"
        self.assertEqual(without_approved_analytics(html, SITE, "index.html"),
                         "<html><head></head><body></body></html>")
        for origin in (None, "https://example.com", "https://preview.harima-yorimichi.pages.dev"):
            self.assertEqual(analytics_tag(origin, "index.html"), "")
            with self.assertRaises(GuideError):
                without_approved_analytics(html, origin, "index.html")
        for name in ("travel-budget.html", SEARCH_CONSOLE_FILE):
            self.assertEqual(analytics_tag(SITE, name), "")
            with self.assertRaises(GuideError):
                without_approved_analytics(html, SITE, name)
        for changed in (html.replace(GA4_TAG, ""), html.replace(GA4_TAG, GA4_TAG * 2),
                        html.replace(GA4_ID, "G-ABCDEFGHIJ"), html.replace("</head>", "</head>" + GA4_TAG)):
            with self.assertRaises(GuideError):
                without_approved_analytics(changed, SITE, "index.html")
        parser = Document()
        parser.feed(without_approved_analytics(html.replace("</body>", "<script>alert(1)</script></body>"), SITE, "index.html"))
        self.assertTrue(parser.errors)

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_actual_js_queues_one_config_only_on_production(self):
        code = GA4_TAG.split("<script>\n", 1)[1].split("</script>", 1)[0]
        import json
        js = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const run = origin => {
  const appended = [];
  const ctx = {location:{origin}, document:{createElement:()=>({}),head:{appendChild:x=>appended.push(x)}}};
  ctx.window = ctx;
  vm.runInNewContext(CODE,ctx);
  return {ctx,appended};
};
const good = run("https://harima-yorimichi.pages.dev");
const calls = Array.from(good.ctx.dataLayer, x=>Array.from(x));
assert.equal(calls.length,2);
assert.equal(calls[1][0],"config");
assert.equal(calls[1][1],"G-MZ1SH2N3JH");
assert.equal(calls[1][2].allow_google_signals,false);
assert.equal(calls[1][2].allow_ad_personalization_signals,false);
assert.equal(good.appended.length,1);
assert.equal(good.appended[0].src,"https://www.googletagmanager.com/gtag/js?id=G-MZ1SH2N3JH");
for (const host of ["https://preview.harima-yorimichi.pages.dev","http://harima-yorimichi.pages.dev","https://example.com"]) {
  const other = run(host);
  assert.equal(other.appended.length,0);
  assert.equal(other.ctx.dataLayer,undefined);
}
"""
        proc = subprocess.run(["node", "-e", js.replace("CODE", json.dumps(code))], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
