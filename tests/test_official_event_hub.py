"""Safe, offline coverage for the independent official-event directory."""
import copy
import json
import tempfile
import unittest
from datetime import datetime
from html import escape
from pathlib import Path
from unittest.mock import patch

from localguide.core import GuideError, now_jst
from localguide.official_event_hub import event_finder_body, official_event_links, winter_planning
from localguide.site import create_files

ROOT = Path(__file__).resolve().parents[1]


class OfficialEventHubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/official_event_links.json").read_text(encoding="utf-8"))

    def validate_copy(self, doc):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "data").mkdir()
            (root / "data/official_event_links.json").write_text(
                json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            return official_event_links(root)

    def test_only_human_reviewed_official_links(self):
        items, reviewed = official_event_links(ROOT)
        self.assertEqual(len(items), 16)
        self.assertEqual(reviewed, "2026-11-16")
        self.assertTrue(all(item["url"].startswith("https://") for item in items))
        self.assertIn("姫路市 イベントカレンダー", {item["name"] for item in items})
        self.assertIn("姫路市 子ども・子育てイベント検索", {item["name"] for item in items})
        self.assertIn("明石観光協会 イベント一覧", {item["name"] for item in items})
        self.assertIn("明石市立天文科学館 おしらせ・イベント", {item["name"] for item in items})
        self.assertIn("加古川市 おでかけ情報イベントガイド", {item["name"] for item in items})
        self.assertEqual(len(self.validate_copy(self.data)[0]), 16)

    def test_duplicate_unreviewed_and_malicious_links_rejected(self):
        bad = copy.deepcopy(self.data)
        bad["policy"] = "scrape_every_day"
        with self.assertRaises(GuideError):
            self.validate_copy(bad)
        bad = copy.deepcopy(self.data)
        bad["items"][1]["id"] = bad["items"][0]["id"]
        with self.assertRaises(GuideError):
            self.validate_copy(bad)
        bad = copy.deepcopy(self.data)
        bad["items"][1]["url"] = "https://unapproved.example/events"
        with self.assertRaises(GuideError):
            self.validate_copy(bad)
        bad = copy.deepcopy(self.data)
        bad["items"][0]["summary"] = "<script>alert(1)</script>"
        with self.assertRaises(GuideError):
            self.validate_copy(bad)

    def test_no_network_no_tracking_and_no_fake_events(self):
        body = event_finder_body(*official_event_links(ROOT))
        self.assertEqual(body.count('class="card event-source-card"'), 16)
        self.assertNotIn("<script", body)
        self.assertNotIn("<img", body)
        self.assertIn("当サイトがイベント日程や空席を自動取得・転載しているわけではありません", body)
        # Keep offline page rendering separate from the acquisition-policy gate.
        with (patch("localguide.validation.approved"),
              patch("localguide.site.public_curated_events", return_value=[])):
            files, _ = create_files(ROOT, now_jst())
        self.assertIn("official-events.html", files)
        official = files["official-events.html"]
        self.assertIn('content="noindex,follow"', official)
        self.assertIn('<h1>地域のイベント情報を探す</h1>', official)
        self.assertIn('href="official-events.html" aria-current="page"', official)
        self.assertIn('href="official-events.html"', files["index.html"])
        self.assertIn('href="about.html"', official)
        self.assertEqual(files[".guide-manifest.json"].count('"events": 0'), 1)
        self.assertIn("sitemap.xml", files)
        self.assertNotIn("official-events.html", files["sitemap.xml"])
        self.assertNotIn("static.cloudflareinsights.com", official)

    def test_jumps_group_all_reviewed_links_without_losing_existing_card_anchors(self):
        items, reviewed = official_event_links(ROOT)
        body = event_finder_body(items, reviewed)
        areas = {item["municipality"] for item in items}
        self.assertEqual(body.count('href="#guide_'), len(areas))
        self.assertEqual(body.count('href="#event_areas"'), len(areas))
        for area in areas:
            region = [item for item in items if item["municipality"] == area]
            target = "guide_" + region[0]["id"]
            self.assertEqual(body.count(f'href="#{target}"'), 1)
            self.assertEqual(body.count(f'id="{target}"'), 1)
            part = body.split(f'id="{target}"', 1)[1].split("</section>", 1)[0]
            self.assertEqual(part.count('class="card event-source-card"'), len(region))
            for item in region:
                self.assertIn(f'id="{item["id"]}"', part)
                self.assertEqual(body.count(f'href="{escape(item["url"])}"'), 1)
                self.assertIn(f'aria-label="公式イベント案内を確認する：{escape(item["name"])}"', part)

    def test_winter_uses_present_directory_cards_and_no_unreviewed_links(self):
        now = datetime.fromisoformat("2026-12-15T11:00:00+09:00")
        self.assertEqual(winter_planning([], now, budget=True, overnight=True), "")
        partial = winter_planning([{"id":"akashi-astronomy"}], now, budget=False, overnight=False)
        self.assertIn('href="#akashi-astronomy"', partial)
        for omitted in ["http", "himeji-exhibit", "travel.html", "travel-budget", "rakuten"]:
            self.assertNotIn(omitted, partial)

    def test_winter_is_bounded_by_local_month(self):
        links, reviewed = official_event_links(ROOT)
        for stamp, show in (("2026-11-30T14:59:59+00:00", False),
                            ("2026-11-30T15:00:00+00:00", True),
                            ("2027-01-31T14:59:59+00:00", True),
                            ("2027-01-31T15:00:00+00:00", False)):
            panel = winter_planning(links, datetime.fromisoformat(stamp), budget=True, overnight=True)
            guide = event_finder_body(links, reviewed, winter=panel)
            self.assertEqual('id="winter-plan"' in guide, show)
            if show:
                for key in ("akashi-astronomy", "himeji-exhibit", "kakogawa-newsletter"):
                    self.assertIn(f'href="#{key}"', guide)
                    self.assertIn(f'id="{key}"', guide)
                self.assertIn('href="travel-budget.html#budget-costs"', panel)
                self.assertIn('href="travel.html#travel-overnight"', panel)

    def test_alternatives_never_target_missing_guides_or_accept_arbitrary_destinations(self):
        args = official_event_links(ROOT)
        empty = event_finder_body(*args)
        for value in ["trip-", "travel.html#", "travel-budget.", "nearby.html", "event-plan"]:
            self.assertNotIn(value, empty)
        limited = event_finder_body(*args, day_trips={"akashi-science-park-family-day-trip"},
                                    nearby=True, budget=True)
        self.assertIn('href="trip-akashi-science-park-family-day-trip.html"', limited)
        self.assertNotIn("trip-himeji-", limited)
        self.assertIn("travel.html#travel-day", limited)
        self.assertNotIn("#travel-overnight", limited)
        self.assertIn("nearby.html", limited)
        self.assertIn("travel-budget.html#budget-costs", limited)
        self.assertNotIn("rakuten", limited)
        self.assertNotIn("unreviewed", event_finder_body(*args, day_trips={"unreviewed"}))
        overnight = event_finder_body(*args, overnight=True)
        self.assertIn("travel.html#travel-overnight", overnight)
        self.assertNotIn("travel.html#travel-day", overnight)


if __name__ == "__main__":
    unittest.main()
