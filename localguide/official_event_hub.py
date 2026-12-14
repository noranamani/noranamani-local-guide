"""Curated official event directory: human-reviewed links, no network collection."""
from datetime import date
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit

from .core import GuideError, read_json, safe_url
from .validation import inspect_text

OFFICIAL_HOSTS = frozenset({
    "www.city.kakogawa.lg.jp",
    "www.city.himeji.lg.jp",
    "www.city.akashi.lg.jp",
    "www.yokoso-akashi.jp",
    "www.am12.jp",  # 明石市立天文科学館の公式イベント案内
    "hyogo-akashipark.jp",
    "web.pref.hyogo.lg.jp",
    "www.city.takasago.lg.jp",
    "www.town.harima.lg.jp",
    "www.town.hyogo-inami.lg.jp",
    "e-harima-tourism.jp",
})
FIELDS = frozenset({"id", "name", "municipality", "category", "url", "summary"})


def official_event_links(root):
    """Read owner-reviewed outbound links only; never access their websites."""
    path = Path(root) / "data/official_event_links.json"
    if not path.exists():
        return [], None
    raw = read_json(path)
    if (not isinstance(raw, dict)
            or set(raw) != {"schema_version", "policy", "reviewed_on", "items"}
            or raw["schema_version"] != 1
            or raw["policy"] != "manual_official_links_only"):
        raise GuideError("公式イベントリンク集の形式または公開方針が不正です")
    try:
        date.fromisoformat(raw["reviewed_on"])
    except (TypeError, ValueError) as exc:
        raise GuideError("公式イベントリンクの確認日が不正です") from exc
    items = raw["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 20:
        raise GuideError("公式イベントリンクの件数が不正です")
    inspect_text(raw)
    ids, urls = set(), set()
    for item in items:
        if not isinstance(item, dict) or set(item) != FIELDS:
            raise GuideError("公式イベントリンクの項目が不正です")
        for key in FIELDS - {"url"}:
            value = item[key]
            if (not isinstance(value, str) or not 1 <= len(value) <= 180
                    or any(ch in value for ch in "<>\r\n\x00")):
                raise GuideError("公式イベントリンクに不正な文言があります")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item["id"]):
            raise GuideError("公式イベントリンクのIDが不正です")
        url = safe_url(item["url"])
        if urlsplit(url).hostname not in OFFICIAL_HOSTS:
            raise GuideError("イベントリンクは審査済みの公式ドメインに限定します")
        if item["id"] in ids or url in urls:
            raise GuideError("公式イベントリンクが重複しています")
        ids.add(item["id"])
        urls.add(url)
    return items, raw["reviewed_on"]


DAY_ROUTES = {
    "加古川市": ("kakogawa-harima-history-family-day-trip", "加古川・播磨町"),
    "播磨町": ("kakogawa-harima-history-family-day-trip", "加古川・播磨町"),
    "明石市": ("akashi-science-park-family-day-trip", "明石"),
    "姫路市": ("himeji-tegara-family-day-trip", "姫路"),
}


def _official_card(item):
    name = escape(item["name"], quote=True)
    kind = escape(item["category"], quote=True)
    summary = escape(item["summary"], quote=True)
    url = escape(item["url"], quote=True)
    return (
        f'<article class="card event-source-card" id="{escape(item["id"], quote=True)}">'
        f'<p class="muted">{kind}</p><h3>{name}</h3>'
        f'<p>{summary}</p><a href="{url}" rel="noopener noreferrer" '
        f'aria-label="公式イベント案内を確認する：{name}">公式イベント案内を確認する →</a></article>'
    )


def event_finder_body(links, reviewed_on, curated_cards="", community_section="", *,
                      day_trips=(), nearby=False, overnight=False, budget=False):
    """Render verified local entries separately from outbound official directories."""
    curated_section = (
        '<section class="home-section" aria-label="個別の開催情報">'
        '<h2>主催者公式で確認した開催情報</h2>'
        '<p>開催日と会場を人手で確認し、期限内のものだけご案内しています。</p>'
        '<div class="cards">' + curated_cards + '</div></section>'
        if curated_cards else '<p class="muted">個別イベントの掲載は現在準備中です。地域を選ぶと公式案内へ進めます。</p>'
    )
    groups = {}
    for item in links:
        groups.setdefault(item["municipality"], []).append(item)
    jumps, sections = [], []
    # Prefer the local listings, then the two wide-area directories.
    for area in sorted(groups, key=lambda name: name in {"兵庫県", "東播磨地域"}):
        items = groups[area]
        # Keep existing card IDs. Underscores cannot appear in source IDs.
        anchor = "guide_" + escape(items[0]["id"], quote=True)
        title = escape(area, quote=True)
        jumps.append(f'<a href="#{anchor}">{title}</a>')
        route_id, label = DAY_ROUTES.get(area, (None, None))
        day_link = (f'<a href="trip-{route_id}.html">{label}の日帰りコースを見る →</a>'
                    if route_id and route_id in day_trips else "")
        sections.append(
            f'<section class="event-area" aria-labelledby="{anchor}">'
            f'<h2 id="{anchor}" tabindex="-1">{title}の公式案内</h2>'
            '<div class="cards">' + "".join(_official_card(item) for item in items) + '</div>'
            '<div class="event-paths">' + day_link +
            '<a href="#event_areas">地域を選び直す ↑</a></div></section>'
        )
    options = []
    if nearby:
        options.append('<a href="nearby.html">近場の遊び場を探す</a>')
    if day_trips:
        options.append('<a href="travel.html#travel-day">日帰りコースを比べる</a>')
    if budget:
        options.append('<a href="travel-budget.html#budget-costs">家族の交通費・入場料を試算</a>')
    if overnight:
        options.append('<a href="travel.html#travel-overnight">宿泊を含む旅程を見る</a>')
    planning = ('<details class="event-plan"><summary>ほかの行き先や費用を調べる</summary>'
                '<div class="event-paths">' + "".join(options) + '</div></details>') if options else ""
    return (
        curated_section + '<section class="listing-lead" aria-label="公式イベントの探し方">'
        '<h2 id="event_areas" tabindex="-1">地域から公式案内を探す</h2>'
        '<nav class="event-jump" aria-labelledby="event_areas">' + "".join(jumps) + '</nav>'
        + planning +
        '<p class="listing-lead__disclaimer">当サイトがイベント日程や空席を自動取得・転載しているわけではありません。'
        '日付・料金・対象・予約条件・中止は各主催者の最新の案内をご確認ください。</p>'
        f'<p class="muted">リンクの最終編集確認日：{escape(reviewed_on, quote=True)}</p>'
        '</section>' + "".join(sections) + community_section
    )
