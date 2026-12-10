"""Tests for visitor notes on manually reviewed event cards."""
from datetime import timedelta
import unittest

from localguide.core import GuideError, parse_time
from localguide.curated_events import _validate_events, curated_event_cards, event_state


class CuratedVisitorNoteTests(unittest.TestCase):
    def setUp(self):
        self.now = parse_time("2026-12-10T10:00:00+09:00")
        self.event = {
            "id": "sample-planetarium",
            "title": "テスト用の開催案内",
            "municipality": "明石市",
            "venue": "テスト会場",
            "official_url": "https://www.am12.jp/",
            "start_on": "2027-01-09",
            "end_on": "2027-01-11",
            "checked_at": self.now.isoformat(),
            "review_state": "approved",
            "review_note": "private editorial check",
            "information_scope": "facts_only_owner_reviewed",
        }
        self.raw = {"schema_version": 1, "editorial_policy": "human_review_pr_only",
                    "items": [self.event]}

    def test_optional_note_and_freshness(self):
        _validate_events(self.raw, self.now)
        self.event["visitor_note"] = "9時から先着 & 代表者を変更"
        _validate_events(self.raw, self.now)
        html = curated_event_cards([self.event])
        self.assertIn("9時から先着 &amp; 代表者を変更", html)
        self.assertNotIn(self.event["review_note"], html)
        self.assertEqual(event_state(self.event, self.now), "approved")
        self.assertEqual(event_state(self.event, self.now + timedelta(hours=73)), "needs_recheck")

    def test_note_cannot_contain_html(self):
        self.event["visitor_note"] = "<script>"
        with self.assertRaises(GuideError):
            _validate_events(self.raw, self.now)
