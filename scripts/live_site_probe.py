"""Public Cloudflare Pages verification, covering every current HTML/CSS/image.

Only this site's hostname is contacted. External source and ad links are
checked offline, but never fetched.
"""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from localguide.core import read_json
from localguide.search_console import SEARCH_CONSOLE_FILE, SEARCH_CONSOLE_CONTENT
from localguide.analytics import GA4_TAG, GA4_ID

BASE = "https://harima-yorimichi.pages.dev"
MISSING_ROUTE = "/site-check/missing-page"
LIMIT_BYTES = 2 * 1024 * 1024
# Cloudflare Pages may need a few minutes to build after a main merge.
MAX_ATTEMPTS = 20
RETRY_SECONDS = 12
PAGES = {
    "/": ("はりまよりみち",),
    "/official-events.html": ("地域のイベント情報を探す",
                              "高砂市 イベントカレンダー",
                              "播磨町 イベントカレンダー",
                              "稲美町 イベントカレンダー",
                              "姫路市 子ども・子育てイベント検索"),
    "/nearby.html": ("姫路科学館", "姫路市立水族館", "姫路市立動物園"),
    "/travel.html": ("家族旅行", "trip-himeji-ako-family-one-night.html", "travel-budget.html"),
    "/travel-budget.html": ("travel-budget.js", 'id="budget-total"',
                            'id="budget-lodging-limit"', 'id="budget-room-limit"'),
    "/trip-himeji-ako-family-one-night.html": ("姫路と赤穂1泊2日",),
    "/places.html": ("明石市立天文科学館",),
}
ROBOTS_META = re.compile(r'<meta\s+name="robots"\s+content="([^"]+)"', re.I)
CANONICAL_META = re.compile(r'<link\s+rel="canonical"\s+href="([^"]+)"', re.I)
MIME = {".html": "text/html", ".css": "text/css", ".txt": "text/plain",
        ".xml": "application/xml",
        ".svg": "image/svg+xml", ".webp": "image/webp", ".js": "text/javascript"}


