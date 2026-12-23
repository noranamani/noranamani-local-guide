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
    def test_site_name_and_visible_trails_are_limited_to_indexable_pages_without_new_scripts(self):
        files, _ = create_files(ROOT, now_jst())
        home = files["index.html"]
        self.assertIn('itemprop="name" content="はりまよりみち"', home)
        self.assertIn('itemprop="url" href="' + SITE + '/"', home)
        self.assertIn('property="og:image" content="' + SITE + '/harima-hero-photo.webp"', home)
        self.assertIn("harima-hero-photo.webp", files)
        for name, content in files.items():
            if not name.endswith(".html") or name.startswith("google"):
                continue
            indexed = 'name="robots" content="index,follow"' in content
            article = name.startswith("trip-") and indexed
            self.assertEqual(content.count('property="og:url"'), int(indexed))
            self.assertEqual(content.count('itemtype="https://schema.org/WebSite"'), int(name == "index.html"))
            self.assertEqual(content.count('itemtype="https://schema.org/BreadcrumbList"'), int(article))
            self.assertNotIn('application/ld+json', content)
            if article:
                self.assertEqual(content.count('itemtype="https://schema.org/ListItem"'), 2)
                for i, path in enumerate(("/", "/travel"), 1):
                    self.assertIn(f'itemprop="position" content="{i}"', content)
                    self.assertIn(f'itemprop="item" href="{SITE}{path}"', content)
                self.assertIn('itemprop="name">ホーム</span>', content)
                self.assertIn('itemprop="name">家族旅行</span>', content)

    def test_production_all_content_except_budget_missing_and_owner_file(self):
        files, _ = create_files(ROOT, now_jst())
        self.assertEqual(GA4_ID, "G-MZ1SH2N3JH")
        self.assertEqual(files[SEARCH_CONSOLE_FILE], SEARCH_CONSOLE_CONTENT)
        self.assertNotIn("googletagmanager", files["travel-budget.html"])
        # Stay compatible with the existing public diagnostic until its
        # stricter measurement-ID boundary check has also been deployed.
        self.assertNotRegex(files["travel-budget.html"], r"(?i)G-[A-Z0-9]{6,16}\b")
        self.assertNotIn("gtag", files["travel-budget.js"])
        for name, content in files.items():
            if not name.endswith(".html") or name == SEARCH_CONSOLE_FILE:
                continue
            with self.subTest(name=name):
                self.assertEqual(content.count(GA4_TAG), 0 if name in {"travel-budget.html", "404.html"} else 1)
                parser = Document()
                parser.feed(without_approved_analytics(content, SITE, name))
                parser.close()
                self.assertFalse(parser.errors)
        self.assertIn("Google Analyticsオプトアウトアドオン", files["about.html"])
        self.assertIn("広告URL全文・計算入力値・予約内容は含めません", files["about.html"])
        self.assertNotIn("travel_budget_open", files["travel-budget.html"])
        self.assertNotIn("affiliate_click", files["travel-budget.html"])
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
        for name in ("travel-budget.html", "404.html", SEARCH_CONSOLE_FILE):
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
  const appended = [], listeners = {};
  const ctx = {URL,location:{origin}, document:{createElement:()=>({}),head:{appendChild:x=>appended.push(x)},addEventListener:(name,fn,options)=>{assert.equal(options.passive,true);assert.equal(listeners[name],undefined);listeners[name]=fn;}}};
  ctx.window = ctx;
  vm.runInNewContext(CODE,ctx);
  return {ctx,appended,listeners};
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
const affiliate = "https://hb.afl.rakuten.co.jp/hgc/example/?pc=example";
const click = (href, {sponsored=true,inside=true,image=false,trusted=true,prevented=false}={}) => {
  const link = {href,relList:{contains:x=>sponsored&&x==="sponsored"},closest:x=>inside&&x===".travel-booking-reference",querySelector:x=>image&&x==="img"};
  good.listeners.click({target:{closest:()=>link},isTrusted:trusted,defaultPrevented:prevented});
};
click(affiliate);
click(affiliate,{image:true});
click(affiliate,{inside:false});
click(affiliate,{sponsored:false});
click(affiliate,{trusted:false});
click(affiliate,{prevented:true});
click("https://hb.afl.rakuten.co.jp.example.com/hgc/example/");
click("https://hb.afl.rakuten.co.jp/hsc/example/");
click("https://travel.rakuten.co.jp/yado/hyogo/");
click("https://example.org/");
click("https://example.org/travel-budget");
click("/travel-budget-other");
click("/travel-budget.html#example");
click("/travel-budget");
const events = Array.from(good.ctx.dataLayer, x=>Array.from(x)).slice(2);
assert.equal(events.length,4);
assert.equal(JSON.stringify(events[0]),JSON.stringify(["event","affiliate_click",{item_category:"travel_lodging",link_placement:"travel_lodging:text"}]));
assert.equal(JSON.stringify(events[1]),JSON.stringify(["event","affiliate_click",{item_category:"travel_lodging",link_placement:"travel_lodging:image"}]));
assert.equal(JSON.stringify(events[2]),JSON.stringify(["event","travel_budget_open"]));
assert.equal(JSON.stringify(events[3]),JSON.stringify(["event","travel_budget_open"]));
for (const host of ["https://preview.harima-yorimichi.pages.dev","http://harima-yorimichi.pages.dev","https://example.com"]) {
  const other = run(host);
  assert.equal(other.appended.length,0);
  assert.equal(other.ctx.dataLayer,undefined);
  assert.equal(other.listeners.click,undefined);
}
"""
        proc = subprocess.run(["node", "-e", js.replace("CODE", json.dumps(code))], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
