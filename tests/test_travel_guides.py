"""Offline tests: visible editorial drafts never create affiliate ads or invented prices."""
import copy
import json
import unittest
from datetime import timedelta
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from localguide.core import GuideError, parse_time
from localguide.travel_guides import (reviewed_guides, guide_body,
                                      guide_card, travel_filename, search_eligible,
                                      approved_affiliate_html)

ROOT = Path(__file__).resolve().parents[1]
NOW = parse_time("2026-10-16T11:00:00+09:00")


class FamilyTravelEditorialTests(unittest.TestCase):
    def setUp(self):
        self.current_data = json.loads((ROOT / "data/travel_guides.json").read_text(encoding="utf-8"))
        # Historical preview scenarios use explicit dates/status, not the
        # evolving current editorial approval state.
        self.data = copy.deepcopy(self.current_data)
        first_reviews = {
            "awaji-family-one-night": "2026-10-16T10:00:00+09:00",
            "sanin-family-one-night": "2026-10-16T10:30:00+09:00",
            "himeji-ako-family-one-night": "2026-11-16T10:55:00+09:00",
        }
        self.data["items"] = [g for g in self.data["items"] if g["id"] in first_reviews]
        for guide in self.data["items"]:
            guide["review_status"] = "preview"
            guide["last_reviewed_at"] = first_reviews[guide["id"]]
        self.guide = self.data["items"][0]

    def test_schema_and_distinct_primary_links(self):
        schema = json.loads((ROOT / "schemas/travel_guides.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(self.current_data)
        guides = reviewed_guides(self.data, NOW)
        self.assertEqual(len(guides), 2)
        self.assertEqual(guides[0]["review_status"], "preview")
        current_guides = reviewed_guides(self.data, parse_time("2026-11-16T12:00:00+09:00"))
        self.assertEqual(len(current_guides), 3)
        urls = [stop["official_url"] for day in self.guide["days"] for stop in day["stops"]]
        self.assertEqual(len(set(urls)), 3)

    def test_reviewed_articles_are_eligible_and_preserve_original_affiliate_html(self):
        current = max(parse_time(g["last_reviewed_at"]) for g in self.current_data["items"])
        guides = reviewed_guides(self.current_data, current)
        self.assertEqual(len(guides), len(self.current_data['items']))
        self.assertGreaterEqual(len(guides), 5)
        for guide in guides:
            with self.subTest(guide=guide["id"]):
                age = current - parse_time(guide["last_reviewed_at"])
                self.assertEqual(search_eligible(guide, current),
                                 guide["review_status"] == "approved" and age <= timedelta(days=90))
                self.assertFalse(search_eligible(guide, parse_time(guide["last_reviewed_at"]) + timedelta(days=91)))
                content = guide_body(guide)
                if guide["review_status"] == "approved":
                    self.assertNotIn("記事確認中", guide_card(guide))
                else:
                    self.assertIn("記事確認中", guide_card(guide))
                self.assertIn(parse_time(guide["last_reviewed_at"]).date().isoformat(), content)
                if guide.get("trip_basis") == "actual_trip":
                    if guide["review_status"] == "approved":
                        self.assertIn("確認済みの旅行記", guide_card(guide))
                    self.assertIn("2026年の家族旅行", content)
                else:
                    if guide["review_status"] == "approved":
                        self.assertIn("実際の訪問記録ではありません", content)
                        self.assertIn("確認済みのモデルコース", guide_card(guide))
                original = approved_affiliate_html(guide)
                if original:
                    self.assertEqual(content.count(original), 1)
                    self.assertIn("広告・PR：この記事には", content)
                else:
                    self.assertNotIn("hb.afl.rakuten.co.jp", content)

    def test_cost_guides_are_proposals_with_sources_and_manual_ads(self):
        ids = {"okayama-kurashiki-family-one-night", "naruto-tokushima-family-one-night"}
        selected = {g["id"]: g for g in self.current_data["items"] if g["id"] in ids}
        self.assertEqual(set(selected), ids)
        for guide in selected.values():
            self.assertEqual(guide["trip_basis"], "proposed")
            self.assertEqual(len({s["official_url"] for d in guide["days"] for s in d["stops"]}), 4)
            html = guide_body(guide)
            self.assertIn("実際の訪問記録ではありません", html)
            self.assertIn("旅行費用を無料計算", html)
            self.assertIn("広告・PR：この記事には", html)
            self.assertEqual(html.count(approved_affiliate_html(guide)), 1)
            self.assertIn("2026年12月4日確認", html)
        self.assertIn("1,900円", guide_body(selected["okayama-kurashiki-family-one-night"]))
        self.assertIn("3,920円", guide_body(selected["naruto-tokushima-family-one-night"]))
        self.assertIn("1,020円", guide_body(selected["naruto-tokushima-family-one-night"]))
        self.assertIn("4,720円", guide_body(selected["naruto-tokushima-family-one-night"]))

    def test_all_five_overnight_guides_have_matching_owner_issued_ads(self):
        expected = (
            ("himeji-ako-family-one-night", "https://travel.rakuten.co.jp/yado/hyogo/nannansei.html", "姫路・相生・赤穂エリア"),
            ("okayama-kurashiki-family-one-night", "https://travel.rakuten.co.jp/yado/okayama/", "岡山県"),
            ("naruto-tokushima-family-one-night", "https://travel.rakuten.co.jp/yado/tokushima/tokushima.html", "徳島・鳴門エリア"),
        )
        for key, destination, area in expected:
            guide = next(g for g in self.current_data["items"] if g["id"] == key)
            with self.subTest(key=key):
                entry = guide["affiliate"]
                self.assertEqual(entry["destination_url"], destination)
                self.assertEqual(entry["type"], "manually_generated_html")
                original = approved_affiliate_html(guide)
                self.assertEqual(original, entry["source_html"])
                html = guide_body(guide)
                self.assertEqual(html.count(original), 1)
                self.assertIn("楽天トラベルの" + area + "宿泊施設一覧（通常リンク）", html)
                self.assertNotIn("淡路島エリア宿泊施設一覧", html)
                self.assertNotIn("この記事に予約広告は掲載していません", html)
                self.assertIn('href="' + destination + '" rel="noopener noreferrer"', html)
                self.assertLess(html.index("広告・PR：この記事には"), html.index(original))
                self.assertIn("成果報酬が発生する場合があります", html)
                self.assertIn("広告・PRリンク", guide_card(guide))
                no_ad = copy.deepcopy(guide)
                no_ad.pop("affiliate")
                self.assertNotIn("hb.afl.rakuten.co.jp", guide_body(no_ad))
        existing = {"awaji-family-one-night", "sanin-family-one-night",
                    "himeji-ako-family-one-night", "okayama-kurashiki-family-one-night",
                    "naruto-tokushima-family-one-night"}
        advertised = {g["id"] for g in self.current_data["items"]
                      if len(g["days"]) > 1 and approved_affiliate_html(g)}
        self.assertTrue(existing.issubset(advertised))
        for guide in self.current_data["items"]:
            body = guide_body(guide)
            self.assertEqual(body.count('href="travel-budget.html#budget-costs"'),
                             int(guide["id"] in advertised))
            self.assertEqual(body.count('href="travel-budget.html#budget-room-options"'),
                             int(guide["id"] in advertised))
            if guide["id"] in advertised:
                self.assertLess(body.index("travel-budget.html#budget-costs"),
                                body.index('id="lodging-info"'))

    def test_day_trip_guides_have_correct_duration_and_no_lodging_ads(self):
        for key, amount in {"himeji-tegara-family-day-trip": "1,600円", "akashi-science-park-family-day-trip": "1,400円"}.items():
            guide = next(g for g in self.current_data["items"] if g["id"] == key)
            self.assertEqual(len(guide["days"]), 1)
            self.assertEqual(len(guide["days"][0]["stops"]), 3)
            self.assertTrue(search_eligible(guide, parse_time(guide["last_reviewed_at"])))
            self.assertEqual(guide["trip_basis"], "proposed")
            self.assertNotIn("affiliate", guide)
            body = guide_body(guide)
            self.assertIn("日帰りの回り方案", body)
            self.assertIn("日帰りの費用を抑えるポイント", body)
            self.assertNotIn("2日間の回り方案", body)
            self.assertNotIn('id="day-2"', body)
            self.assertNotIn("宿泊・楽天トラベルの比較は準備中", body)
            self.assertNotIn("hb.afl.rakuten.co.jp", body)
            self.assertIn(amount, body)

    def test_travel_selection_uses_only_visible_articles(self):
        from localguide.travel_guides import travel_selection
        data = self.current_data["items"]
        page = travel_selection(data)
        self.assertIn('id="travel-day"', page)
        self.assertIn('id="travel-overnight"', page)
        self.assertIn("季節・天候から選ぶ", page)
        self.assertIn("現在の開花・開催・営業を保証するものではありません", page)
        for guide in data:
            self.assertIn('href="' + travel_filename(guide) + '"', page)
        first = travel_selection([data[0]])
        self.assertIn('id="travel-overnight"', first)
        self.assertNotIn('id="travel-day"', first)
        for other in data[1:]:
            self.assertNotIn(travel_filename(other), first)
        self.assertEqual(travel_selection([]), "")

    def test_kakogawa_harima_proposed_day_trip_costs_and_sources(self):
        guide = next(g for g in self.current_data["items"] if g["id"] == "kakogawa-harima-history-family-day-trip")
        self.assertEqual(guide["trip_basis"], "proposed")
        self.assertEqual(len(guide["days"]), 1)
        self.assertEqual(len({s["official_url"] for s in guide["days"][0]["stops"]}), 3)
        self.assertTrue(search_eligible(guide, parse_time(guide["last_reviewed_at"])))
        self.assertNotIn("affiliate", guide)
        body = guide_body(guide)
        for value in ("400円", "700円", "1,300円", "実際の訪問記録ではありません", "年末年始", "75％減免"):
            self.assertIn(value, body)
        self.assertNotIn("hb.afl.rakuten.co.jp", body)

    def test_related_guides_are_bounded_current_and_exclude_self(self):
        from localguide.travel_guides import related_travel_guides
        now = max(parse_time(g["last_reviewed_at"]) for g in self.current_data["items"])
        guides = reviewed_guides(self.current_data, now)
        day_trip = next(g for g in guides if len(g["days"]) == 1)
        related = related_travel_guides(day_trip, guides, now)
        self.assertEqual(len(related), 3)
        self.assertEqual(len(related[0]["days"]), 1)
        self.assertNotIn(day_trip["id"], [g["id"] for g in related])
        self.assertTrue(all(search_eligible(g, now) for g in related))
        body = guide_body(day_trip, related)
        self.assertIn('id="related-travel-title"', body)
        self.assertIn('href="travel-budget.html">旅行費用を2案で比較する', body)
        for other in related:
            self.assertIn('href="' + travel_filename(other) + '"', body)
        self.assertNotIn("hb.afl.rakuten.co.jp", body)
        overnight = next(g for g in guides if approved_affiliate_html(g))
        self.assertEqual(guide_body(overnight, related_travel_guides(overnight, guides, now)).count(
            approved_affiliate_html(overnight)), 1)
        preview = copy.deepcopy(related[0])
        preview["review_status"] = "preview"
        stale = copy.deepcopy(related[1])
        stale["last_reviewed_at"] = (now - timedelta(days=91)).isoformat()
        self.assertEqual(related_travel_guides(day_trip, [day_trip, preview, stale], now), [])
        self.assertNotIn('id="related-travel-title"', guide_body(day_trip, []))

    def test_weekly_catalogue_capacity_and_homepage_bound(self):
        from localguide.travel_guides import home_travel_guides, travel_selection
        schema = json.loads((ROOT / "schemas/travel_guides.schema.json").read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        sample = copy.deepcopy(self.current_data["items"][0])
        sample.pop("affiliate", None)
        sample["trip_basis"] = "proposed"
        sample["review_status"] = "approved"
        guides = []
        for i in range(64):
            guide = copy.deepcopy(sample)
            guide["id"] = f"test-guide-{i:02d}"
            guide["last_reviewed_at"] = (NOW + timedelta(days=i)).isoformat()
            guides.append(guide)
        raw = {"schema_version": 1, "items": guides}
        validator.validate(raw)
        visible = reviewed_guides(raw, NOW + timedelta(days=64))
        self.assertEqual(len(visible), 64)
        self.assertEqual([g["id"] for g in home_travel_guides(visible)],
                         [f"test-guide-{i:02d}" for i in range(63, 55, -1)])
        listing = travel_selection(visible)
        for guide in visible:
            self.assertIn('href="' + travel_filename(guide) + '"', listing)
        preview = copy.deepcopy(visible[-1])
        preview["review_status"] = "preview"
        self.assertEqual(home_travel_guides([*visible[:-1], preview])[0]["id"],
                         "test-guide-62")
        self.assertFalse(search_eligible(preview, NOW + timedelta(days=64)))
        self.assertTrue(list(validator.iter_errors(
            {"schema_version": 1, "items": guides + [sample]})))

    def test_preview_content_has_unmodified_rakuten_link_with_prominent_pr_notice(self):
        self.assertEqual(travel_filename(self.guide), "trip-awaji-family-one-night.html")
        self.assertFalse(search_eligible(self.guide, NOW))
        original = self.guide["affiliate"]["source_html"]
        content = guide_body(self.guide)
        self.assertIn("イングランドの丘", content)
        self.assertIn("あわじ花さじき", content)
        self.assertIn("国営明石海峡公園", content)
        self.assertIn('href="https://www.england-hill.com/"', content)
        self.assertEqual(approved_affiliate_html(self.guide), original)
        self.assertEqual(content.count(original), 1)
        self.assertIn('target="_blank" rel="nofollow sponsored noopener"', content)
        self.assertIn('style="word-wrap:break-word;"', content)
        self.assertIn("広告・PR", content)
        self.assertLess(content.index("広告・PR：この記事には"), content.index("2日間の回り方案"))
        self.assertIn("家族4〜6人", content)
        self.assertIn("淡路島エリア宿泊施設一覧", content)
        self.assertIn("記事確認中", guide_card(self.guide))
        self.assertIn("広告・PRリンク", guide_card(self.guide))
        self.assertIn('class="travel-booking-reference"', content)
        self.assertNotIn('class="affiliate-link"', content)
        destination = self.guide["affiliate"]["destination_url"]
        self.assertEqual(content.count(f'href="{destination}"'), 1)
        self.assertIn('楽天トラベルの淡路島エリア宿泊施設一覧（通常リンク）', content)
        self.assertIn("この通常リンクにはアフィリエイト報酬は発生しません", content)
        # Visitors whose ad blocker hides affiliate markup can still open the official listing.
        self.assertGreater(content.index(f'href="{destination}"'), content.index(original))
        from localguide.site import STYLE
        self.assertIn(".travel-booking-reference", STYLE)
        self.assertNotIn(".affiliate-link", STYLE)

    def test_budget_and_lodging_jump_are_distinct_from_ad_links(self):
        for guide in self.data["items"]:
            content = guide_body(guide)
            self.assertIn('href="travel-budget.html">旅行費用を無料計算', content)
            self.assertEqual(content.count('id="lodging-info"'), 1)
            self.assertIn('href="#lodging-info"', content)
            self.assertLess(content.index('href="#lodging-info"'), content.index('id="lodging-info"'))
            original = approved_affiliate_html(guide)
            if original:
                self.assertIn('宿泊・予約情報（広告・PRあり）', content)
                self.assertEqual(content.count(original), 1)
            else:
                self.assertIn('宿泊情報を見る', content)
                self.assertNotIn('宿泊・予約情報（広告・PRあり）', content)

    def test_disabling_link_falls_back_to_preparation_only(self):
        guide = copy.deepcopy(self.guide)
        guide.pop("affiliate")
        guide["lodging_note"] = "宿泊候補と人数条件を整理しています。広告・予約リンクは未掲載です。"
        content = guide_body(guide)
        self.assertNotIn("hb.afl.rakuten.co.jp", content)
        self.assertIn("楽天トラベル広告は準備中", content)
        self.assertNotIn("広告・PR：この記事には", content)
        self.assertIn("広告リンクは準備中", guide_card(guide))
        self.assertNotIn("通常リンク", content)
        self.assertNotIn("travel-booking-reference", content)

    def test_manual_link_rejects_rewritten_markup_and_bad_registration(self):
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["source_html"] = unsafe["affiliate"]["source_html"].replace(
            'target="_blank"', 'target="_self"')
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["source_html"] += "<script>alert(1)</script>"
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["site_registered"] = False
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["registered_site_url"] = "https://unregistered.example.net/"
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)

    def test_manual_link_rejects_mismatched_destination_and_tracking(self):
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["destination_url"] = "https://travel.rakuten.co.jp/yado/other.html"
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["source_html"] = unsafe["affiliate"]["source_html"].replace(
            "hb.afl.rakuten.co.jp", "evil.example.net")
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)
        unsafe = copy.deepcopy(self.guide)
        unsafe["affiliate"]["source_html"] = unsafe["affiliate"]["source_html"].replace(
            "link_type=text", "link_type=image")
        with self.assertRaises(GuideError):
            approved_affiliate_html(unsafe)

    def test_sanin_actual_trip_route_and_original_picttext_ad(self):
        sanin = next(g for g in self.data["items"] if g["id"] == "sanin-family-one-night")
        self.assertEqual(sanin["trip_basis"], "actual_trip")
        self.assertEqual(sanin["review_status"], "preview")
        self.assertFalse(search_eligible(sanin, NOW))
        names = [stop["name"] for day in sanin["days"] for stop in day["stops"]]
        self.assertEqual(names, [
            "水木しげるロード", "松江市宍道ふるさと森林公園（立ち寄り）",
            "出雲大社・出雲方面の観光", "松江市宍道ふるさと森林公園（宿泊）",
            "青山剛昌ふるさと館", "鳥取砂丘"])
        original = sanin["affiliate"]["source_html"]
        self.assertEqual(approved_affiliate_html(sanin), original)
        content = guide_body(sanin)
        self.assertEqual(content.count(original), 1)
        self.assertIn('<h1>' + sanin["title"] + '</h1>', content)
        self.assertIn('class="travel-booking-reference travel-booking-reference--picttext"', content)
        self.assertLess(content.index("広告・PR：この記事には"), content.index("1泊2日の訪問ルート"))
        self.assertIn("2026年の家族旅行", content)
        self.assertIn("旅行記（記事確認中）", guide_card(sanin))

    def test_sanin_picttext_ad_rejects_rewrites_and_cross_property_tracking(self):
        sanin = next(g for g in self.data["items"] if g["id"] == "sanin-family-one-night")
        changes = [
            ("target=\"_blank\"", "target=\"_self\""),
            ('item_id=84942', 'item_id=11111'),
            ('img.travel.rakuten.co.jp', 'evil.example.com'),
            ("link_type=picttext", "link_type=text"),
            ("松江市宍道ふるさと森林公園</a>", "不正な宿泊先</a>"),
        ]
        for original, replacement in changes:
            with self.subTest(original=original):
                changed = copy.deepcopy(sanin)
                changed["affiliate"]["source_html"] = sanin["affiliate"]["source_html"].replace(
                    original, replacement)
                self.assertNotEqual(changed["affiliate"]["source_html"],
                                    sanin["affiliate"]["source_html"])
                with self.assertRaises(GuideError):
                    approved_affiliate_html(changed)
        appended = copy.deepcopy(sanin)
        appended["affiliate"]["source_html"] += '<script>alert(1)</script>'
        with self.assertRaises(GuideError):
            approved_affiliate_html(appended)

    def test_historical_build_cannot_show_future_review(self):
        old = parse_time("2026-10-14T10:00:00+09:00")
        self.assertEqual(reviewed_guides(self.data, old), [])

    def test_approval_requires_current_source_review(self):
        approved = copy.deepcopy(self.guide)
        approved["review_status"] = "approved"
        self.assertTrue(search_eligible(approved, NOW))
        self.assertFalse(search_eligible(approved, NOW + timedelta(days=91)))
        self.assertFalse(search_eligible(self.guide, NOW))

    def test_refuse_insecure_and_duplicate_sources(self):
        malformed = copy.deepcopy(self.data)
        malformed["items"][0]["days"][0]["stops"][0]["official_url"] = "http://example.com/"
        with self.assertRaises(GuideError):
            reviewed_guides(malformed, NOW)
        duplicated = copy.deepcopy(self.data)
        duplicated["items"].append(copy.deepcopy(duplicated["items"][0]))
        with self.assertRaises(GuideError):
            reviewed_guides(duplicated, NOW)

    def test_approved_not_auto_from_rakuten_setting(self):
        affiliate = json.loads((ROOT / "config/travel_affiliate.json").read_text(encoding="utf-8"))
        self.assertFalse(affiliate["enabled"])
        self.assertFalse(affiliate["affiliate_publication_enabled"])
        self.assertTrue(affiliate["approvals"]["local_guide_registered_as_affiliate_site"])
        self.assertFalse(any(value for key, value in affiliate["approvals"].items()
                             if key != "local_guide_registered_as_affiliate_site"))


if __name__ == "__main__":
    unittest.main()
