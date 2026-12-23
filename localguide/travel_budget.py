"""An entirely client-side family-trip cost estimator for Harima Yorimichi.

The visitor supplies all prices and eligibility. No facility fee, disability
discount or total booking quote is inferred from an unverified source.
"""

import json
from html import escape

from .breakfast import BREAKFAST_JS, BREAKFAST_STYLE, meal_panel

FARE_CATEGORIES = (
    ("adult", "大人", 2),
    ("high", "高校生", 0),
    ("middle", "中学生", 0),
    ("elementary", "小学生", 2),
    ("preschool", "未就学児", 0),
)

# Historical, explicitly selected article examples, not live prices.
TRIP_EXAMPLES = {
    "okayama-kurashiki-family-one-night": {
        "label": "岡山・倉敷1泊2日",
        "reviewed_on": "2026-12-04",
        "people_label": "大人2人・中学生2人・小学生2人",
        "counts": [2, 0, 2, 2, 0],
        "tickets": 1900,
        "conditions": "後楽園・岡山城の大人共通券と自然史博物館の常設展のみ。子どもは中学生以下。",
    },
    "naruto-tokushima-family-one-night": {
        "label": "鳴門・徳島1泊2日",
        "reviewed_on": "2026-12-04",
        "people_label": "大人2人・高校生1人・中学生1人・小学生2人",
        "counts": [2, 1, 1, 2, 0],
        "tickets": 4720,
        "conditions": "渦の道・エディ共通券、通常の土日の博物館常設展、あすたむらんど無料入園のみ。",
    },
    "himeji-tegara-family-day-trip": {
        "label": "姫路・手柄山の日帰り旅", "reviewed_on": "2026-12-04",
        "people_label": "大人2人・中学生2人・小学生2人（6歳以上）",
        "counts": [2, 0, 2, 2, 0], "tickets": 1600,
        "conditions": "動物園・温室植物園の通常料金、モノレール展示室の無料入館。特別な免除なし。",
    },
    "akashi-science-park-family-day-trip": {
        "label": "明石の日帰り旅", "reviewed_on": "2026-12-04",
        "people_label": "大人2人・高校生1人・中学生1人・小学生2人",
        "counts": [2, 1, 1, 2, 0], "tickets": 1400,
        "conditions": "天文科学館の通常観覧料、明石公園・商店街の散策のみ。",
    },
}


def example_anchor(guide_id):
    return "budget-example-" + guide_id if guide_id in TRIP_EXAMPLES else None


def example_panel(guide_ids):
    cards = []
    for guide_id, example in TRIP_EXAMPLES.items():
        if guide_id not in guide_ids:
            continue
        cards.append(
            '<div class="budget-example" id="' + example_anchor(guide_id) + '">'
            '<h3>' + escape(example["label"]) + '</h3>'
            '<p>' + escape(example["people_label"]) + '：入場料例 ' +
            format(example["tickets"], ",") + '円</p>'
            '<p class="budget-muted">料金確認日：' + example["reviewed_on"] + '。' +
            escape(example["conditions"]) + '</p>'
            '<button type="button" class="budget-reset" id="budget-apply-' + guide_id +
            '">この人数・入場料例を反映</button> '
            '<a href="trip-' + guide_id + '.html">記事と公式情報を見る</a></div>'
        )
    if not cards:
        return ""
    return ('<section class="budget-panel budget-examples" aria-labelledby="budget-example-title">'
            '<h2 id="budget-example-title">旅行記事の入場料例から計算</h2>'
            '<p>ボタンを押すと人数と「別施設の入場料」の合計を置き換え、'
            '重複計算防止のため1施設分の入場料計算をオフにします。'
            '交通費・宿泊費・食費などは現在の入力を維持します。</p>'
            '<p class="budget-muted">確認日時点の入場料例であり、現在の料金や旅行総額ではありません。'
            '人数を変更した場合は入場料も再計算し、料金・割引条件は公式案内を確認してください。</p>'
            + "".join(cards) +
            '<p id="budget-example-status" role="status" aria-live="polite"></p></section>')


