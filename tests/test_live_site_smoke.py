"""Offline contract for the complete Cloudflare delivery smoke."""
import json
from pathlib import Path
import tempfile
import unittest

from scripts.live_site_probe import (
    BASE, PAGES, MAX_ATTEMPTS, RETRY_SECONDS, check, evaluate, inventory, local_reference_errors, url_path,
)


class LiveSiteSmokeTests(unittest.TestCase):
    def test_current_winter_and_lodging_paths_are_checked_in_actual_html(self):
        from scripts import live_site_probe as probe
        from tempfile import TemporaryDirectory
        from pathlib import Path
        for name, panel in (("index.html", '<a href="official-events.html#winter-plan">冬</a>'),
                            ("official-events.html", '<section class="notice" aria-labelledby="winter-plan">冬</section>'),
                            ("travel-budget.html", '<details id="budget-destinations">宿</details>')):
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "docs").mkdir()
                meta = '<meta name="robots" content="noindex,follow">'
                (root / "docs" / name).write_text(meta + panel, encoding="utf-8")
                errors = probe.check(name, root, set(), loader=lambda _: (meta.encode(), {"Content-Type": "text/html"}))
                self.assertIn("季節案内・宿泊導線", str(errors))

    def page(self, route):
        return ('<html><head><title>はりまよりみち</title>'
                '<meta name="robots" content="noindex,follow"></head><body>'
                + " ".join(PAGES.get(route, ())) + '</body></html>')

    def test_cloudflare_deploy_delay_window_is_several_minutes(self):
        self.assertGreaterEqual((MAX_ATTEMPTS - 1) * RETRY_SECONDS, 180)
        self.assertLess((MAX_ATTEMPTS - 1) * RETRY_SECONDS, 420)

    def test_existing_five_page_rules_and_noindex(self):
        for route in PAGES:
            with self.subTest(route=route):
                self.assertEqual(evaluate(route, self.page(route), {}), [])
        self.assertTrue(evaluate("/travel.html",
                                 self.page("/travel.html").replace(
                                     "noindex,follow", "index,follow"), {}))
        self.assertTrue(evaluate("/travel.html",
                                 self.page("/travel.html").replace(
                                     "trip-himeji-ako-family-one-night.html", ""), {}))
        self.assertTrue(evaluate("/", self.page("/"), {"X-Robots-Tag": "index,follow"}))
        self.assertEqual(evaluate("/", self.page("/"), {"X-Robots-Tag": "noindex"}), [])
        self.assertEqual(BASE, "https://harima-yorimichi.pages.dev")

    def test_indexed_page_has_matching_meta_canonical_and_no_block_header(self):
        canonical = "https://harima-yorimichi.pages.dev/"
        html = ('<html><head><meta name="robots" content="index,follow">'
                '<link rel="canonical" href="' + canonical + '"></head>'
                '<body>はりまよりみち</body></html>')
        self.assertEqual(evaluate("/", html, {}, "index,follow", canonical), [])
        self.assertTrue(evaluate("/", html, {"X-Robots-Tag": "noindex"},
                                 "index,follow", canonical))
        self.assertTrue(evaluate("/", html.replace("index,follow", "noindex,follow"),
                                 {}, "index,follow", canonical))
        self.assertTrue(evaluate("/", html.replace(canonical, canonical + "index.html"),
                                 {}, "index,follow", canonical))

    def test_manifest_identifies_all_public_assets_and_rejects_invalid_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            names = ["index.html", "styles.css", "official-events.html",
                     "travel.html", "travel-budget.html", "travel-budget.js", "nearby.html", "places.html",
                     "nearby-hero.webp", "_headers"]
            for name in names:
                (docs / name).write_text("fixture", encoding="utf-8")
            manifest = docs / ".guide-manifest.json"
            manifest.write_text(json.dumps({"files": names}), encoding="utf-8")
            self.assertEqual(len(inventory(t)), len(names) - 1)
            manifest.write_text(json.dumps({"files": names + ["index.html"]}))
            with self.assertRaises(ValueError):
                inventory(t)
            manifest.write_text(json.dumps({"files": ["index.html", "styles.css"]}))
            with self.assertRaises(ValueError):
                inventory(t)

    def test_internal_links_checked_without_fetching_any_external_domains(self):
        html = ('<a href="nearby.html#gongen-park">nearby</a>'
                '<link href="styles.css" rel="stylesheet">'
                '<img src="nearby-hero.webp">'
                '<a href="https://www.city.kakogawa.lg.jp/events">city</a>'
                '<img src="https://hbb.afl.rakuten.co.jp/hgb/sample">ad</a>')
        expected = {"index.html", "nearby.html", "styles.css", "nearby-hero.webp"}
        self.assertEqual(local_reference_errors("/", html, expected), [])
        self.assertTrue(local_reference_errors(
            "/", html.replace("nearby-hero.webp", "lost.webp"), expected))

    def test_cloudflare_clean_routes_resolve_only_known_html(self):
        expected = {"index.html", "nearby.html", "travel-budget.html", "styles.css"}
        html = ('<link rel="canonical" href="' + BASE + '/nearby">'
                '<a href="/travel-budget?x=1#total">budget</a>'
                '<a href="nearby.html">legacy</a>')
        self.assertEqual(local_reference_errors("/nearby.html", html, expected), [])
        for missing in ("missing", "styles", "nearby.css", "nearby/"):
            with self.subTest(missing=missing):
                self.assertTrue(local_reference_errors(
                    "/", '<a href="/' + missing + '">bad</a>', expected))

    def test_budget_title_follows_generated_page_and_requires_current_controls(self):
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            name = "travel-budget.html"
            page = self.page("/travel-budget.html").replace(
                "<title>はりまよりみち</title>", "<title>現在の旅行費用計算タイトル</title>")
            (docs / name).write_text(page, encoding="utf-8")
            def inspect(html):
                return check(name, t, {name}, lambda _: (html.encode(), {"Content-Type": "text/html"}))
            self.assertEqual(inspect(page), [])
            self.assertTrue(any("公開タイトル" in e for e in inspect(
                page.replace("現在の旅行費用計算タイトル", "古い名称"))))
            self.assertTrue(any("主要な表示内容" in e for e in inspect(
                page.replace('id="budget-room-limit"', ""))))

    def test_nearby_current_cards_and_home_preview_must_match(self):
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            for route, name, cls, attr in (
                    ("/", "index.html", "nearby-preview-card", ""),
                    ("/nearby.html", "nearby.html", "nearby-card", ' id="park"')):
                with self.subTest(name=name):
                    card = '<article class="card ' + cls + '"' + attr + '><p>確認後の本文</p></article>'
                    page = self.page(route).replace("</body>", card + "</body>")
                    (docs / name).write_text(page, encoding="utf-8")
                    def inspect(html):
                        return check(name, t, {name}, lambda _: (html.encode(), {"Content-Type": "text/html"}))
                    self.assertEqual(inspect(page), [])
                    for remote in (page.replace("確認後の本文", "古い本文"), page.replace(card, ""),
                                   page.replace(card, card + card)):
                        self.assertTrue(any("近場施設カード" in e for e in inspect(remote)))

    def test_trip_related_section_requires_matching_live_markup(self):
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            name = "trip-example.html"
            section = ('<section class="notice" aria-labelledby="related-travel-title">'
                       '<h2 id="related-travel-title">ほかの家族旅行プランも比較する</h2>'
                       '<ul><li><a href="trip-other.html">別の旅行</a></li></ul>'
                       '<p><a href="travel-budget.html">旅行費用を2案で比較する</a></p></section>')
            page = self.page("/trip-example.html").replace("</body>", section + "</body>")
            (docs / name).write_text(page, encoding="utf-8")
            expected = {name, "trip-other.html", "travel-budget.html"}
            def inspect(html):
                return check(name, t, expected, lambda _: (html.encode(), {"Content-Type": "text/html"}))
            self.assertEqual(inspect(page), [])
            for remote in (page.replace(section, ""), page.replace("別の旅行", "古い内容"),
                           page.replace(section, section + section)):
                self.assertTrue(any("関連記事の公開内容" in e for e in inspect(remote)))

    def test_stay_notice_estimate_and_budget_links_are_verified_in_one_request(self):
        name = "trip-example.html"
        intro = '<section class="notice"><h2>掲載状況</h2><p>1月4日まで休館</p></section>'
        link = '<a href="#stay-six">日程と費用の確認へ</a>'
        panel = '<section id="stay-six" class="notice"><p>大人2人 400円</p></section>'
        meal = '<a href="travel-budget.html#budget-breakfast">朝食付き</a>'
        previous = self.page("/" + name).replace("</body>", meal + "</body>")
        current = previous.replace(meal, intro + link + panel + meal)
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            expected = {name, "travel-budget.html"}

            def inspect(local, served):
                (docs / name).write_text(local, encoding="utf-8")
                routes = []

                def load(route):
                    routes.append(route)
                    return served.encode(), {"Content-Type": "text/html"}

                result = check(name, t, expected, load)
                self.assertEqual(routes, [url_path(name)])
                return result

            self.assertEqual(inspect(previous, previous), [])
            self.assertEqual(inspect(current, current), [])
            self.assertEqual(inspect(current, current.replace(
                "</body>", "<script>/* edge */</script></body>")), [])
            for remote in (previous, current.replace("1月4日", "1月5日"),
                           current.replace("400円", "500円"), current.replace(link, ""),
                           current.replace(panel, ""), current.replace(panel, panel + panel),
                           current.replace(meal, "")):
                with self.subTest(remote=remote):
                    self.assertIn("6人分の試算", str(inspect(current, remote)))
            self.assertIn("6人分の試算", str(inspect(previous, current)))

    def test_owner_file_is_checked_as_an_exact_static_asset(self):
        from localguide.search_console import SEARCH_CONSOLE_FILE, SEARCH_CONSOLE_CONTENT
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            content = SEARCH_CONSOLE_CONTENT.encode("utf-8")
            (docs / SEARCH_CONSOLE_FILE).write_bytes(content)
            expected = {SEARCH_CONSOLE_FILE}
            self.assertEqual(check(SEARCH_CONSOLE_FILE, t, expected,
                                   lambda _: (content, {"Content-Type": "text/html"})), [])
            self.assertTrue(check(SEARCH_CONSOLE_FILE, t, expected,
                                  lambda _: (b"<html>fallback</html>", {"Content-Type": "text/html"})))

    def test_response_content_types_and_byte_checks(self):
        with tempfile.TemporaryDirectory() as t:
            docs = Path(t) / "docs"
            docs.mkdir()
            css = b"body { color: black; }"
            html = self.page("/").encode()
            (docs / "index.html").write_bytes(html)
            (docs / "styles.css").write_bytes(css)
            expected = {"index.html", "styles.css"}
            def ok(path):
                return (html, {"Content-Type": "text/html"}) if path == "/" else (
                    css, {"Content-Type": "text/css"})
            self.assertEqual(check("index.html", t, expected, ok), [])
            self.assertEqual(check("styles.css", t, expected, ok), [])
            self.assertTrue(check("styles.css", t, expected,
                                  lambda _: (b"changed", {"Content-Type": "text/css"})))
            self.assertTrue(check("index.html", t, expected,
                                  lambda _: (html, {"Content-Type": "text/plain"})))
            script = b'"use strict";'
            (docs / "travel-budget.js").write_bytes(script)
            expected.add("travel-budget.js")
            for mime in ("application/javascript", "text/javascript"):
                with self.subTest(mime=mime):
                    self.assertEqual(check("travel-budget.js", t, expected,
                                           lambda _: (script, {"Content-Type": mime + "; charset=utf-8"})), [])
            self.assertTrue(check("travel-budget.js", t, expected,
                                  lambda _: (b"<html>wrong fallback</html>",
                                             {"Content-Type": "text/html"})))
            self.assertTrue(check("travel-budget.js", t, expected,
                                  lambda _: (b"tampered", {"Content-Type": "application/javascript"})))
        self.assertEqual(url_path("index.html"), "/")


if __name__ == "__main__":
    unittest.main()
