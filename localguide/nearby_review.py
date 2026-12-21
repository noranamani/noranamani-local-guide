"""Individual review of the existing nearby cards. No requests, approval or date writes."""
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re

from .core import GuideError, JST, read_json
from .nearby_guides import IMAGE_NOTICE, NEARBY_IMAGES, NEARBY_MAX_REVIEW_DAYS

REGISTER = "data/nearby_reviews.json"
LEGACY_DAY = date(2026, 10, 19)
HARIMA = "onaka-ruins-park"
FIELDS = {"id", "reviewed_on", "valid_through", "content_sha256", "owner_review"}
SCOPE = {"official_link": "ordinary_link_checked", "text": "original_summary_checked",
         "image": "existing_ai_illustrations_checked"}
EVIDENCE = re.compile(r"https://github\.com/noranamani/noranamani-local-guide/"
                      r"(?:issues|pull)/[1-9][0-9]*#issuecomment-[1-9][0-9]*")
READ_FAILURES = (OSError, KeyError, TypeError, ValueError, AttributeError, OverflowError)


@dataclass(frozen=True)
class CardReview:
    state: str
    checked: date | None = None
    deadline: date | None = None
    renewed: bool = False

    @property
    def current(self):
        return self.state in ("valid", "due_soon")


def content_digest(item):
    """Bind the ordinary link, exact editorial copy and both displayed illustrations."""
    assets = []
    for name in ("hero", item["id"]):
        spec = NEARBY_IMAGES[name]
        # Match the packaged assets used by site.load_photo_asset, even for a separate data root.
        image = Path(__file__).resolve().parent / "assets" / spec[0]
        assets.append((spec, sha256(image.read_bytes()).hexdigest()))
    data = json.dumps([item, IMAGE_NOTICE, assets], ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def day(value):
    d = date.fromisoformat(value)
    if d.isoformat() != value:
        raise GuideError("近場の確認日形式が不正です")
    return d


def assess(item, row, today):
    if (set(row) != FIELDS or row["id"] != item["id"]
            or row["content_sha256"] != content_digest(item)):
        raise GuideError("近場の審査対象が変更されています")
    checked, deadline = day(row["reviewed_on"]), day(row["valid_through"])
    if checked > today or not 0 <= (deadline - checked).days <= NEARBY_MAX_REVIEW_DAYS:
        raise GuideError("近場の審査期間が不正です")
    owner = row["owner_review"]
    if owner is None:
        # Historical dates remain readable. Editing either field cannot renew them.
        if checked != LEGACY_DAY or deadline != date(2026, 12, 18):
            raise GuideError("旧審査の確認日・期限は固定です")
    else:
        if (not isinstance(owner, dict) or set(owner) != set(SCOPE) | {"evidence", "town_notice"}
                or any(owner[k] != v for k, v in SCOPE.items())
                or not EVIDENCE.fullmatch(owner["evidence"]) or checked <= LEGACY_DAY):
            raise GuideError("個別審査の記録が不足しています")
        if item["id"] == HARIMA:
            if not EVIDENCE.fullmatch(owner["town_notice"]):
                raise GuideError("播磨町への連絡記録が必要です")
        elif owner["town_notice"] is not None:
            raise GuideError("他施設に町の連絡記録は使えません")
    status = ("expired" if deadline < today else
              "due_soon" if deadline - today <= timedelta(days=7) else "valid")
    return CardReview(status, checked, deadline, owner is not None)


def individual_reviews(root, items, now):
    """Keep bad records local to a single ID. A corrupt register never authorizes indexing."""
    ids = {t.get("id") for t in items}
    path = Path(root) / REGISTER
    # Retain support for older unrelated fixture collections without the image set.
    if not path.exists() and not ids.intersection(NEARBY_IMAGES):
        return None
    invalid = CardReview("invalid")
    try:
        today = now.astimezone(JST).date()
        document = read_json(path)
        legacy = read_json(Path(root) / "data/nearby_spots.json")
        rows = document["records"]
        if (type(document.get("schema_version")) is not int or document["schema_version"] != 1
                or set(document) != {"schema_version", "records"}
                or not isinstance(rows, list) or len(rows) != len(items) or len(ids) != len(items)
                or ids != set(NEARBY_IMAGES) - {"hero"} or {r["id"] for r in rows} != ids
                or day(legacy["reviewed_on"]) != LEGACY_DAY):
            raise GuideError("施設別審査台帳が不正です")
        by_id = {r["id"]: r for r in rows}
    except READ_FAILURES:
        return dict.fromkeys(ids, invalid)
    reviews = {}
    for item in items:
        key = item["id"]
        try:
            reviews[key] = assess(item, by_id[key], today)
        except READ_FAILURES:
            reviews[key] = invalid
    return reviews