BUDGET_STYLE = BREAKFAST_STYLE + """
/* Family trip budget calculator: local component styles only. */
.budget-intro { max-width: 72ch; margin: 0 0 1.3rem; }
.budget-intro .budget-eyebrow { color: #256451; font-weight: 800; letter-spacing: .07em; }
.budget-layout { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(265px, .9fr); gap: 1.3rem; align-items: start; }
.budget-entry { display: grid; gap: 1.2rem; min-width: 0; }
.budget-panel, .budget-result { border: 1px solid #d8e6db; border-radius: 18px; background: #fffefa; padding: clamp(1rem, 3vw, 1.4rem); min-width: 0; }
.budget-panel legend { font-size: 1.14rem; font-weight: 800; padding: 0 .35rem; }
.budget-panel p { margin: .45rem 0 1rem; }
.budget-fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .85rem; }
.budget-field { display: flex; flex-direction: column; min-width: 0; gap: .25rem; font-size: .92rem; font-weight: 650; }
.budget-field input { display: block; width: 100%; min-width: 0; border: 1px solid #9aafa2; border-radius: 8px; background: white; padding: .65rem .6rem; font: inherit; color: #203a34; }
.budget-field input:focus-visible, .budget-reset:focus-visible { outline: 3px solid #a35f0b; outline-offset: 2px; }
.budget-field small { font-size: .75rem; font-weight: 400; color: #526a61; }
.budget-fare { border: 1px solid #e1e8df; border-radius: 12px; margin: .8rem 0 0; padding: .85rem; }
.budget-fare legend { font-size: 1rem; font-weight: 700; }
.budget-fare-fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .6rem; }
.budget-checkbox { display: flex; gap: .65rem; align-items: center; font-weight: 800; cursor: pointer; }
.budget-checkbox input { inline-size: 1.25rem; block-size: 1.25rem; accent-color: #096858; flex: none; }
.budget-tickets[disabled] { opacity: .5; }
.budget-muted { color: #526a61; font-size: .85rem; }
.budget-result { position: sticky; top: 1rem; background: #f0f7f0; }
.budget-result h2 { margin: 0 0 .6rem; }
.budget-amount { font-size: clamp(1.7rem, 5vw, 2.55rem); line-height: 1.3; font-weight: 850; color: #075847; font-variant-numeric: tabular-nums; }
.budget-result dl { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: .6rem .5rem; margin: 1.1rem 0; }
.budget-result dt { color: #3a594b; }
.budget-result dd { margin: 0; font-weight: 800; text-align: right; font-variant-numeric: tabular-nums; }
.budget-result .budget-rule { border-top: 1px solid #cadccd; padding-top: .7rem; }
.budget-savings { color: #075847; }
.budget-alert { min-height: 2.5rem; font-size: .86rem; }
.budget-alert[data-error="true"] { color: #a02e27; font-weight: 700; }
.budget-reset { display: inline-block; border: 1px solid #789a88; background: #fff; border-radius: 9px; padding: .65rem 1rem; font: inherit; font-weight: 750; color: #075847; cursor: pointer; }
.budget-related { max-width: 72ch; margin-top: 1.5rem; }
.budget-examples { margin: 0 0 1.3rem; }
.budget-example { border-top: 1px solid #d8e6db; padding: .9rem 0; scroll-margin-top: 1rem; }
.budget-example h3 { margin: 0 0 .4rem; }
.budget-example a { display: inline-block; margin-top: .4rem; }
.budget-example:target { outline: 2px solid #789a88; outline-offset: 4px; }
.budget-compare { margin-top: 1.5rem; scroll-margin-top: 1rem; }
.budget-compare-scroll { overflow-x: auto; }
.budget-compare table { width: 100%; border-collapse: collapse; font-size: .9rem; }
.budget-compare th, .budget-compare td { padding: .55rem .35rem; border-bottom: 1px solid #d8e6db; text-align: right; font-variant-numeric: tabular-nums; }
.budget-compare th:first-child { text-align: left; }
.budget-compare .budget-total-row { background: #f0f7f0; font-weight: 800; }
.budget-compare-actions { display: flex; flex-wrap: wrap; gap: .5rem; margin: .8rem 0; }
.budget-compare-actions button { flex: 1 1 9rem; }
.budget-compare-status { overflow-wrap: anywhere; }
#budget-example-status:empty { margin: 0; }
.budget-related h2 { margin-top: 0; }
.budget-lodging { margin-top: 1rem; background: #f1f7ef; border: 1px solid #cfdfd0; border-radius: 14px; padding: clamp(.85rem, 2vw, 1.2rem); min-width: 0; }
.budget-lodging h3 { margin: 0; font-size: 1.13rem; }
.budget-lodging strong { display: block; font-size: clamp(1.4rem, 3vw, 2rem); font-variant-numeric: tabular-nums; color: #145947; overflow-wrap: anywhere; }
.budget-lodging [data-over=true] strong { color: #972f20; }
.budget-lodging .budget-links { display: flex; gap: .5rem 1rem; flex-wrap: wrap; }
.budget-lodging .budget-links a { display: inline-flex; align-items: center; min-height: 44px; font-weight: 750; text-underline-offset: .18em; }
#budget-destinations summary, #budget-room-options summary { cursor: pointer; min-height: 44px; padding-block: .65rem; font-weight: 700; }
#budget-room-options { margin: .9rem 0; padding: 0 .8rem; border: 1px solid #aacaba; border-radius: 10px; background: #fff; scroll-margin-top: 6rem; overflow-wrap: anywhere; }
#budget-room-options summary { color: #125c45; }
#budget-room-options .quote-unit { display: inline; font-size: inherit; }
#budget-room-options[open] summary { border-bottom: 1px solid #dfebe2; }
#budget-room-options .budget-field { margin-block: .55rem; }
#budget-room-options .budget-reset { min-height: 44px; font-size: .92rem; }
#budget-room-options .budget-reset:disabled { cursor: default; background: #f5f6f3; color: #626b68; border-color: #ccd4d0; }
#budget-quote-result { margin: .75rem 0; padding: .7rem; background: #f5f8f4; font-variant-numeric: tabular-nums; border-left: .25rem solid #29725d; font-weight: 700; }
#budget-quote-result span { display: inline-block; margin-right: .4rem; }
#budget-quote-result div + div { margin-top: .35rem; }
#budget-quote-result div:last-child { color: #125c45; }
#budget-quote-result[data-error=true] { color: #862a1e; border-color: #ac4027; }
#budget-destinations ul { display: block; padding-left: 1.3rem; overflow-wrap: anywhere; }
#budget-costs, #budget-result-title, #budget-lodging { scroll-margin-top: 6rem; }
@media (max-width: 770px) {
 .budget-layout { grid-template-columns: minmax(0, 1fr); }
 .budget-result { position: static; }
}
@media (max-width: 430px) {
 .budget-fare-fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
 .budget-fields { gap: .65rem; }
 .budget-panel, .budget-result { padding: 1rem .85rem; }
}
"""

