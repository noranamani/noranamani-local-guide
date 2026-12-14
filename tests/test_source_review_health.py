"""Deterministic renewal tests; no network access or date extension."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import timedelta
from pathlib import Path

from localguide.core import parse_time
from localguide.nearby_guides import FIELDS
from localguide.site import evergreen_nearby_indexable
from localguide.travel_guides import search_eligible
from scripts.source_review_health import (event_review, inspect_sources, nearby_review,
                                          report_for, travel_review)


class SourceReviewHealthTests(unittest.TestCase):
    def setUp(self):
        self.now = parse_time("2026-11-16T12:00:00+09:00")
        self.source = {"id": "fixture", "enabled": True, "checked_at": self.now.isoformat()}

    def test_valid_and_warning_states(self):
        config = {"sources": [self.source]}
        notices, expired = inspect_sources(config, self.now)
        self.assertEqual(notices[0][1], "valid")
        self.assertFalse(expired)
        notices, expired = inspect_sources(config, self.now + timedelta(days=24))
        self.assertEqual(notices[0][1], "due_soon")
        self.assertFalse(expired)

    def test_expired_does_not_extend_permissions(self):
        config = {"sources": [self.source, {"id": "inactive", "enabled": False}]}
        reviewed = self.source["checked_at"]
        notices, expired = inspect_sources(config, self.now + timedelta(days=31))
        self.assertTrue(expired)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0][1], "expired")
        self.assertEqual(reviewed, self.source["checked_at"])

    def test_csv_bounds_and_future_review(self):
        for age, state, failed in ((timedelta(days=30), "due_soon", False),
                                   (timedelta(days=30, seconds=1), "expired", True),
                                   (timedelta(seconds=-1), "invalid", True)):
            notices, error = inspect_sources({"sources": [self.source]}, self.now + age)
            self.assertEqual((notices[0][1], error), (state, failed))


class ContentReviewTests(unittest.TestCase):
    def save(self, path, data):
        (self.root / path).write_text(json.dumps(data), encoding="utf-8")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for directory in ("config", "data"):
            (self.root / directory).mkdir()
        self.now = parse_time("2026-12-14T08:30:00+09:00")
        self.save("config/sources.json", {"sources": []})
        self.save("config/page_rules.json", {"review": {"stale_event_after_hours": 72}})
        self.spots = [dict(dict.fromkeys(FIELDS, "fixture"), id=f"spot-{i}",
                           official_url=f"https://www.city.kakogawa.lg.jp/{i}") for i in range(6)]
        self.nearby = {"schema_version": 1, "editorial_policy": "manual_official_links_only",
                       "reviewed_on": "2026-10-19", "items": self.spots}
        self.save("data/nearby_spots.json", self.nearby)
        self.guide = dict(id="test", title="title", summary="summary", origin="origin",
                          lodging_note="lodging", planning_notes=[], review_status="approved",
                          last_reviewed_at=self.now.isoformat(),
                          days=[{"stops": [{"official_url": f"https://example.org/{i}"} for i in range(3)]}])
        self.save("data/travel_guides.json", {"schema_version": 1, "items": [self.guide]})
        self.event = dict(id="test", title="fixture", municipality="明石市", venue="fixture",
                          official_url="https://www.am12.jp/topics/fixture/",
                          start_on="2026-12-18", end_on="2026-12-18", checked_at=self.now.isoformat(),
                          review_state="approved", review_note="fixture", information_scope="facts_only_owner_reviewed")
        self.curated = {"schema_version": 1, "editorial_policy": "human_review_pr_only", "items": [self.event]}
        self.save("data/curated_events.json", self.curated)

    def test_nearby_warning_matches_japanese_midnight_and_independent_tool(self):
        for instant, label, indexable, warn in (
            ("2026-12-10T14:59:59Z", "有効", True, False),
            ("2026-12-10T15:00:00Z", "7日以内", True, True),
            ("2026-12-18T14:59:59Z", "7日以内", True, True),
            ("2026-12-18T15:00:00Z", "期限切れ", False, True),
        ):
            now = parse_time(instant)
            message, warning = nearby_review(self.root, now)
            self.assertIn(label, message)
            self.assertEqual(warning, warn)
            self.assertEqual(evergreen_nearby_indexable(self.root, now, self.spots), indexable)
            self.assertTrue(evergreen_nearby_indexable(self.root, now, self.spots, max_age_days=None))

    def test_only_approved_travel_with_exact_timestamp(self):
        until = self.now + timedelta(days=90)
        other = dict(self.guide, id="other", review_status="draft",
                     last_reviewed_at=(self.now - timedelta(days=100)).isoformat())
        self.save("data/travel_guides.json", {"schema_version": 1, "items": [self.guide, other]})
        self.assertFalse(travel_review(self.root, self.now)[1])
        for now, eligible in ((until, True), (until + timedelta(seconds=1), False)):
            text, warn = travel_review(self.root, now)
            self.assertIn("承認済み1件", text)
            self.assertIn(f"期限切れ{int(not eligible)}件", text)
            self.assertTrue(warn)
            self.assertEqual(search_eligible(self.guide, now), eligible)

    def test_event_uses_config_and_never_renews(self):
        for hours, label, warn in ((0, "残り24時間以内0件", False), (48, "残り24時間以内1件", True),
                                   (72, "承認済み1件", True), (73, "要再確認1件", True),
                                   (120, "終了等1件", False)):
            message, warning = event_review(self.root, self.now + timedelta(hours=hours))
            self.assertIn(label, message)
            self.assertEqual(warning, warn)
        self.save("config/page_rules.json", {"review": {"stale_event_after_hours": 12}})
        self.assertIn("要再確認1件", event_review(self.root, self.now + timedelta(hours=13))[0])
        self.event["review_state"] = "needs_recheck"
        self.save("data/curated_events.json", self.curated)
        self.assertIn("要再確認1件", event_review(self.root, self.now)[0])

    def test_isolated_errors_do_not_echo_input_or_suppress_other_groups(self):
        self.save("config/sources.json", {"sources": [{"id": "unsafe\n::warning::", "enabled": True}]})
        self.save("data/travel_guides.json", {"items": "unsafe"})
        log = io.StringIO()
        with redirect_stdout(log):
            text, failed = report_for(self.root, self.now)
        self.assertTrue(failed)
        self.assertNotIn("unsafe", text + log.getvalue())
        self.assertIn("2026-12-18", text)
        self.assertIn("承認済み1件", text)
        self.assertEqual(log.getvalue().count("::error "), 2)

    def test_future_content_review_is_never_valid(self):
        self.nearby["reviewed_on"] = "2026-12-15"
        self.save("data/nearby_spots.json", self.nearby)
        with redirect_stdout(io.StringIO()):
            report, failed = report_for(self.root, self.now - timedelta(minutes=1))
        self.assertTrue(failed)
        self.assertEqual(report.count("確認日時を要確認"), 3)

    def test_reminder_is_repeatable_and_read_only(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        with redirect_stdout(io.StringIO()):
            first = report_for(self.root, self.now)
            self.assertEqual(first, report_for(self.root, self.now))
        self.assertFalse(first[1])
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
