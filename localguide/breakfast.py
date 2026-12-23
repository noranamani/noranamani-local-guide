"""Self-contained comparison of two family quotes. No network, storage or affiliate markup."""

BREAKFAST_STYLE = """
.breakfast { --meal-ink: #193b34; --meal-teal: #09604c; color: var(--meal-ink); background: #fffefa;
  border: 1px solid #b8d4c9; border-radius: 18px; margin: 0 0 1.25rem; overflow-wrap: anywhere;
  scroll-margin-top: 6rem; font-variant-numeric: tabular-nums; }
.breakfast > summary { cursor: pointer; font-weight: 800; font-size: 1.1rem; padding: 1rem 1.25rem; color: #075847; }
.breakfast > summary::marker { color: #a55a13; }
.breakfast > summary:focus-visible, .breakfast input:focus-visible, .breakfast button:focus-visible,
.breakfast a:focus-visible { outline: 3px solid #9d4a0b; outline-offset: 3px; }
.breakfast .meal-wrap { padding: 0 clamp(.9rem, 3.6vw, 1.65rem) 1.4rem; }
.breakfast p { line-height: 1.7; margin: 0 0 .75rem; }
.breakfast .meal-help { font-size: .9rem; color: #435e54; }
.breakfast .meal-fields { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 1rem; margin: .9rem 0; }
.breakfast .meal-field { min-width: 0; display: flex; flex-direction: column; font-weight: 700; font-size: .95rem; gap: .3rem; }
.breakfast .meal-field span { display: flex; gap: .45rem; align-items: baseline; margin-top: auto; }
.breakfast .meal-field input { width: 100%; box-sizing: border-box; min-width: 0; min-height: 46px; padding: .65rem;
  border: 1px solid #839f96; border-radius: 9px; font-size: 1rem; font-weight: 600; background: white; color: var(--meal-ink); }
.breakfast [aria-invalid=true] { outline: 2px solid #a02e27; }
.breakfast .meal-answer { padding: 1rem 1.1rem; background: #eaf5ed; border-radius: 12px; border-left: 5px solid #14745b; }
.breakfast .meal-answer strong { font-size: clamp(1.06rem, 2vw, 1.35rem); line-height: 1.45; display: block; }
.breakfast .meal-answer p { margin: .45rem 0 0; }
.breakfast .meal-answer[data-error=true] { color: #822714; border-color: #b03d1d; background: #fff4e8; }
.breakfast .meal-actions { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;
  gap: .5rem; margin: .85rem 0; }
.breakfast .meal-actions a { font-weight: 750; padding: .65rem 0; text-underline-offset: .2em; }
.breakfast .meal-actions button { background: #fff; padding: .6rem .95rem; color: var(--meal-teal);
  font: inherit; font-weight: bold; border: 1px solid #789a88; border-radius: 9px; cursor: pointer; min-height: 44px; }
@media (max-width: 560px) {
  .breakfast .meal-fields { grid-template-columns: minmax(0,1fr); gap: .65rem; }
  .breakfast > summary { font-size: 1rem; padding: .9rem; }
}
"""


def _field(key, label, *, unit="円", hint="", default=""):
    value = f' value="{default}"' if default else ""
    return (
        f'<label class="meal-field" for="meal-{key}">{label}<span>'
        f'<input id="meal-{key}" inputmode="numeric" autocomplete="off" type="text"'
        f' placeholder="{hint}"{value}>{unit}</span></label>'
    )


def meal_panel(*, destinations=False, expanded=False):
    link = ('<a href="#budget-destinations">行き先別の宿泊案内へ（広告・PRを含む記事） ↓</a>'
            if destinations else "")
    return (
        '<details id="budget-breakfast" class="breakfast"' + (' open' if expanded else '') + '>'
        '<summary>素泊まりと朝食付き、家族全員でどちらが安い？</summary>'
        '<div class="meal-wrap">'
        '<p>同じ日程・人数で、子ども料金と税を含む<strong>全室・全泊分</strong>を比べます。'
        '朝食を外で食べる予算が決まっていなくても、同額になる目安が分かります。</p>'
        '<div class="meal-fields">'
        + _field("room", "素泊まりの宿泊費", hint="全員分の合計")
        + _field("plan", "朝食付きの宿泊費", hint="全員分の合計")
        + '</div><p class="meal-help">追加料金には、見積もりに含まれない駐車場代や添い寝料金などを入力します。'
          '朝食付きでも子どもの食事が別料金なら、その分を追加します。追加がなければ0円です。</p>'
          '<div class="meal-fields">'
        + _field("extra-room", "素泊まりの追加料金", default="0")
        + _field("extra-plan", "朝食付きの追加料金", default="0")
        + '</div><div class="meal-fields">'
        + _field("count", "比較する朝食の延べ食数（任意）", unit="食", hint="6人で2回なら12")
        + _field("outside", "外で食べる朝食代の総額（任意）", hint="全員・全回分")
        + '</div>'
          '<div id="meal-result" class="meal-answer" role="status" aria-live="polite" aria-atomic="true">'
          '<strong id="meal-headline">2つの宿泊費を入力してください。</strong>'
          '<p id="meal-detail" hidden></p><p id="meal-limit" hidden></p></div>'
          '<div class="meal-actions"><button id="meal-clear" type="button">朝食比較をリセット</button>'
        + link + '</div>'
          '<p class="meal-help">朝食付きの総額から素泊まりの総額を引いた差が、外で使える朝食代の目安です。'
          '宿の朝食時間や出発時刻、添い寝・食事の対象年齢もご確認ください。'
          'この比較は独立した試算です。旅行全体の計算には加算されません。入力は保存・送信しません。</p>'
          '</div></details>'
    )