BUDGET_JS = BREAKFAST_JS + r"""
/* Offline cost calculator. Never fetches, stores or transmits user input. */
(function () {
  "use strict";
  var CATEGORY_KEYS = ["adult", "high", "middle", "elementary", "preschool"];
  var MAX_COUNT = 99, MAX_MONEY = 100000000;
  var EXAMPLES = __TRIP_EXAMPLES_JSON__;
  function applyExample(key, get) {
    if (!Object.prototype.hasOwnProperty.call(EXAMPLES, key)) { return false; }
    var example = EXAMPLES[key];
    var fields = CATEGORY_KEYS.map(function (k) { return get("budget-count-" + k); });
    var tickets = get("budget-other-tickets");
    var toggle = get("budget-include-tickets");
    // All required fields must exist before any mutation.
    if (!tickets || !toggle || fields.some(function (f) { return !f; })) { return false; }
    fields.forEach(function (f, i) { f.value = String(example.counts[i]); });
    tickets.value = String(example.tickets);
    toggle.checked = false;
    return true;
  }

  function number(value, label, maximum, isInteger) {
    if (value === null || value === undefined || value === "") {
      throw new Error(label + "を入力してください。");
    }
    var n = Number(value);
    if (!Number.isFinite(n) || n < 0 || n > maximum || (isInteger && !Number.isInteger(n))) {
      throw new Error(label + "は有効な0以上の数値で入力してください。");
    }
    return n;
  }

  function amount(value, label) {
    return number(value === null ? 0 : value, label, MAX_MONEY, false);
  }

  function calculateBudget(data) {
    if (!data || !Array.isArray(data.tiers) || data.tiers.length !== CATEGORY_KEYS.length) {
      throw new Error("人数データが不正です。");
    }
    var people = 0, regular = 0, savings = 0;
    data.tiers.forEach(function (item, index) {
      if (!item || item.key !== CATEGORY_KEYS[index]) {
        throw new Error("料金区分の並びが不正です。");
      }
      var count = number(item.count, item.label + "の人数", MAX_COUNT, true);
      people += count;
      if (!data.includeTickets) { return; }
      if (count === 0) { return; }
      var unit = number(item.unit, item.label + "の通常入場料", MAX_MONEY, false);
      var discountCount = number(item.discountCount, item.label + "の割引対象人数", count, true);
      if (discountCount > count) {
        throw new Error(item.label + "の割引対象人数が人数を超えています。");
      }
      var discountUnit = discountCount > 0
        ? number(item.discountUnit, item.label + "の割引後入場料", MAX_MONEY, false)
        : unit;
      if (discountUnit > unit) {
        throw new Error(item.label + "の割引後入場料が通常料金を超えています。");
      }
      regular += count * unit;
      savings += discountCount * (unit - discountUnit);
    });
    if (people === 0) { throw new Error("旅行する人数を1人以上にしてください。"); }

    var distance = number(data.distance, "往復走行距離", 1000000, false);
    var fuel = 0;
    if (distance > 0) {
      var economy = number(data.economy, "燃費", 1000, false);
      if (economy === 0) { throw new Error("燃費は0より大きくしてください。"); }
      var unitPrice = number(data.fuelUnitPrice, "ガソリン単価", 10000, false);
      if (unitPrice === 0) { throw new Error("走行距離を入力した場合はガソリン単価も入力してください。"); }
      fuel = Math.round(distance / economy * unitPrice);
      if (!Number.isSafeInteger(fuel)) { throw new Error("距離・燃費・ガソリン単価を確認してください。"); }
    }
    var toll = amount(data.toll, "高速・有料道路代");
    var parking = amount(data.parking, "駐車場代");
    var transit = amount(data.transit, "その他交通費");
    var stay = amount(data.stay, "宿泊費");
    var food = amount(data.food, "食費");
    var otherTickets = amount(data.otherTickets, "その他の施設料金");
    var other = amount(data.other, "その他の費用");
    var normalTotal = fuel + toll + parking + transit + stay + food + otherTickets + other + regular;
    var total = normalTotal - savings;
    var target = data.target === null ? null : amount(data.target, "目標予算");
    if (!Number.isSafeInteger(Math.round(normalTotal))) {
      throw new Error("費用の合計が大きすぎます。入力をご確認ください。");
    }
    return {
      people: people,
      normalTotal: Math.round(normalTotal),
      total: Math.round(total),
      savings: Math.round(savings),
      perPerson: Math.round(total / people),
      targetDifference: target === null ? null : Math.round(target - total),
      // Replace the tentative stay cost. Never deduct it twice.
      lodgingLimit: target === null ? null : Math.floor(target - (total - stay)),
      fuel: fuel,
      road: toll + parking,
      transit: transit,
      stay: stay,
      food: food,
      tickets: regular - savings + otherTickets,
      other: other
    };
  }

  function roomLimit(limit, rooms, nights) {
    if (limit === null || limit <= 0 || (rooms === null && nights === null)) { return null; }
    if (!Number.isSafeInteger(rooms) || !Number.isSafeInteger(nights) ||
        rooms < 1 || nights < 1 || !Number.isSafeInteger(rooms * nights)) {
      throw new Error("1室1泊の目安を出すには、部屋数と泊数を両方とも1以上の整数で入力してください。");
    }
    return Math.floor(limit / (rooms * nights));
  }

  // Quotes are tax-inclusive totals for the entire stay. A missing amount is never zero.
  function compareRooms(one, first, second, limit) {
    function quote(n, label) {
      return n === null ? null : number(n, label, MAX_MONEY, true);
    }
    one = quote(one, "1室案");
    first = quote(first, "1部屋目");
    second = quote(second, "2部屋目");
    var two = first === null || second === null ? null : quote(first + second, "2室の合計");
    return {one: one, two: two, partial: (first === null) !== (second === null),
      difference: one === null || two === null ? null : two - one,
      oneLeft: limit === null || one === null ? null : limit - one,
      twoLeft: limit === null || two === null ? null : limit - two};
  }

  // Explicit snapshots, kept only in this page's JS memory. No persistence.
  function snapshotEstimate(data) {
    var result = calculateBudget(data);
    return Object.assign({}, result, {counts: data.tiers.map(function (t) {
      return Number(t.count);
    })});
  }

  function compareEstimates(a, b) {
    if (!a || !b) { return null; }
    return {
      delta: b.total - a.total,
      perPersonDelta: b.perPerson - a.perPerson,
      sameParty: a.counts.length === b.counts.length &&
        a.counts.every(function (count, i) { return count === b.counts[i]; })
    };
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports.calculateBudget = calculateBudget;
    module.exports.roomLimit = roomLimit;
    module.exports.compareRooms = compareRooms;
    module.exports.applyExample = applyExample;
    module.exports.snapshotEstimate = snapshotEstimate;
    module.exports.compareEstimates = compareEstimates;
  }
  if (typeof document === "undefined") { return; }

  var labels = {
    adult: "大人", high: "高校生", middle: "中学生",
    elementary: "小学生", preschool: "未就学児"
  };
  function el(id) { return document.getElementById(id); }
  function read(id) {
    var field = el(id);
    if (field.validity && field.validity.badInput) { return NaN; }
    var raw = field.value.trim();
    return raw === "" ? null : Number(raw);
  }
  function readOrZero(id) {
    var value = read(id);
    return value === null ? 0 : value;
  }
  function yen(value) {
    return Math.round(value).toLocaleString("ja-JP") + "円";
  }
  function inputData() {
    return {
      includeTickets: el("budget-include-tickets").checked,
      tiers: CATEGORY_KEYS.map(function (key) {
        return {
          key: key, label: labels[key],
          count: readOrZero("budget-count-" + key),
          unit: read("budget-unit-" + key),
          discountCount: readOrZero("budget-discount-count-" + key),
          discountUnit: read("budget-discount-unit-" + key)
        };
      }),
      distance: readOrZero("budget-distance"),
      economy: read("budget-economy"),
      fuelUnitPrice: read("budget-fuel-price"),
      toll: readOrZero("budget-toll"),
      parking: readOrZero("budget-parking"),
      transit: readOrZero("budget-transit"),
      stay: readOrZero("budget-stay"),
      food: readOrZero("budget-food"),
      otherTickets: readOrZero("budget-other-tickets"),
      other: readOrZero("budget-other"),
      target: read("budget-target")
    };
  }
  function showLodging(limit) {
    var box = el("budget-room-result");
    box.dataset.over = String(limit !== null && limit < 0);
    el("budget-lodging-limit").textContent = limit === null ? "目標予算を入力してください"
      : (limit < 0 ? "宿泊費を除いても" + yen(-limit) + "超過" : yen(limit));
    var unit = el("budget-room-limit");
    unit.textContent = "";
    if (limit === null || limit <= 0) { return; }
    try {
      var perRoom = roomLimit(limit, read("budget-rooms"), read("budget-nights"));
      if (perRoom !== null) { unit.textContent = "1室1泊あたり平均 " + yen(perRoom) + " まで（端数切り捨て）"; }
    } catch (error) { unit.textContent = error.message; }
  }
  function showQuotes(limit, people) {
    var result = el("budget-quote-result");
    if (!result) { return; }
    var one = el("budget-use-one"), two = el("budget-use-two");
    one.disabled = two.disabled = true;
    result.dataset.error = "false";
    el("budget-quote-applied").textContent = "";
    if (!people) {
      result.textContent = "旅行費用の入力をご確認ください。";
      return;
    }
    function summary(name, amount, left) {
      return [name + " " + yen(amount), left === null ? ""
        : left >= 0 ? "予算の残り " + yen(left) : "予算を " + yen(-left) + "超過"];
    }
    try {
      var q = compareRooms(read("budget-quote-one"), read("budget-quote-first"), read("budget-quote-second"), limit);
      var lines = [];
      if (q.one !== null) { lines.push(summary("1室", q.one, q.oneLeft)); one.disabled = false; }
      if (q.two !== null) { lines.push(summary("2室", q.two, q.twoLeft)); two.disabled = false; }
      if (q.partial) { lines.push("2室の合計には両方の部屋の料金が必要です。"); }
      if (q.difference !== null) {
        lines.push(!q.difference ? "宿泊費は同額です。"
          : (q.difference > 0 ? "1室" : "2室") + "の方が " + yen(Math.abs(q.difference)) + " 安くなります。");
      }
      result.textContent = lines.length ? people + "人分の宿泊費"
        : "同じ人数・日程の見積もりを入力してください。";
      lines.forEach(function (line) {
        var row = document.createElement("div");
        if (Array.isArray(line)) {
          line.forEach(function (part) {
            if (!part) { return; }
            var span = document.createElement("span");
            span.textContent = part;
            row.appendChild(span);
          });
        } else { row.textContent = line; }
        result.appendChild(row);
      });
    } catch (error) {
      result.dataset.error = "true";
      result.textContent = error.message;
    }
  }
  function update() {
    var status = el("budget-alert");
    var outputs = ["total", "normal", "savings", "person", "fuel", "road",
                   "transit-cost", "stay-cost", "food-cost", "ticket-cost", "other-cost"];
    try {
      var result = calculateBudget(inputData());
      el("budget-total").textContent = yen(result.total);
      el("budget-normal").textContent = yen(result.normalTotal);
      el("budget-savings").textContent = yen(result.savings);
      el("budget-person").textContent = yen(result.perPerson);
      el("budget-fuel").textContent = yen(result.fuel);
      el("budget-road").textContent = yen(result.road);
      el("budget-transit-cost").textContent = yen(result.transit);
      el("budget-stay-cost").textContent = yen(result.stay);
      el("budget-food-cost").textContent = yen(result.food);
      el("budget-ticket-cost").textContent = yen(result.tickets);
      el("budget-other-cost").textContent = yen(result.other);
      showLodging(result.lodgingLimit);
      showQuotes(result.lodgingLimit, result.people);
      el("budget-target-result").textContent = result.targetDifference === null
        ? "未設定" : (result.targetDifference >= 0
          ? "予算内・残り" + yen(result.targetDifference)
          : "予算超過・" + yen(-result.targetDifference));
      status.dataset.error = "false";
      status.textContent = (result.people + "人分・入力した項目のみの概算です。" +
        (inputData().includeTickets
          ? "施設ごとの割引対象条件は公式案内で確認してください。"
          : "施設入場料の年齢区分別計算は対象外です。"));
    } catch (error) {
      outputs.forEach(function (name) { el("budget-" + name).textContent = "—"; });
      el("budget-target-result").textContent = "—";
      el("budget-lodging-limit").textContent = "入力を確認してください";
      el("budget-room-limit").textContent = error.message;
      showQuotes(null, null);
      status.dataset.error = "true";
      status.textContent = error.message;
    }
  }
  function initComparison() {
    var panel = el("budget-compare");
    if (!panel) { return; }
    var saved = {a: null, b: null};
    var metrics = ["people", "total", "perPerson", "fuel", "road", "transit",
                   "stay", "food", "tickets", "other"];
    function render() {
      ["a", "b"].forEach(function (slot) {
        metrics.forEach(function (key) {
          var result = saved[slot];
          el("budget-compare-" + slot + "-" + key).textContent = result
            ? (key === "people" ? result.people + "人" : yen(result[key])) : "—";
        });
      });
      var diff = compareEstimates(saved.a, saved.b);
      var text = "2案を記録すると、合計額の差が表示されます。";
      if (diff) {
        text = diff.delta === 0 ? "入力済み費用の合計は同額です。"
          : (diff.delta > 0 ? "A" : "B") + "の入力済み費用の合計が" +
            yen(Math.abs(diff.delta)) + "少なくなっています。";
        if (!diff.sameParty) { text += " 人数・年齢構成が異なるため、そのまま比較できません。"; }
        text += " 未入力の費用は含まれません。旅行日・条件をそろえて比較してください。";
      }
      el("budget-compare-difference").textContent = text;
    }
    ["a", "b"].forEach(function (slot) {
      el("budget-save-" + slot).addEventListener("click", function () {
        var status = el("budget-compare-status");
        try {
          var result = snapshotEstimate(inputData());
          saved[slot] = result;
          render();
          status.textContent = "現在の試算をプラン" + slot.toUpperCase() + "に記録しました。";
        } catch (error) {
          status.textContent = "記録できませんでした：" + error.message;
        }
      });
    });
    el("budget-compare-clear").addEventListener("click", function () {
      saved = {a: null, b: null};
      render();
      el("budget-compare-status").textContent = "2案の記録を消去しました。";
    });
    render();
  }

  function init() {
    var ticketToggle = el("budget-include-tickets");
    if (!ticketToggle) { return; }
    function openQuotes() {
      var quotes = el("budget-room-options");
      if (quotes && window.location.hash === "#budget-room-options") { quotes.open = true; }
    }
    if (typeof window !== "undefined" && window.location && window.addEventListener) {
      window.addEventListener("hashchange", openQuotes);
      openQuotes();
    }
    function changed() {
      el("budget-tickets").disabled = !ticketToggle.checked;
      update();
    }
    document.querySelectorAll(".budget-entry input").forEach(function (input) {
      input.addEventListener("input", update);
      input.addEventListener("change", changed);
    });
    ["one", "two"].forEach(function (key) {
      var button = el("budget-use-" + key);
      if (!button) { return; }
      button.addEventListener("click", function () {
        changed();
        if (button.disabled) { return; }
        var q = compareRooms(read("budget-quote-one"), read("budget-quote-first"), read("budget-quote-second"), null);
        el("budget-stay").value = String(q[key]);
        el("budget-rooms").value = key === "one" ? "1" : "2";
        changed();
        el("budget-quote-applied").textContent = el("budget-rooms").value + "室の宿泊費 " +
          yen(q[key]) + " を反映しました。旅行全体の概算は " + el("budget-total").textContent + " です。";
      });
    });
    Object.keys(EXAMPLES).forEach(function (key) {
      var button = el("budget-apply-" + key);
      if (!button) { return; }
      button.addEventListener("click", function () {
        if (!applyExample(key, el)) { return; }
        changed();
        var status = el("budget-example-status");
        if (status) {
          status.textContent = EXAMPLES[key].label + "の人数と入場料例を反映しました。交通費・宿泊費などを入力してください。";
        }
      });
    });
    el("budget-reset").addEventListener("click", function () {
      document.querySelectorAll(".budget-entry input[type=number]").forEach(function (input) {
        input.value = input.defaultValue;
      });
      ticketToggle.checked = false;
      var exampleStatus = el("budget-example-status");
      if (exampleStatus) { exampleStatus.textContent = ""; }
      changed();
    });
    initComparison();
    changed();
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
}());
""".replace("__TRIP_EXAMPLES_JSON__", json.dumps(TRIP_EXAMPLES, ensure_ascii=False))


