"""Checks for the five editorial examples. Never fetch facility or booking pages."""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

from localguide.core import GuideError, parse_time
from localguide.stay_checks import VISITS, visit_for, visit_html
from localguide.travel_guides import guide_body, search_eligible


class StayChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "data" / "travel_guides.json"
        cls.guides = {item["id"]: item for item in json.loads(path.read_text(encoding="utf-8"))["items"]}

    def test_only_reviewed_routes_show_the_section(self):
        self.assertEqual(len(VISITS), 5)
        for key, guide in self.guides.items():
            with self.subTest(key=key):
                body = guide_body(guide)
                if key not in VISITS:
                    self.assertNotIn("stay-six", body)
                    continue
                self.assertEqual(body.count('id="stay-six"'), 1)
                self.assertEqual(body.count('id="stay-six-title"'), 1)
                self.assertIn('href="#stay-six"', body)
                self.assertLess(body.index(VISITS[key].notice), body.index('id="day-1"'))
                self.assertLess(body.index('id="day-2"'), body.index('id="stay-six"'))
                self.assertLess(body.index('id="stay-six"'), body.index('id="lodging-info"'))
                self.assertIn("大人2人・小学生4人の試算例", body)
                self.assertIn("元の旅程の確認日", body)
                self.assertIn("2026年12月23日確認", body)

    def test_never_apply_to_previews_changed_trips_or_another_route(self):
        for key, example in VISITS.items():
            guide = deepcopy(self.guides[key])
            self.assertIs(visit_for(guide), example)
            self.assertIsNone(visit_for(dict(guide, review_status="preview")))
            self.assertIsNone(visit_for(dict(guide, days=guide["days"][:1])))
            self.assertIsNone(visit_for(dict(guide, id="unknown-route")))
            swapped = "proposed" if guide.get("trip_basis") == "actual_trip" else "actual_trip"
            self.assertIsNone(visit_for(dict(guide, trip_basis=swapped)))
            for day in guide["days"]:
                for stop in day["stops"]:
                    if stop["name"] == example.stop:
                        stop["name"] = "別の訪問先"
            self.assertIsNone(visit_for(guide))

    def test_capacity_is_not_a_price_or_a_guarantee(self):
        amounts = {
            "awaji": (450 * 2 + 500, "各棟8人", "淡路口", "450円"),
            "himeji-ako": (200 * 2, "2〜6人", "喫煙可", "介護者"),
            "okayama-kurashiki": (800 * 2, "5〜8人", "浴室", "3月31日"),
            "naruto-tokushima": (400 * 2, "定員9人", "1.8m", "1,200円"),
            "sanin": (700 * 2 + 300 * 4, "1棟14人", "40〜100m", "2,100円"),
        }
        for key, (total, *markers) in amounts.items():
            visit = VISITS[key + "-family-one-night"]
            self.assertEqual(total, visit.subtotal)
            html = visit_html(visit)
            self.assertIn(f"{total:,}円", html)
            for marker in markers:
                self.assertIn(marker, html)
            self.assertNotRegex(html, r"宿泊料金|空室|最安|円から|1泊[\d,]+円|[1-9]\d,\d{3}円")
            self.assertIn("定員は目安", html)
            self.assertIn("駐車", html)

    def test_check_closure_and_separate_firsthand_text(self):
        museum = guide_body(self.guides["himeji-ako-family-one-night"])
        self.assertIn("2026年12月21日〜2027年1月4日は休館", museum)
        self.assertIn("1月5日に開館予定", museum)
        body = guide_body(self.guides["sanin-family-one-night"])
        for note in ("2027年1月11日まで", "3月28日開館予定", "1月12日〜3月27日",
                     "完全予約制", "使った棟を示すものではありません", "現館の金額や割引は新館"):
            self.assertIn(note, body)
        self.assertIn(f"{700 + 350 + 300 * 3 + 150:,}円", body)
        self.assertIn("実際に訪れた家族旅行の記録", body)

    def test_reference_scope_and_safe_output(self):
        hosts = set()
        links = set()
        for visit in VISITS.values():
            block = visit_html(visit)
            self.assertNotRegex(block.lower(), r"rakuten|<script|<style|<input|<form|<img|gtag|onclick")
            for text, url in visit.references:
                parts = urlsplit(url)
                self.assertEqual(parts.scheme, "https")
                self.assertFalse(parts.query or parts.fragment or parts.username or parts.password)
                self.assertIn('href="' + url + '" rel="noopener noreferrer"', block)
                self.assertIn(text, block)
                hosts.add(parts.hostname)
                links.add(url)
        self.assertEqual(len(links), 20)
        self.assertEqual(hosts, {
            "www.takataya.jp", "awaji-kaikyopark.kkr.mlit.go.jp", "ako-haitu.jp",
            "www.ako-autocamp.com", "rekihaku.pref.hyogo.lg.jp", "www.kurashiki-seaside.co.jp",
            "okayama-korakuen.jp", "okayama-castle.jp", "017reina.com",
            "museum.bunmori.tokushima.jp", "www.forestpark.or.jp", "www.gamf.jp",
        })
        with self.assertRaises(GuideError):
            visit_html(replace(visit, references=(("invalid", "javascript:void(0)"),)))
        self.assertIn("&lt;test&gt;", visit_html(replace(visit, capacity="<test>")))

    def test_original_ads_route_and_review_are_unchanged(self):
        for key in VISITS:
            article = self.guides[key]
            original = deepcopy(article)
            body = guide_body(article)
            self.assertEqual(article, original)
            self.assertEqual(body.count(article["affiliate"]["source_html"]), 1)
            self.assertEqual(len(re.findall('id="lodging-info"', body)), 1)
            self.assertIn('href="travel-budget.html#budget-breakfast"', body)
            self.assertIn("広告・PR", body)
            reviewed = parse_time(article["last_reviewed_at"])
            self.assertIn(reviewed.date().isoformat(), body)
            self.assertTrue(search_eligible(article, reviewed + timedelta(days=90)))
            self.assertFalse(search_eligible(article, reviewed + timedelta(days=90, seconds=1)))
