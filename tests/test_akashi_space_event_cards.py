"""Tests for the manually checked January Akashi event cards."""
from datetime import timedelta
from pathlib import Path
import unittest

from localguide.core import GuideError, parse_time, read_json
from localguide.curated_events import _validate_events, curated_event_cards, public_curated_events

ROOT = Path(__file__).resolve().parents[1]


class AkashiSpaceEventCardTests(unittest.TestCase):
    def setUp(self):
        self.raw = read_json(ROOT / "data/curated_events.json")
        self.ids = {"akashi-shigosenger-202701", "akashi-iss-mission-report-20270117"}
        self.items = [item for item in self.raw["items"] if item["id"] in self.ids]
        self.now = max(parse_time(item["checked_at"]) for item in self.items)

    def test_home_listing_facts_and_freshness(self):
        items = [item for item in public_curated_events(ROOT, self.now) if item["id"] in self.ids]
        self.assertEqual({item["id"] for item in items}, self.ids)
        html = curated_event_cards(items)
        for expected in ("12月12日（土）9:00", "3人ずつ", "SEAPARK", "事前申込不要"):
            self.assertIn(expected, html)
        for item in self.items:
            self.assertNotIn(item["review_note"], html)
        later = self.now + timedelta(hours=73)
        after = [item for item in public_curated_events(ROOT, later) if item["id"] in self.ids]
        self.assertEqual(after, [])

    def test_optional_note_is_validated(self):
        fixture = dict(self.raw, items=[dict(self.items[0])])
        del fixture["items"][0]["visitor_note"]
        _validate_events(fixture, self.now)
        fixture["items"][0]["visitor_note"] = "<script>"
        with self.assertRaises(GuideError):
            _validate_events(fixture, self.now)