def _number_input(identifier, label, default="", *, step="1", placeholder="0"):
    """Only fixed field names and numeric defaults are used in generated markup."""
    value = f' value="{default}"' if default != "" else ""
    return (
        f'<label class="budget-field" for="budget-{identifier}">{label}'
        f'<input id="budget-{identifier}" type="number" min="0" step="{step}"'
        f' placeholder="{placeholder}" inputmode="decimal"{value}></label>'
    )


def comparison_panel():
    metrics = (
        ("people", "人数"), ("total", "合計"), ("perPerson", "1人あたり"),
        ("fuel", "ガソリン代"), ("road", "高速・駐車場"), ("transit", "その他交通"),
        ("stay", "宿泊"), ("food", "食費"), ("tickets", "入場料"), ("other", "雑費"),
    )
    rows = "".join(
        '<tr' + (' class="budget-total-row"' if key == "total" else '') + '>'
        '<th scope="row">' + label + '</th>'
        '<td id="budget-compare-a-' + key + '">—</td>'
        '<td id="budget-compare-b-' + key + '">—</td></tr>'
        for key, label in metrics
    )
    return (
        '<section id="budget-compare" class="budget-panel budget-compare" aria-labelledby="budget-compare-title">'
        '<h2 id="budget-compare-title">4. 旅行費用を2案で比較（任意）</h2>'
        '<p>1案目を入力してAに記録し、2案目の内容を入力してBに記録すると費用を比較できます。'
        '入力の初期化をしても比較用の記録は残ります。比較の記録はページを閉じると消え、端末への保存や送信は行いません。</p>'
        '<div class="budget-compare-scroll"><table><caption>入力した費用だけの概算</caption>'
        '<thead><tr><th scope="col">費用</th><th scope="col">プランA</th><th scope="col">プランB</th></tr></thead>'
        '<tbody>' + rows + '</tbody></table></div>'
        '<p id="budget-compare-difference" aria-live="polite">2案を記録すると差が表示されます。</p>'
        '<p id="budget-compare-status" class="budget-compare-status" role="status"></p>'
        '<button type="button" id="budget-compare-clear" class="budget-reset">比較の記録を消去</button></section>'
    )


