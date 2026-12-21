"""Read-only renewal notices for CSV access and independently reviewed content."""
import os
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from localguide.core import GuideError, JST, now_jst, parse_time, read_json
from localguide.curated_events import event_state, read_curated_events
from localguide.nearby_guides import NEARBY_MAX_REVIEW_DAYS, NEARBY_MIN_SPOTS, reviewed_nearby
from localguide.nearby_review import individual_reviews
from localguide.travel_guides import MAX_SEO_REVIEW_AGE, reviewed_guides

REVIEW_AGE = timedelta(days=30)
REMIND_BEFORE = timedelta(days=7)
READ_ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, IndexError)
LABEL = {"valid": "有効", "due_soon": "7日以内に再審査", "expired": "期限切れ", "invalid": "要確認"}


def review_status(checked, now, limit):
    if checked > now:
        return "invalid"
    remaining = limit - (now - checked)
    if remaining < timedelta(0):
        return "expired"
    return "due_soon" if remaining <= REMIND_BEFORE else "valid"


def inspect_sources(config, now):
    notices = []
    for source in config["sources"]:
        if source.get("enabled") is not True:
            continue
        source_id = source["id"]
        if not re.fullmatch(r"[a-z0-9_-]{1,80}", source_id):
            raise GuideError("審査対象IDが不正です")
        checked = parse_time(source["checked_at"])
        status = review_status(checked, now, REVIEW_AGE)
        notices.append((source_id, status, checked.isoformat()))
    return notices, any(status in {"invalid", "expired"} for _, status, _ in notices)


def nearby_review(root, now):
    items = reviewed_nearby(root)
    if len(items) < NEARBY_MIN_SPOTS:
        return f"{len(items)}施設、検索対象の最低件数未満", False
    reviews = individual_reviews(root, items, now)
    if reviews is not None:
        counts = Counter(r.state for r in reviews.values())
        if counts["invalid"]:
            raise GuideError("施設別の審査根拠・本文・画像・期限を確認してください")
        lines = [f"{len(items)}施設、確認期限内 {counts['valid'] + counts['due_soon']}件、"
                 f"期限切れ {counts['expired']}件（日本時間、当日含む）"]
        for name, row in sorted(reviews.items()):
            lines.append(f"{name} {row.deadline}まで {LABEL[row.state]}")
        return " / ".join(lines), counts["valid"] != len(items)
    checked = date.fromisoformat(read_json(root / "data/nearby_spots.json")["reviewed_on"])
    age = timedelta(days=NEARBY_MAX_REVIEW_DAYS)
    status = review_status(checked, now.astimezone(JST).date(), age)
    if status == "invalid":
        raise GuideError("近場の確認日が未来です")
    return f"{len(items)}施設、{checked + age} まで（日本時間、当日含む）・{LABEL[status]}", status != "valid"


def travel_review(root, now):
    data = read_json(root / "data/travel_guides.json")
    if not isinstance(data["items"], list):
        raise GuideError("旅行ガイドの形式が不正です")
    guides = reviewed_guides(data, now)
    if len(guides) != len(data["items"]):
        raise GuideError("旅行の確認日時が未来です")
    dates = [parse_time(g["last_reviewed_at"]) for g in guides if g["review_status"] == "approved"]
    if not dates:
        return "承認済み記事なし", False
    counts = Counter(review_status(t, now, MAX_SEO_REVIEW_AGE) for t in dates)
    until = min(dates) + MAX_SEO_REVIEW_AGE
    due, expired = counts["due_soon"], counts["expired"]
    return (f"承認済み{len(dates)}件、7日以内{due}件、期限切れ{expired}件、"
            f"最短の期限 {until.isoformat()}"), bool(due or expired)


def event_review(root, now):
    hours = read_json(root / "config/page_rules.json")["review"]["stale_event_after_hours"]
    if type(hours) is not int or hours <= 0:
        raise GuideError("確認からの有効時間が不正です")
    events = read_curated_events(root, now)
    counts = Counter()
    soon = 0
    for event in events:
        state = event_state(event, now, hours)
        counts[state] += 1
        if state == "approved":
            until = parse_time(event["checked_at"]) + timedelta(hours=hours)
            soon += until <= now + timedelta(days=1)
    return (f"{hours}時間以内の承認済み{counts['approved']}件（うち残り24時間以内{soon}件）、"
            f"要再確認{counts['needs_recheck']}件、終了等{counts['expired']}件"), bool(soon or counts["needs_recheck"])


def report_for(root, now):
    lines = [
        "## はりまよりみち・情報源審査期限",
        "",
        "審査日の自動延長や情報源の自動有効化は行いません。",
        "",
        "| 情報源 | 審査状態 | 前回の人手確認 |",
        "|---|---|---|",
    ]
    try:
        notices, failed = inspect_sources(read_json(root / "config/sources.json"), now)
    except READ_ERRORS:
        notices, failed = [], True
        lines.append("| CSV | 読み取り・形式を要確認 | - |")
        print("::error title=情報源審査期限::CSVの審査設定を確認してください。")
    else:
        if not notices:
            lines.append("| 有効化済み情報源なし | - | - |")
    for source_id, status, checked_at in notices:
        lines.append(f"| {source_id} | {LABEL[status]} | {checked_at} |")
        if status != "valid":
            level = "warning" if status == "due_soon" else "error"
            print(f"::{level} title=情報源審査期限::{source_id} {LABEL[status]}。"
                  "公式規約・robots・CSVを人手で再確認してください。")
    lines.extend(["", "### 検索対象の確認期限と個別イベントの掲載期限", "",
                  "近場・旅行の期限超過は次の生成時に検索対象から外れます。閲覧は継続できます。", ""])
    for name, check in (("近場", nearby_review), ("旅行", travel_review), ("手動イベント", event_review)):
        try:
            message, warn = check(root, now)
        except READ_ERRORS:
            message, warn, failed = "読み取り・形式・確認日時を要確認", False, True
            print(f"::error title={name}::{message}")
        if warn:
            print(f"::warning title={name}の再確認::{message}")
        lines.append(f"- {name}　{message}")
    return "\n".join(lines) + "\n", failed


def main():
    report, failed = report_for(Path(__file__).resolve().parents[1], now_jst())
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(report)
    else:
        print(report)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
