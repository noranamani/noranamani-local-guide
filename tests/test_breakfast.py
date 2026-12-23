"""Exercise the exact offline comparison included in the public calculator."""
from html.parser import HTMLParser
import shutil
import subprocess
import unittest

from localguide.breakfast import BREAKFAST_JS, BREAKFAST_STYLE, meal_panel
from localguide.travel_budget import BUDGET_JS, BUDGET_STYLE, budget_body
from scripts.breakfast_offline import preview


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.labels, self.fields = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input":
            self.fields.append(a)
        elif tag == "label":
            self.labels.append(a["for"])


class BreakfastTest(unittest.TestCase):
    def test_portable_demonstration_has_no_external_resources(self):
        html = preview()
        self.assertIn(meal_panel(expanded=True), html)
        self.assertIn(BREAKFAST_JS, html)
        self.assertIn("仮の金額", html)
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("try-example", budget_body())
        for word in ("http:", "https:", "<a ", "fetch(", "localStorage", "sessionStorage", "gtag",
                     "sendBeacon", "<form", "afl.rakuten"):
            self.assertNotIn(word, html)

    def test_isolation_and_links(self):
        content = meal_panel()
        parser = Fields()
        parser.feed(content)
        self.assertEqual(len(set(parser.labels)), 6)
        self.assertEqual(parser.labels, [f["id"] for f in parser.fields])
        self.assertTrue(all(f["autocomplete"] == "off" and "name" not in f for f in parser.fields))
        self.assertEqual([f.get("value") for f in parser.fields], [None, None, "0", "0", None, None])
        self.assertIn('role="status"', content)
        self.assertNotIn('href="#budget-destinations"', content)
        self.assertNotIn('href="#budget-destinations"', budget_body(overnight=True))
        with_stay = budget_body(overnight=True, lodging_articles=[("trip-a.html", "宿泊例")])
        self.assertIn('href="#budget-destinations"', with_stay)
        self.assertIn('href="trip-a.html#lodging-info"', with_stay)
        self.assertIn(BREAKFAST_JS, BUDGET_JS)
        self.assertIn(BREAKFAST_STYLE, BUDGET_STYLE)
        for word in ("http:", "https:", "fetch(", "localStorage", "sessionStorage", "cookie", "gtag",
                     "sendBeacon", "XMLHttpRequest", "innerHTML", "<form", "afl.rakuten"):
            self.assertNotIn(word, with_stay + BREAKFAST_JS)

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_arithmetic_and_missing_fields(self):
        js = r"""
const assert = require("node:assert/strict");
const {mealQuote, describeMeals}=module.exports;
const sample = {room:"３０，０００", plan:"35800", "extra-room":"1,200",
  "extra-plan":"200", count:"6", outside:""};
const q = changes => mealQuote({...sample,...changes});
const first=q({});
assert.equal(first.room,31200);
assert.equal(first.plan,36000);
assert.equal(first.threshold,4800);
assert.equal(first.maxPerMeal,800);
assert.equal(first.outsideTotal,null);
assert.equal(first.extraWithBreakfast,null);
assert.match(describeMeals(first)[0],/4,800円/);
assert.equal(q({count:7}).maxPerMeal,685);
assert.equal(q({count:""}).maxPerMeal,null);
assert.equal(q({outside:"0"}).extraWithBreakfast,4800);
assert.equal(q({outside:"3600"}).extraWithBreakfast,1200);
assert.equal(q({outside:"3600"}).maxPlanQuote,34600);
assert.match(describeMeals(q({outside:4800}))[0],/どちらも合計36,000円/);
assert.match(describeMeals(q({outside:6000}))[0],/^朝食付きが1,200円/);
assert.match(describeMeals(q({outside:3600}))[0],/^素泊まりと外での朝食が1,200円/);
assert.match(describeMeals(q({plan:31000}))[0],/0円なら同額/);
assert.equal(q({plan:30000}).maxPerMeal,null);
assert.match(describeMeals(q({plan:30000}))[0],/足す前/);
assert.match(describeMeals(q({outside:0,"extra-plan":31200}))[2],/追加料金だけ/);
assert.equal(q({room:""}).threshold,undefined);
assert.equal(q({"extra-plan":" "}).threshold,undefined);
for (const n of ["0", "-50", "1,00", "1e4", "0x100", "Infinity", "12.5", "1000000000", "<x>", "1 000"]) {
  assert.equal(q({room:n}).invalid,"room");
}
for (const n of ["0", "-1", "5.2", "10001"]) assert.equal(q({count:n}).invalid,"count");
assert.equal(q({outside:"5円"}).invalid,"outside");
assert.equal(q({room:999999999}).room,1000001199);
for(let a=1;a<=100;a++) for(let b=1;b<=100;b++) {
  const r=q({room:a,plan:b,"extra-room":3,"extra-plan":11,outside:23,count:6});
  assert.equal(r.extraWithBreakfast,(b+11)-(a+3+23));
  assert.equal(r.maxPlanQuote>=b,r.extraWithBreakfast<=0);
  assert.equal(r.threshold-23,r.extraWithBreakfast);
  if(r.maxPerMeal!==null){
    assert.ok(6*r.maxPerMeal<=r.threshold);
    assert.ok(6*(r.maxPerMeal+1)>r.threshold);
  }
}
"""
        result = subprocess.run(["node", "-"], input=BREAKFAST_JS + "\n" + js, capture_output=True,
                                text=True, encoding="utf-8", timeout=12)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_input_error_reset_and_fragments(self):
        scenario = r"""
const assert=require("node:assert/strict");
let focus=null, jump=null;
const ids=["meal-room","meal-plan","meal-extra-room","meal-extra-plan","meal-count","meal-outside",
  "meal-result","meal-headline","meal-detail","meal-limit","meal-clear","budget-breakfast","budget-destinations"];
const items=Object.fromEntries(ids.map(id=>{
  const start=id.includes("-extra-")?"0":"";
  return [id,{value:start, defaultValue:start, focus:()=>{focus=id;},
    setAttribute(k,v){this[k]=v;},addEventListener(k,v){this[k]=v;}}];
}));
const document={readyState:"complete",getElementById:id=>items[id]};
const window={location:{hash:"#budget-breakfast"},addEventListener(event,fn){jump=fn;}};
"""
        scenario += BREAKFAST_JS + r"""
assert.equal(items["budget-breakfast"].open,true);
window.location.hash="#budget-destinations"; jump();
assert.equal(items["budget-destinations"].open,true);
const enter=(id,v)=>{const f=items["meal-"+id]; f.value=v; f.input();};
enter("room","30000"); enter("plan","36001"); enter("count","6");
assert.match(items["meal-detail"].textContent,/1食1,000円/);
enter("outside","6100"); assert.match(items["meal-headline"].textContent,/朝食付きが99円/);
enter("count","4.5"); assert.equal(items["meal-count"]["aria-invalid"],"true");
assert.equal(items["meal-limit"].hidden,true);
assert.equal(items["meal-detail"].textContent,"");
enter("count","4"); assert.equal(items["meal-count"]["aria-invalid"],"false");
items["meal-clear"].click();
assert.equal(focus,"meal-room"); assert.equal(items["meal-outside"].value,"");
assert.equal(items["meal-extra-room"].value,"0"); assert.equal(items["meal-detail"].hidden,true);
"""
        result = subprocess.run(["node", "-"], input=scenario, capture_output=True, text=True,
                                encoding="utf-8", timeout=12)
        self.assertEqual(result.returncode, 0, result.stderr)