def room_quotes():
    return (
        '<details id="budget-room-options"><summary>家族6人の宿泊費｜1室と2室を比較</summary>'
        '<p>大人2人・子ども4人なら、全員で1室と、大人1人・子ども2人ずつの2室を比べてみましょう。'
        'ほかの人数でも使えます。宿の定員、添い寝や大人の同室条件をご確認ください。</p>'
        '<p class="budget-muted">同じ日程・食事条件で、子ども料金と税を含む<strong class="quote-unit">部屋ごとの全泊分</strong>を入力します。'
        '2室案は、各部屋の料金を別々に入れてください。</p>'
        + _number_input("quote-one", "1室案　全員で1部屋（円）", placeholder="全泊分")
        + '<div class="budget-fields">'
        + _number_input("quote-first", "2室案　1部屋目（円）", placeholder="全泊分")
        + _number_input("quote-second", "2室案　2部屋目（円）", placeholder="全泊分")
        + '</div><div id="budget-quote-result" role="status" aria-atomic="true">見積もりを入力してください。</div>'
        '<p class="budget-muted">選ぶと上の宿泊費と部屋数を置き換えます。2室の場合は部屋同士の距離や、別々に予約する場合のキャンセル条件も確認しましょう。</p>'
        '<div class="budget-links"><button type="button" id="budget-use-one" class="budget-reset" disabled>1室案を反映</button>'
        '<button type="button" id="budget-use-two" class="budget-reset" disabled>2室案を反映</button></div>'
        '<p id="budget-quote-applied" role="status"></p></details>'
    )