class References(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ("a", "link") and values.get("href"):
            self.links.append(values["href"])
        if tag in ("img", "source") and values.get("src"):
            self.links.append(values["src"])


def inventory(root):
    output = Path(root) / "docs"
    files = read_json(output / ".guide-manifest.json").get("files")
    if (not isinstance(files, list) or any(not isinstance(n, str) for n in files)
            or len(set(files)) != len(files)):
        raise ValueError("生成ファイル一覧が不正です")
    if not {"index.html", "nearby.html", "places.html", "official-events.html",
            "travel.html", "styles.css", "travel-budget.html", "travel-budget.js"} <= set(files):
        raise ValueError("主要ページが生成されていません")
    result = []
    for name in sorted(files):
        if name == "_headers":
            continue
        if not name or name.startswith(".") or Path(name).name != name or "\\" in name:
            raise ValueError("生成ファイル名が安全でありません")
        if Path(name).suffix in MIME:
            path = output / name
            if path.is_symlink() or not path.is_file():
                raise ValueError("生成ファイルが存在しません")
            result.append(name)
    return result


def url_path(name):
    if name == "404.html":
        return MISSING_ROUTE
    return "/" if name == "index.html" else "/" + name


def evaluate(path, body, headers, expected_robots="noindex,follow", expected_canonical=None):
    errors = []
    remote_robots = ROBOTS_META.findall(body)
    if remote_robots != [expected_robots]:
        errors.append("検索登録metaが生成物と一致しません")
    canonical = CANONICAL_META.findall(body)
    if canonical != ([expected_canonical] if expected_canonical else []):
        errors.append("canonicalが生成物と一致しません")
    for value in PAGES.get(path, ()):
        if value not in body:
            errors.append("主要な表示内容が不足: " + value)
    robot_header = headers.get("X-Robots-Tag") or headers.get("x-robots-tag")
    if robot_header:
        if "noindex" in robot_header.lower() and expected_robots == "index,follow":
            errors.append("HTTPヘッダーが検索登録を禁止しています")
        elif "noindex" not in robot_header.lower() and expected_robots == "noindex,follow":
            errors.append("HTTP robots指定が不正です")
    return errors


def local_reference_errors(route, html, expected):
    parser = References()
    parser.feed(html)
    errors = []
    for link in parser.links:
        url = urlsplit(link)
        if url.scheme in ("http", "https") and url.hostname != urlsplit(BASE).hostname:
            continue
        if url.scheme and url.scheme != "https":
            errors.append("ローカルリンクの形式が不正")
            continue
        if url.netloc and url.hostname != urlsplit(BASE).hostname:
            continue
        if not url.path:
            continue
        path = urlsplit(urljoin(route, url.path)).path.lstrip("/") or "index.html"
        # Pages serves extensionless routes for generated HTML files.
        # Accept only a known HTML file, never an arbitrary missing asset.
        if path not in expected and not (not Path(path).suffix and path + ".html" in expected):
            errors.append("配信対象外の内部リンク: " + path)
    return errors


def fetch(path):
    request = Request(BASE + path, headers={
        "User-Agent": "harima-yorimichi-live-smoke/2.0",
        "Accept": "*/*", "Accept-Encoding": "identity"})
    try:
        result = urlopen(request, timeout=20)
    except HTTPError as exc:
        if path != MISSING_ROUTE or exc.code != 404:
            raise
        result = exc
    with result as response:
        final = urlsplit(response.geturl())
        if final.scheme != "https" or final.hostname != urlsplit(BASE).hostname:
            raise ValueError("未許可ホストへのリダイレクト")
        if path == MISSING_ROUTE:
            if response.status != 404 or response.geturl() != BASE + path:
                raise ValueError("存在しないURLに直接404が返りません")
        elif response.status != 200:
            raise ValueError("HTTP 200以外")
        data = response.read(LIMIT_BYTES + 1)
        if not data or len(data) > LIMIT_BYTES:
            raise ValueError("配信ファイルのサイズ異常")
        return data, dict(response.headers)


def check(name, root, expected, loader=fetch):
    route = url_path(name)
    data, headers = loader(route)
    mime = MIME[Path(name).suffix]
    actual = (headers.get("Content-Type") or headers.get("content-type") or "").split(";")[0].strip().lower()
    # Cloudflare Pages serves static JavaScript as application/javascript.
    # text/javascript is also valid; do not allow HTML fallback responses.
    valid_alternate = (Path(name).suffix == ".js" and actual == "application/javascript") or (
        Path(name).suffix == ".xml" and actual == "text/xml")
    if actual != mime and not valid_alternate:
        return ["Content-Type不一致: " + name + " (" + actual + ")"]
    if name == SEARCH_CONSOLE_FILE:
        local = (Path(root) / "docs" / name).read_bytes()
        if local != SEARCH_CONSOLE_CONTENT.encode("utf-8") or data != local:
            return ["Search Console確認ファイルの本文不一致: " + name]
        return []
    if mime == "text/html":
        html = data.decode("utf-8")
        local_html = (Path(root) / "docs" / name).read_text(encoding="utf-8")
        local_robots = ROBOTS_META.findall(local_html)
        local_canonicals = CANONICAL_META.findall(local_html)
        if len(local_robots) != 1 or len(local_canonicals) > 1:
            return ["生成物のmetaが不正: " + name]
        errors = evaluate(route, html, headers, local_robots[0],
                          local_canonicals[0] if local_canonicals else None) + local_reference_errors(route, html, expected)
        if name == "404.html":
            # The origin can append its configured beacon immediately before </body>.
            beacon = (r"""<!-- Cloudflare Pages Analytics --><script defer src=['"]https://static\.cloudflareinsights\.com/"""
                      r"""beacon\.min\.js['"] data-cf-beacon=['"][^<>]{2,110}['"]></script>"""
                      r"""<!-- Cloudflare Pages Analytics -->(?=</body></html>)""")
            if re.sub(beacon, "", html, count=1) != local_html:
                errors.append("404案内の本文が生成物と一致しません")
        # The title is generated by site.py, not duplicated as a stale literal
        # in this probe. Keep the required calculator control checks as well.
        if name == "travel-budget.html":
            title = re.compile(r"<title>([^<]+)</title>", re.I)
            local_titles = title.findall(local_html)
            if len(local_titles) != 1 or title.findall(html) != local_titles:
                errors.append("旅行費用計算の公開タイトルが生成物と一致しません: " + name)
        # A 200 response and the permanent facility headings alone cannot prove
        # that a reviewed nearby text correction has propagated. Compare just
        # the generated card markup, independent of time-varying page sections.
        if name in {"index.html", "nearby.html"}:
            card_class = "nearby-preview-card" if name == "index.html" else "nearby-card"
            cards = re.compile(r'<article class="card ' + card_class + r'"(?: [^>]*)?>.*?</article>', re.S)
            if cards.findall(local_html) != cards.findall(html):
                errors.append("近場施設カードの公開内容が生成物と一致しません: " + name)
        # Check actual HTML without loading the external script or sending events.
        if html.count(GA4_TAG) != local_html.count(GA4_TAG) or (
                GA4_TAG not in local_html and ("googletagmanager.com/gtag/js" in html or GA4_ID in html)):
            errors.append("GA4タグが生成物と一致しません: " + name)
        if GA4_TAG in local_html and ("googletagmanager.com/gtag/js" not in html or
                                    html.count("googletagmanager.com/gtag/js") != 1):
            errors.append("GA4タグが欠落・重複: " + name)
        if name == "about.html" and GA4_TAG in local_html and "Google Analyticsオプトアウトアドオン" not in html:
            errors.append("GA4プライバシー説明が不足: " + name)
        # Compare the seasonal and budget paths against this build, including
        # their removal after the season or the review window.
        if name in {"index.html", "official-events.html", "travel-budget.html"}:
            for pattern in (r'href="official-events\.html#winter-plan"',
                            r'<section class="notice" aria-labelledby="winter-plan">.*?</section>',
                            r'<details id="budget-destinations">.*?</details>'):
                if re.findall(pattern, local_html, re.S) != re.findall(pattern, html, re.S):
                    errors.append("季節案内・宿泊導線が生成物と一致しません: " + name)
                    break
        # The original owner-issued anchors must survive the production build.
        # Compare markup without following or loading any advertising link.
        if name.startswith("trip-"):
            # Compare the actual article's generated related-guide section.
            # A successful HTTP response alone cannot prove this deployment.
            related = re.compile(r'<section class="notice" aria-labelledby="related-travel-title">.*?</section>', re.S)
            if related.findall(local_html) != related.findall(html):
                errors.append("関連記事の公開内容が生成物と一致しません: " + name)
            # Related guides and ad tags can already match on the previous
            # deployment. Check the dated notice, actual estimate and links
            # in the same response, including removal during a rollback.
            if "stay-six" in local_html or "stay-six" in html:
                for pattern in (r'<section class="notice"><h2>掲載状況</h2>.*?</section>',
                                r'<section id="stay-six"[^>]*>.*?</section>',
                                r'<a href="#stay-six">.*?</a>',
                                r'<a href="travel-budget\.html#budget-breakfast">.*?</a>'):
                    if re.findall(pattern, local_html, re.S) != re.findall(pattern, html, re.S):
                        errors.append("休館案内・6人分の試算・宿泊比較が生成物と一致しません: " + name)
                        break
            anchors = re.compile(r'<a href="https://hb\.afl\.rakuten\.co\.jp/hgc/[^"]+"[^>]*>.*?</a>', re.S)
            local_ads, remote_ads = anchors.findall(local_html), anchors.findall(html)
            if local_ads != remote_ads:
                errors.append("楽天広告HTMLが生成物と一致しません: " + name)
            if local_ads and ("広告・PR：この記事には" not in html or "成果報酬が発生する場合があります" not in html):
                errors.append("広告表記が不足: " + name)
        return errors
    if mime == "image/webp" and (data[:4] != b"RIFF" or data[8:12] != b"WEBP"):
        return ["WebPの形式が不正: " + name]
    local = (Path(root) / "docs" / name).read_bytes()
    if hashlib.sha256(local).digest() != hashlib.sha256(data).digest():
        return ["画像・CSS・JavaScriptが生成物と一致しません: " + name]
    return []


def main():
    root = Path(__file__).resolve().parents[1]
    names = inventory(root)
    expected = set(names)
    pending = set(names)
    errors = {}
    for attempt in range(MAX_ATTEMPTS):
        for name in sorted(pending):
            try:
                problems = check(name, root, expected)
            except (HTTPError, URLError, TimeoutError, OSError, UnicodeError,
                    ValueError) as exc:
                problems = ["取得・配信の検証失敗: " + type(exc).__name__]
            if problems:
                errors[name] = problems
                print("未確認:", name, " / ".join(problems), flush=True)
            else:
                pending.discard(name)
                errors.pop(name, None)
                print("OK:", name, flush=True)
        if not pending:
            pages = sum(n.endswith(".html") and n != SEARCH_CONSOLE_FILE for n in names)
            print(f"全公開ファイルの検証成功: HTML {pages}件 / CSS・画像 {len(names)-pages}件"
                  f" / 合計 {len(names)}件", flush=True)
            return 0
        if attempt < MAX_ATTEMPTS - 1:
            print(f"Cloudflare反映確認を再試行 ({attempt + 1}/{MAX_ATTEMPTS})", flush=True)
            time.sleep(RETRY_SECONDS)
    for name, messages in errors.items():
        print("FAIL:", name, " / ".join(messages), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
