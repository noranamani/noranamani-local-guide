"""No renewal of working data. All later approvals in these tests are isolated examples."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from localguide.core import GuideError, parse_time, read_json
from localguide.nearby_guides import reviewed_nearby, nearby_page_body, NEARBY_IMAGES
from localguide.nearby_review import HARIMA, REGISTER, SCOPE, individual_reviews
from localguide.site import evergreen_nearby_indexable
from scripts.source_review_health import nearby_review

ROOT = Path(__file__).resolve().parents[1]
NOW = parse_time("2026-12-21T13:00:00+09:00")
PROOF = "https://github.com/noranamani/noranamani-local-guide/issues/999999#issuecomment-999999"


class IndividualReviewTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        (self.root / "data").mkdir()
        spotfile = "data/nearby_spots.json"
        (self.root / spotfile).write_bytes((ROOT / spotfile).read_bytes())
        self.items = reviewed_nearby(self.root)
        self.data = read_json(ROOT / REGISTER)
        self.ledger = self.root / REGISTER
        self.write()

    def write(self):
        self.ledger.write_text(json.dumps(self.data), encoding="utf-8")

    def reviewed(self, at=NOW):
        return individual_reviews(self.root, self.items, at)

    def index(self, at=NOW):
        return evergreen_nearby_indexable(self.root, at, self.items)

    def example_approval(self, row):
        row.update(reviewed_on="2026-12-20", valid_through="2027-01-15",
                   owner_review={**SCOPE, "evidence": PROOF,
                                 "town_notice": PROOF if row["id"] == HARIMA else None})

    def test_historical_ledger_matches_card_ids_no_new_evidence_and_inclusive_cutoff(self):
        old = self.ledger.read_bytes()
        self.assertEqual(len(self.items), 9)
        self.assertEqual(set(self.reviewed()), set(NEARBY_IMAGES) - {"hero"})
        self.assertTrue(all(r.state == "expired" and not r.renewed for r in self.reviewed().values()))
        self.assertTrue(self.index(parse_time("2026-12-18T14:59:59Z")))
        self.assertFalse(self.index(parse_time("2026-12-18T15:00:00Z")))
        self.assertFalse(self.index())
        self.assertTrue(evergreen_nearby_indexable(self.root, NOW, self.items, max_age_days=None))
        label, warn = nearby_review(self.root, NOW)
        self.assertTrue(warn)
        self.assertIn("期限切れ 9件", label)
        for i in self.items:
            self.assertIn(i["id"] + " 2026-12-18まで", label)
        self.assertEqual(self.ledger.read_bytes(), old)

    def test_single_decision_keeps_other_cards_visible_and_the_shared_page_out_of_search(self):
        row = self.data["records"][0]
        self.example_approval(row)
        self.write()
        marks = self.reviewed()
        self.assertEqual(sum(r.current for r in marks.values()), 1)
        self.assertFalse(self.index())
        html = nearby_page_body(self.items, "2026-10-19", marks)
        for t in ("確認期限内の候補", "再確認が必要な候補", "確認期限 2027-01-15"):
            self.assertIn(t, html)
        self.assertNotIn("公式リンクの最終編集確認日", html)
        self.assertNotIn("issuecomment", html)
        for item in self.items:
            self.assertEqual(html.count('id="' + item["id"] + '"'), 1)
        self.assertEqual(html.count('class="card nearby-card"'), 9)

    def test_separate_town_notice_and_all_rights_are_required(self):
        for row in self.data["records"]:
            self.example_approval(row)
        town = next(t for t in self.data["records"] if t["id"] == HARIMA)
        complete = town["owner_review"].copy()
        for missing in ("evidence", "town_notice", *SCOPE):
            town["owner_review"] = {**complete, missing: None}
            self.write()
            self.assertEqual(sum(r.current for r in self.reviewed().values()), 8)
            self.assertFalse(self.index())
            with self.assertRaises(GuideError):
                nearby_review(self.root, NOW)
        town["owner_review"] = complete
        self.write()
        self.assertTrue(self.index())
        self.assertTrue(self.index(parse_time("2027-01-15T14:59:59Z")))
        self.assertFalse(self.index(parse_time("2027-01-15T15:00:00Z")))
        self.assertFalse(self.index(parse_time("2026-12-19T14:59:59Z")))

    def test_wrong_binding_changed_description_link_image_or_invalid_deadline_never_renew(self):
        rows = self.data["records"]
        self.example_approval(rows[0])
        valid = copy.deepcopy(rows[0])
        for delta in ({"owner_review": None}, {"valid_through": "2027-02-19"},
                      {"valid_through": "2026-12-19"}, {"reviewed_on": "20261220"},
                      {"content_sha256": "0"*64}, {"content_sha256": rows[1]["content_sha256"]},
                      {"owner_review": {**valid["owner_review"], "evidence": "https://other.invalid/"}}):
            rows[0] = {**valid, **delta}
            self.write()
            self.assertEqual(self.reviewed()[valid["id"]].state, "invalid")
        rows[0] = valid
        self.write()
        for field in ("idea", "official_url", "before_you_go"):
            altered = copy.deepcopy(self.items)
            altered[0][field] += "x"
            self.assertEqual(individual_reviews(self.root, altered, NOW)[valid["id"]].state, "invalid")

    def test_incomplete_malformed_or_duplicate_register_does_not_fall_back_to_legacy_visibility(self):
        before = parse_time("2026-11-09T10:10:10+09:00")
        rows = self.data["records"]
        self.assertTrue(self.index(before))
        self.ledger.unlink()
        self.assertFalse(self.index(before))
        self.ledger.write_bytes(b"bad")
        self.assertFalse(self.index(before))
        rows.append(rows.pop(0))
        self.write()
        self.assertTrue(self.index(before))
        rows[0] = rows[1]
        self.write()
        self.assertFalse(self.index(before))
        self.assertTrue(evergreen_nearby_indexable(self.root, NOW, self.items, max_age_days=None))