def lodging_panel(overnight, day_trip, lodging_articles=()):
    links = []
    if overnight:
        links.append('<a href="travel.html#travel-overnight">宿泊プランを比較する →</a>')
    if day_trip:
        links.append('<a href="travel.html#travel-day">日帰りで探す →</a>')
    destinations = ""
    if overnight and lodging_articles:
        rows = "".join(f'<li><a href="{escape(filename)}#lodging-info">{escape(title)}</a></li>'
                       for filename, title in lodging_articles)
        destinations = (
            '<details id="budget-destinations"><summary>行き先別に宿泊先を探す（広告・PRを含む記事）</summary>'
            '<p>各旅行記事の宿泊案内へ移動します。入力した予算や人数は引き継ぎません。'
            '予約先で日付と人数を指定し、表示された総額と比べてください。</p>'
            '<ul class="budget-links">' + rows + '</ul></details>'
        )
    return (
        '<div id="budget-lodging" class="budget-lodging">'
        '<h3>宿泊にいくら使える？</h3>'
        '<p>目標予算から、宿泊費以外の入力額を引いた目安です。'
        '候補の宿泊費を入力済みでも、二重には引きません。</p>'
        '<div class="budget-fields">'
        + _number_input("rooms", "部屋数（任意）", placeholder="例 2")
        + _number_input("nights", "泊数（任意）", placeholder="例 1")
        + '</div><p>宿泊費の上限目安（家族全員・全泊分）</p>'
        '<div id="budget-room-result" role="status" aria-atomic="true">'
        '<strong id="budget-lodging-limit">—</strong><p id="budget-room-limit"></p></div>'
        '<p class="budget-muted">未入力の費用は含みません。宿泊先を比較するときは、子どもの料金、'
        '食事、税・サービス料を含む同じ条件で総額をご確認ください。食事付きなら食費の重複にご注意ください。</p>'
        + room_quotes()
        + ('<div class="budget-links">' + ''.join(links) + '</div>'
           '<p class="budget-muted">旅行記事には広告・PRを含む場合があります。</p>' if links else '')
          + destinations + '<p><a href="#budget-result-title">旅行全体の試算を見る ↓</a></p></div>'
    )


