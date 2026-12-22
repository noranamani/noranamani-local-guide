"""Offline contract tests for the free, privacy-preserving travel calculator."""
import json
import shutil
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path

from localguide.travel_budget import BUDGET_JS, BUDGET_STYLE, budget_body, TRIP_EXAMPLES, example_anchor
from localguide.site import Document, STYLE

ROOT = Path(__file__).resolve().parents[1]


class InputIDs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.duplicates = []
    def handle_starttag(self, tag, attrs):
        value = dict(attrs).get("id")
        if value:
            if value in self.ids:
                self.duplicates.append(value)
            self.ids.add(value)


class TravelBudgetTests(unittest.TestCase):
    def test_destination_shortcuts_only_for_available_overnight_articles(self):
        rows = [("trip-demo.html", "家族で行く <A> & B")]
        for available, overnight in ((False, True), (True, False)):
            self.assertNotIn("budget-destinations", budget_body(
                available, overnight=overnight, lodging_articles=rows))
        self.assertNotIn("budget-destinations", budget_body(True, overnight=True))
        html = budget_body(True, overnight=True, lodging_articles=rows)
        self.assertIn('href="trip-demo.html#lodging-info"', html)
        self.assertIn("家族で行く &lt;A&gt; &amp; B", html)
        self.assertIn("広告・PRを含む記事", html)
        self.assertNotIn("afl.rakuten", html)

    def test_accessible_markup_and_no_assumed_discounts(self):
        body = budget_body()
        parser = InputIDs()
        parser.feed(body)
        self.assertFalse(parser.duplicates)
        self.assertIn("budget-total", parser.ids)
        self.assertIn("budget-reset", parser.ids)
        for field in ("room-options", "quote-one", "quote-first", "quote-second", "quote-result",
                      "use-one", "use-two", "quote-applied"):
            self.assertIn("budget-" + field, parser.ids)
        self.assertIn("部屋ごとの全泊分", body)
        self.assertIn("家族6人", body)
        self.assertNotIn("afl.rakuten", body)
        for identifier in ("budget-room-result", "budget-lodging-limit", "budget-rooms", "budget-nights", "budget-room-limit"):
            self.assertIn(identifier, parser.ids)
        self.assertNotIn("travel.html#travel-overnight", body)
        day = budget_body(day_trip=True)
        self.assertIn('href="travel.html#travel-day"', day)
        self.assertNotIn("travel.html#travel-overnight", day)
        self.assertIn('href="travel.html#travel-overnight"', budget_body(overnight=True))
        self.assertNotIn("travel.html", budget_body(False, overnight=True, day_trip=True))
        for identifier in ("budget-save-a", "budget-save-b", "budget-compare-clear",
                           "budget-compare-a-total", "budget-compare-b-total",
                           "budget-compare-difference", "budget-compare-status"):
            self.assertIn(identifier, parser.ids)
        self.assertIn('href="#budget-compare"', body)
        self.assertIn("ページを閉じると消え", body)
        self.assertIn('id="budget-include-tickets"', body)
        self.assertIn("割引は自動判定しません", body)
        self.assertIn("送信・保存しません", body)
        self.assertIn('href="travel.html"', body)
        self.assertIn('<script src="travel-budget.js" defer></script>', body)
        for key in ("adult", "high", "middle", "elementary", "preschool"):
            self.assertIn("budget-count-" + key, parser.ids)
            self.assertIn("budget-unit-" + key, parser.ids)
            self.assertIn("budget-discount-count-" + key, parser.ids)
            self.assertIn("budget-discount-unit-" + key, parser.ids)

    def test_article_examples_only_when_article_exists(self):
        from localguide.travel_guides import guide_body
        data = json.loads((ROOT / "data/travel_guides.json").read_text(encoding="utf-8"))
        articles = {g["id"]: g for g in data["items"]}
        self.assertNotIn("この人数・入場料例を反映", budget_body())
        for key, example in TRIP_EXAMPLES.items():
            body = budget_body(example_ids={key})
            parser = InputIDs()
            parser.feed(body)
            self.assertFalse(parser.duplicates)
            self.assertIn(example_anchor(key), parser.ids)
            self.assertIn("budget-apply-" + key, parser.ids)
            self.assertIn(format(example["tickets"], ","), body)
            self.assertIn(example["reviewed_on"], body)
            self.assertIn('href="trip-' + key + '.html"', body)
            self.assertIn('href="travel-budget.html#' + example_anchor(key) + '"',
                          guide_body(articles[key]))
            for other in set(TRIP_EXAMPLES) - {key}:
                self.assertNotIn("budget-apply-" + other, parser.ids)
            self.assertEqual(sum(example["counts"]), 6)
            self.assertIn("交通費・宿泊費・食費などは現在の入力を維持", body)
            self.assertIn("人数を変更した場合は入場料も再計算", body)

    def test_site_validator_accepts_only_reviewed_local_script(self):
        valid = Document()
        valid.feed('<html><head><title>試算</title><meta charset="utf-8">'
                   '<meta name="viewport" content="width=device-width, initial-scale=1">'
                   '<meta name="description" content="試算"></head><body>'
                   '<h1>試算</h1><script src="travel-budget.js" defer></script></body></html>')
        valid.close()
        self.assertFalse(valid.errors)
        self.assertIn("travel-budget.js", valid.links)
        for html in (
            '<script>alert(1)</script>',
            '<script src="https://example.com/untrusted.js"></script>',
            '<script src="travel-budget.js" async></script>',
            '<form></form>',
        ):
            with self.subTest(html=html):
                p = Document()
                p.feed(html)
                p.close()
                self.assertTrue(p.errors)
        self.assertIn(".budget-layout", STYLE)
        self.assertIn("@media (max-width: 770px)", BUDGET_STYLE)

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_actual_javascript_math_and_validation(self):
        # Run the shipped JavaScript itself, not a reimplementation in Python.
        js = r"""
const assert = require('node:assert/strict');
const calculate = module.exports.calculateBudget;
const rooms = module.exports.compareRooms;
assert.deepEqual(rooms(36000, 14000, 17000, 33000), {
  one:36000,two:31000,partial:false,difference:-5000,oneLeft:-3000,twoLeft:2000});
assert.equal(rooms(null, 15000, 0, null).two, 15000);
assert.equal(rooms(null, 15000, null, 20000).two, null);
assert.equal(rooms(12000, null, 9000, 10000).partial, true);
assert.equal(rooms(33000, 18000, 15000, null).difference, 0);
assert.equal(rooms(33000, 18000, 17000, -500).twoLeft, -35500);
assert.equal(rooms(33000, null, null, null).oneLeft, null);
for (const v of [NaN,0.5,-1,Infinity,100000001]) assert.throws(()=>rooms(v,1,2,100));
assert.throws(()=>rooms(null,80000000,30000000,100));
function basic() {
  return {
    includeTickets: true,
    tiers: [
      {key:'adult',label:'大人',count:2,unit:1500,discountCount:1,discountUnit:750},
      {key:'high',label:'高校生',count:1,unit:1000,discountCount:0,discountUnit:null},
      {key:'middle',label:'中学生',count:1,unit:800,discountCount:1,discountUnit:0},
      {key:'elementary',label:'小学生',count:2,unit:500,discountCount:1,discountUnit:0},
      {key:'preschool',label:'未就学児',count:0,unit:null,discountCount:0,discountUnit:null},
    ],
    distance:300,economy:15,fuelUnitPrice:170,toll:2500,parking:700,
    transit:0,stay:26400,food:9000,otherTickets:1200,other:2000,target:50000
  };
}
const value = calculate(basic());
assert.equal(value.people, 6);
assert.equal(value.fuel, 3400);
assert.equal(value.savings, 2050);
assert.equal(value.normalTotal, 51000);
assert.equal(value.total, 48950);
assert.equal(value.perPerson, 8158);
assert.equal(value.targetDifference, 1050);
assert.equal(value.lodgingLimit, 27450);
const capacity=module.exports.roomLimit;
assert.equal(capacity(value.lodgingLimit,2,2),6862);
assert.equal(capacity(value.lodgingLimit,null,null),null);
assert.equal(capacity(null,2,2),null);
assert.equal(capacity(-50,2,2),null);
assert.throws(()=>capacity(value.lodgingLimit,0,1),/整数/);
assert.throws(()=>capacity(value.lodgingLimit,2,null),/整数/);
assert.throws(()=>capacity(value.lodgingLimit,1.5,1),/整数/);
for(const stay of [0,20000,120000])assert.equal(calculate({...basic(),stay}).lodgingLimit,27450);
assert.equal(calculate({...basic(),target:null}).lodgingLimit,null);
assert.equal(calculate({...basic(),target:20000}).lodgingLimit,-2550);
assert.equal(calculate({...basic(),target:22550}).lodgingLimit,0);
assert.throws(()=>calculate({...basic(),economy:1e-300}),/燃費/);
let noTicket = basic(); noTicket.includeTickets=false;
assert.equal(calculate(noTicket).savings, 0);
assert.equal(calculate(noTicket).tickets, 1200);
let zero = basic(); zero.tiers.forEach(x=>x.count=0);
assert.throws(()=>calculate(zero),/1人以上/);
let bad = basic(); bad.tiers[0].discountCount=3;
assert.throws(()=>calculate(bad),/割引対象人数/);
bad = basic(); bad.tiers[0].discountUnit=1501;
assert.throws(()=>calculate(bad),/通常料金を超え/);
bad = basic(); bad.economy=0;
assert.throws(()=>calculate(bad),/燃費/);
bad = basic(); bad.food=-10;
assert.throws(()=>calculate(bad),/食費/);
bad = basic(); bad.distance=0; bad.fuelUnitPrice=null;
assert.equal(calculate(bad).fuel, 0);
const apply = module.exports.applyExample;
const keys = ['adult','high','middle','elementary','preschool'];
const fields = Object.fromEntries(keys.map(key=>['budget-count-'+key,{value:'99'}]));
Object.assign(fields,{
  'budget-other-tickets':{value:'777'},'budget-include-tickets':{checked:true},
  'budget-stay':{value:'26400'},'budget-toll':{value:'2500'},'budget-food':{value:'9000'},
  'budget-unit-adult':{value:'1234'}
});
const get=id=>fields[id];
for(const [id,counts,tickets] of [
  ['okayama-kurashiki-family-one-night',[2,0,2,2,0],1900],
  ['naruto-tokushima-family-one-night',[2,1,1,2,0],4720],
  ['himeji-tegara-family-day-trip',[2,0,2,2,0],1600],
  ['akashi-science-park-family-day-trip',[2,1,1,2,0],1400]
]){
  assert.equal(apply(id,get),true);
  assert.deepEqual(keys.map(k=>Number(get('budget-count-'+k).value)),counts);
  assert.equal(get('budget-other-tickets').value,String(tickets));
  assert.equal(get('budget-include-tickets').checked,false);
  assert.equal(get('budget-stay').value,'26400');
  assert.equal(get('budget-toll').value,'2500');
  assert.equal(get('budget-food').value,'9000');
  assert.equal(get('budget-unit-adult').value,'1234');
  const input=basic(); input.includeTickets=false;
  input.otherTickets=tickets;
  input.tiers.forEach((row,i)=>row.count=counts[i]);
  assert.equal(calculate(input).tickets,tickets);
}
const unchanged=JSON.stringify(fields);
assert.equal(apply('__proto__',get),false);
assert.equal(apply('okayama-kurashiki-family-one-night',id=>id==='budget-count-adult'?null:get(id)),false);
assert.equal(JSON.stringify(fields),unchanged);
const snapshot = module.exports.snapshotEstimate;
const compare = module.exports.compareEstimates;
const firstInput=basic(), secondInput=basic();
secondInput.stay += 5000;
const first=snapshot(firstInput), second=snapshot(secondInput);
assert.equal(first.total,48950);
assert.equal(compare(first,second).delta,5000);
assert.equal(compare(first,second).sameParty,true);
assert.equal(compare(second,first).delta,-5000);
assert.equal(compare(first,first).delta,0);
assert.equal(compare(null,second),null);
firstInput.stay=0;
firstInput.tiers[0].count=99;
assert.equal(first.total,48950);
assert.equal(first.counts[0],2);
const different=basic();different.tiers[0].count=3;
assert.equal(compare(first,snapshot(different)).sameParty,false);
assert.throws(()=>snapshot(bad={...basic(),food:-10}),/食費/);
console.log('Calculator math checks passed');
"""
        result = subprocess.run(["node", "-e", BUDGET_JS + "\n" + js],
                                capture_output=True, text=True, timeout=15, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
