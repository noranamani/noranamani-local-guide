"""Selective public-search rollout: only reviewed, useful evergreen pages qualify."""
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from localguide.core import now_jst, parse_time
from localguide.site import canonical_url, create_files, evergreen_nearby_indexable, validate_site
from localguide.core import GuideError
from localguide.search_console import SEARCH_CONSOLE_FILE, SEARCH_CONSOLE_CONTENT
from localguide.travel_guides import reviewed_guides, search_eligible, travel_filename

ROOT = Path(__file__).resolve().parents[1]
NOW = parse_time("2026-11-19T23:00:00+09:00")
SITE = "https://harima-yorimichi.pages.dev"


class SearchRolloutTests(unittest.TestCase):
    def test_current_canonical_indexable_subset_and_robots(self):
        # This is an integration test against CURRENT committed records, not
        # the 2026-11-19 frozen event fixture used by the test below. The
        # approved CSV updates daily, so a fixed earlier clock becomes invalid.
        now = now_jst()
        files, _ = create_files(ROOT, now)
        wanted = {
            "index.html": SITE + "/",
            "travel-budget.html": SITE + "/travel-budget",
        }
        # Reviewed nearby sources can legitimately expire after 60 days.
        # Such a change should mean noindex, not a broken CI build.
        if 'name="robots" content="index,follow"' in files.get("nearby.html", ""):
            wanted["nearby.html"] = SITE + "/nearby"
        elif "nearby.html" in files:
            self.assertIn('name="robots" content="noindex,follow"', files["nearby.html"])
            self.assertNotIn('rel="canonical"', files["nearby.html"])
        for filename, canonical in wanted.items():
            with self.subTest(filename=filename):
                page = files[filename]
                self.assertIn('name="robots" content="index,follow"', page)
                self.assertIn(f'rel="canonical" href="{canonical}"', page)
        raw = json.loads((ROOT / "data/travel_guides.json").read_text(encoding="utf-8"))
        eligible = {travel_filename(g) for g in reviewed_guides(raw, now) if search_eligible(g, now)}
        if eligible:
            eligible.add("travel.html")
        for filename in ("about.html", "travel.html", "places.html", "official-events.html",
                         *[n for n in files if n.startswith("trip-") and n.endswith(".html")]):
            if filename in files:
                with self.subTest(filename=filename):
                    if filename in eligible:
                        self.assertIn('name="robots" content="index,follow"', files[filename])
                        self.assertIn(f'rel="canonical" href="{SITE}/{filename[:-5]}"', files[filename])
                    else:
                        self.assertIn('name="robots" content="noindex,follow"', files[filename])
                        self.assertNotIn('rel="canonical"', files[filename])

        self.assertIn("User-agent: *\nAllow: /\n", files["robots.txt"])
        self.assertIn(SITE + "/sitemap.xml", files["robots.txt"])
        self.assertNotIn("X-Robots-Tag: noindex", files["_headers"])
        sitemap = ET.fromstring(files["sitemap.xml"])
        locations = {item.text for item in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        self.assertTrue(set(wanted.values()) <= locations)
        self.assertNotIn(SITE + "/index.html", locations)
        self.assertNotIn(SITE + "/about", locations)
        self.assertFalse(any(u.endswith(".html") for u in locations))
        self.assertEqual({u for u in locations if u.startswith(SITE + "/trip-") or u == SITE + "/travel"},
                         {SITE + "/" + n[:-5] for n in eligible})

    def test_canonical_route_only_changes_confirmed_cloudflare_origin(self):
        self.assertEqual(canonical_url(SITE, "index.html"), SITE + "/")
        self.assertEqual(canonical_url(SITE + "/", "travel-budget.html"), SITE + "/travel-budget")
        self.assertEqual(canonical_url(SITE, "sitemap.xml"), SITE + "/sitemap.xml")
        self.assertEqual(canonical_url("https://example.com/local-guide", "travel.html"),
                         "https://example.com/local-guide/travel.html")
        self.assertEqual(canonical_url(None, "travel.html"), "")

    def test_owner_verification_is_an_exact_non_article_asset(self):
        files, _ = create_files(ROOT, now_jst())
        self.assertEqual(files[SEARCH_CONSOLE_FILE], SEARCH_CONSOLE_CONTENT)
        self.assertNotIn(SEARCH_CONSOLE_FILE, files["sitemap.xml"])
        self.assertNotIn(SEARCH_CONSOLE_FILE, files["index.html"])
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            for name, content in files.items():
                (output / name).write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
            validate_site(output, SITE)
            (output / SEARCH_CONSOLE_FILE).write_text("wrong verification", encoding="utf-8")
            with self.assertRaisesRegex(GuideError, "Search Console"):
                validate_site(output, SITE)

    def test_sister_sites_are_contextual_home_links_not_sitemap_entries(self):
        files, _ = create_files(ROOT, now_jst())
        home = files["index.html"]
        self.assertIn('href="travel-budget.html">旅行費用を無料計算', home)
        for url in ("https://harima-gacha-navi.pages.dev/", "https://noranamani-gadget-deals.pages.dev/"):
            self.assertEqual(home.count('href="' + url + '"'), 1)
            self.assertNotIn(url, files["sitemap.xml"])
            self.assertNotIn(url, files["travel-budget.html"])
        self.assertIn('aria-labelledby="related-sites-title"', home)
        self.assertIn("同じ運営者", home)
        self.assertNotIn("noranamani.github.io", home)

    def test_nonrecent_or_future_nearby_reviews_not_indexable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "data"
            path.mkdir()
            for date, expected in (
                ("2026-09-01", False),
                ("2026-11-20", False),
                ("2026-10-19", True),
            ):
                with self.subTest(date=date):
                    (path / "nearby_spots.json").write_text(json.dumps({"reviewed_on": date}))
                    self.assertEqual(evergreen_nearby_indexable(
                        Path(temp), NOW, [{} for _ in range(6)]), expected)
                    self.assertFalse(evergreen_nearby_indexable(
                        Path(temp), NOW, [{} for _ in range(5)]))


if __name__ == "__main__":
    unittest.main()