def budget_body(travel_available=True, nearby_available=True, example_ids=(), *,
                overnight=False, day_trip=False, lodging_articles=()):
    persons = "".join(
        _number_input("count-" + key, label + "（人）", str(default))
        for key, label, default in FARE_CATEGORIES
    )
    fees = "".join(
        '<fieldset class="budget-fare"><legend>' + label + '</legend>'
        '<div class="budget-fare-fields">'
        + _number_input("unit-" + key, "通常料金（1人・円）", "")
        + _number_input("discount-count-" + key, "割引対象（人）", "0")
        + _number_input("discount-unit-" + key, "割引後料金（1人・円）", "")
        + '</div></fieldset>'
        for key, label, _ in FARE_CATEGORIES
    )
    return (
        '<div class="budget-intro">'
        '<p class="budget-eyebrow">FREE TOOL / 家族のおでかけ予算</p>'
        '<p>車での移動、宿泊、食費、入場料をまとめて計算。'
        '施設の割引対象者や付き添いの条件を確認したうえで、割引後の料金も比較できます。</p>'
        '<p class="budget-muted">入力内容はこの端末内だけで計算し、送信・保存しません。'
        '料金例を選ぶか、ご自身で金額を入力してください。未入力の費用は合計に含まれません。</p>'
        '<p><a href="#budget-costs">目標予算から宿泊費の上限を計算する ↓</a></p>'
        '<p><a href="#budget-room-options">家族で1室と2室、どちらが安い？ 見積もりを比べる ↓</a></p>'
        '</div>' + meal_panel(destinations=bool(travel_available and overnight and lodging_articles))
        + example_panel(example_ids)
        + '<div class="budget-layout"><div class="budget-entry" aria-label="旅行費用の入力">'
        '<fieldset class="budget-panel"><legend>1. 一緒に旅行する人数</legend>'
        '<p class="budget-muted">年齢区分は入力の目安です。実際の施設料金区分とは異なることがあります。</p>'
        '<div class="budget-fields">' + persons + '</div></fieldset>'
        '<fieldset id="budget-costs" class="budget-panel"><legend>2. 交通・宿泊・食事など</legend>'
        '<p class="budget-muted">燃費は15km/Lを仮入力しています。'
        '現在のガソリン単価と実車の燃費に合わせて変更してください。'
        '宿泊費は家族全員・全室・全泊の合計額を入力します。</p>'
        '<div class="budget-fields">'
        + _number_input("distance", "車の往復距離（km）", "", step="any")
        + _number_input("economy", "燃費（km/L）", "15", step="any")
        + _number_input("fuel-price", "ガソリン単価（円/L）", "", step="any")
        + _number_input("toll", "高速・有料道路代（円）", "")
        + _number_input("parking", "駐車場代（円）", "")
        + _number_input("transit", "電車・バス等（合計・円）", "")
        + _number_input("stay", "宿泊費（家族合計・円）", "")
        + _number_input("food", "食費（旅行全体・円）", "")
        + _number_input("other-tickets", "別施設の入場料（合計・円）", "")
        + _number_input("other", "お土産・雑費（合計・円）", "")
        + _number_input("target", "目標予算（任意・円）", "")
        + '</div>' + lodging_panel(travel_available and overnight, travel_available and day_trip,
                                   lodging_articles) + '</fieldset>'
        '<section class="budget-panel" aria-labelledby="budget-tickets-title">'
        '<h2 id="budget-tickets-title">3. 施設の入場料・割引（任意）</h2>'
        '<p class="budget-muted">1施設分の入場料を人数別に計算。'
        '利用しない場合はチェックを入れず、入場料は計算対象外にしてください。'
        'チェックした場合、人数がいる区分の通常料金を0円（無料）も含めて入力してください。</p>'
        '<label class="budget-checkbox" for="budget-include-tickets">'
        '<input type="checkbox" id="budget-include-tickets">この施設の入場料を計算する</label>'
        '<fieldset id="budget-tickets" class="budget-tickets" disabled>'
        '<legend class="budget-muted">対象者・付き添いを含む割引人数は施設の公式案内で確認</legend>'
        + fees
        + '</fieldset><p class="budget-muted">割引人数が1人以上の場合のみ、'
        'その区分の「割引後料金」を入力してください。'
        '障害者手帳、子ども料金、付き添いの割引は自動判定しません。</p>'
        '</section>'
        '<button id="budget-reset" class="budget-reset" type="button">入力を初期化</button>'
        '</div><aside class="budget-result" aria-labelledby="budget-result-title">'
        '<h2 id="budget-result-title">旅行費用の概算</h2>'
        '<p class="budget-muted">割引を反映した合計</p>'
        '<div id="budget-total" class="budget-amount" aria-live="polite" aria-atomic="true">—</div>'
        '<dl>'
        '<dt>割引なしの合計</dt><dd id="budget-normal">—</dd>'
        '<dt>施設の割引額</dt><dd class="budget-savings" id="budget-savings">—</dd>'
        '<dt>1人あたり</dt><dd id="budget-person">—</dd>'
        '<dt class="budget-rule">ガソリン代</dt><dd class="budget-rule" id="budget-fuel">—</dd>'
        '<dt>高速代・駐車場代</dt><dd id="budget-road">—</dd>'
        '<dt>その他交通費</dt><dd id="budget-transit-cost">—</dd>'
        '<dt>宿泊費</dt><dd id="budget-stay-cost">—</dd>'
        '<dt>食費</dt><dd id="budget-food-cost">—</dd>'
        '<dt>施設入場料</dt><dd id="budget-ticket-cost">—</dd>'
        '<dt>その他</dt><dd id="budget-other-cost">—</dd>'
        '<dt class="budget-rule">目標予算との差</dt>'
        '<dd class="budget-rule" id="budget-target-result">—</dd>'
        '</dl><p id="budget-alert" class="budget-alert" role="status" aria-live="polite"></p>'
        '<div class="budget-compare-actions">'
        '<button type="button" id="budget-save-a" class="budget-reset">プランAに記録</button>'
        '<button type="button" id="budget-save-b" class="budget-reset">プランBに記録</button></div>'
        '<p><a href="#budget-compare">2案の比較を見る ↓</a></p>'
        '<p class="budget-muted">試算は予約・料金を保証しません。'
        '宿泊、年齢区分、割引の対象・証明方法は各施設の公式案内で最終確認してください。</p>'
        '</aside></div>' + comparison_panel()
        + ('<section class="notice budget-related"><h2>次は行き先を探す</h2>'
           + ('<p><a href="travel.html">家族旅行プランを見る</a>（旅行記事には広告・PRを含む場合があります）</p>'
              if travel_available else '')
           + ('<p><a href="nearby.html">近場のよりみちガイドを見る</a></p>'
              if nearby_available else '')
           + '</section>' if travel_available or nearby_available else '')
        + '<script src="travel-budget.js" defer></script>'
    )