BREAKFAST_JS = r"""
(function () {
  "use strict";
  function money(value) {
    if (value === null) { return null; }
    var s = String(value).trim().replace(/[０-９]/g, function (c) {
      return String.fromCharCode(c.charCodeAt(0) - 65248);
    }).replace(/，/g, ",");
    if (!s) { return null; }
    if (!/^(?:[0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2})$/.test(s)) { return NaN; }
    return Number(s.replace(/,/g, ""));
  }
  function mealQuote(raw) {
    var names = {room:"素泊まりの宿泊費", plan:"朝食付きの宿泊費", "extra-room":"素泊まりの追加料金",
      "extra-plan":"朝食付きの追加料金", count:"延べ食数", outside:"外で食べる朝食代の総額"};
    var data = {}, keys = Object.keys(names);
    for (var i = 0; i < keys.length; i++) {
      var key = keys[i], n = money(raw[key]);
      var min = key === "count" || key === "room" || key === "plan" ? 1 : 0;
      var max = key === "count" ? 10000 : 999999999;
      if (n !== null && (!Number.isSafeInteger(n) || n < min || n > max)) {
        return {invalid:key, message:names[key]+"は"+min+"〜"+max.toLocaleString("ja-JP")+"の整数で入力してください。"};
      }
      data[key] = n;
    }
    if (data.room === null || data.plan === null) { return {message:"2つの宿泊費を入力してください。"}; }
    if (data["extra-room"] === null || data["extra-plan"] === null) {
      return {message:"両方の追加料金を入力してください。追加がなければ0円です。"};
    }
    var room = data.room + data["extra-room"], plan = data.plan + data["extra-plan"];
    var threshold = plan - room;
    var outsideTotal = data.outside === null ? null : room + data.outside;
    return {room:room, plan:plan, threshold:threshold,
      maxPerMeal:threshold >= 0 && data.count !== null ? Math.floor(threshold / data.count) : null,
      mealCount:data.count, outsideTotal:outsideTotal,
      extraWithBreakfast:outsideTotal === null ? null : plan - outsideTotal,
      maxPlanQuote:outsideTotal === null ? null : outsideTotal - data["extra-plan"]};
  }
  function explain(q) {
    function yen(n) { return n.toLocaleString("ja-JP")+"円"; }
    if (q.message) { return [q.message, "", ""]; }
    var gap=q.threshold, delta=q.extraWithBreakfast, headline, detail, limit="";
    var threshold = gap < 0 ? "外の朝食代を足す前から、朝食付きが"+yen(-gap)+"安くなります。"
      : gap === 0 ? "外の朝食代が0円なら同額です。"
      : "外の朝食代が合計"+yen(gap)+"で同額です。";
    var one = q.maxPerMeal !== null && gap > 0 ?
      " 1食ずつ同じ金額なら、"+q.mealCount+"食で1食"+yen(q.maxPerMeal)+"までが素泊まりで同額以下の目安です。" : "";
    if (delta === null) {
      headline = threshold;
      detail = "追加料金込みで、素泊まりは"+yen(q.room)+"、朝食付きは"+yen(q.plan)+"です。"+one;
      if (gap > 0) { limit = "朝食代がこの差を超えると、朝食付きの方が安くなります。"; }
    } else {
      headline = delta === 0 ? "どちらも合計"+yen(q.plan)+"です。"
        : (delta > 0 ? "素泊まりと外での朝食" : "朝食付き")+"が"+yen(Math.abs(delta))+"安くなります。";
      detail = "素泊まりと外での朝食は"+yen(q.outsideTotal)+"、朝食付きは"+yen(q.plan)+"です。"+threshold+one;
      limit = q.maxPlanQuote <= 0 ? "朝食付きは追加料金だけで素泊まりと外での朝食の合計以上になります。"
        : "朝食付きの宿泊費が追加料金を除いて"+yen(q.maxPlanQuote)+"以下なら、素泊まりと外での朝食の合計を超えません。";
    }
    return [headline,detail,limit];
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports.mealQuote=mealQuote;
    module.exports.describeMeals=explain;
  }
  if (typeof document === "undefined") { return; }
  function setup() {
    function byId(id) { return document.getElementById(id); }
    var box=byId("budget-breakfast");
    if (!box) { return; }
    var keys=["room","plan","extra-room","extra-plan","count","outside"];
    function paint() {
      var raw={};
      keys.forEach(function (k) { raw[k]=byId("meal-"+k).value; });
      var q=mealQuote(raw), lines=explain(q);
      keys.forEach(function (k) { byId("meal-"+k).setAttribute("aria-invalid", String(q.invalid === k)); });
      byId("meal-result").setAttribute("data-error",String(!!q.invalid));
      ["headline","detail","limit"].forEach(function (key,i) {
        var row=byId("meal-"+key);
        row.hidden=!lines[i]; row.textContent=lines[i];
      });
    }
    keys.forEach(function (key) { byId("meal-"+key).addEventListener("input",paint); });
    byId("meal-clear").addEventListener("click",function () {
      keys.forEach(function (key) {
        var field=byId("meal-"+key); field.value=field.defaultValue;
      });
      paint(); byId("meal-room").focus();
    });
    function jump() {
      var hash=window.location.hash;
      if (hash === "#budget-breakfast") { box.open=true; }
      if (hash === "#budget-destinations" && byId("budget-destinations")) {
        byId("budget-destinations").open=true;
      }
    }
    if (typeof window !== "undefined" && window.location && window.addEventListener) {
      window.addEventListener("hashchange",jump); jump();
    }
    paint();
  }
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded",setup); }
  else { setup(); }
}());
"""
