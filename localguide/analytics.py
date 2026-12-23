"""Owner-approved GA4 tag for the official site, excluding the budget calculator.

The exact generated block is approved separately; arbitrary scripts remain invalid.
The hostname guard prevents analytics on Cloudflare preview deployment URLs.
"""
from .core import GuideError
from .search_console import verification_origin, SEARCH_CONSOLE_FILE

GA4_ID = "G-MZ1SH2N3JH"
GA4_TAG = """<!-- Google tag (gtag.js) -->
<script>
(function () {
  if (location.origin !== "https://harima-yorimichi.pages.dev") return;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", "G-MZ1SH2N3JH", {allow_google_signals:false,allow_ad_personalization_signals:false});
  var script = document.createElement("script");
  script.async = true;
  script.src = "https://www.googletagmanager.com/gtag/js?id=G-MZ1SH2N3JH";
  document.head.appendChild(script);
  document.addEventListener("click", function (event) {
    if (event.isTrusted === false || event.defaultPrevented) return;
    try {
      var link = event.target && event.target.closest && event.target.closest("a[href]");
      if (!link) return;
      var url = new URL(link.href, location.origin);
      if (url.origin === location.origin &&
          (url.pathname === "/travel-budget" || url.pathname === "/travel-budget.html")) {
        window.gtag("event", "travel_budget_open");
        return;
      }
      if (url.origin !== "https://hb.afl.rakuten.co.jp" ||
          !url.pathname.startsWith("/hgc/") || !link.relList.contains("sponsored") ||
          !link.closest(".travel-booking-reference")) return;
      window.gtag("event", "affiliate_click", {
        item_category: "travel_lodging",
        link_placement: link.querySelector("img") ? "travel_lodging:image" : "travel_lodging:text"
      });
    } catch (ignored) {
      // Never interfere with the visitor's navigation.
    }
  }, {passive:true});
}());
</script>
"""
GA4_PRIVACY = (
    '<h3>Google Analyticsによるアクセス解析</h3>'
    '<p>当サイトはサイト改善のためGoogle Analytics 4を利用し、ページ閲覧、流入元、'
    '外部リンクのクリックなどの利用状況を把握します。旅行の広告クリックと費用計算ページへの移動も計測します。'
    'これらの独自イベントに広告URL全文・計算入力値・予約内容は含めません。'
    'Cookie等を使用し、ページURL・'
    '閲覧情報・端末やブラウザに関する情報等がGoogleへ送信されます。'
    '広告向けGoogleシグナルと広告のパーソナライズは無効に設定しています。'
    '旅行費用計算ツールのページにはGoogle Analyticsタグを設置せず、'
    '入力した人数、年齢区分、割引、金額や計算結果をGoogle Analyticsに送信しません。</p>'
    '<p>情報の取扱いは<a href="https://policies.google.com/technologies/partner-sites?hl=ja" '
    'rel="noopener noreferrer">Googleのサービスを使用するサイトから収集した情報の使用方法</a>をご覧ください。'
    'ブラウザのCookie設定や<a href="https://tools.google.com/dlpage/gaoptout?hl=ja" '
    'rel="noopener noreferrer">Google Analyticsオプトアウトアドオン</a>により計測を制限できます。</p>'
)


def analytics_tag(site_url, filename):
    if (verification_origin(site_url) and filename.endswith(".html")
            and filename not in {"travel-budget.html", "404.html", SEARCH_CONSOLE_FILE}):
        return GA4_TAG
    return ""


def without_approved_analytics(html, site_url, filename):
    """Remove exactly the reviewed block before the existing strict parser."""
    expected = analytics_tag(site_url, filename)
    if expected:
        if html.count(expected) != 1 or not html.split("</head>", 1)[0].endswith(expected):
            raise GuideError("GA4タグの欠落・重複・配置不正")
        return html.replace(expected, "", 1)
    if GA4_TAG in html:
        raise GuideError("GA4計測対象外のページにタグがあります")
    return html
