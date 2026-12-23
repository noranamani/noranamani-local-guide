"""Build a portable, private demonstration outside the published site tree."""

import argparse
from pathlib import Path

from localguide.breakfast import BREAKFAST_JS, BREAKFAST_STYLE, meal_panel


def preview():
    return """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<title>家族旅行の朝食比較｜はりまよりみち</title>
<style>
""" + BREAKFAST_STYLE + """
*{box-sizing:border-box}
body{margin:0;color:#17382f;background:#f4f5ef;font:16px/1.65 system-ui,"Yu Gothic UI","Meiryo",sans-serif}
main,header,footer{width:min(94%,870px);margin:auto}
header{display:flex;justify-content:space-between;align-items:center;padding:1.15rem 0;gap:.75rem;border-bottom:1px solid #c3d2c8}
header b{letter-spacing:.07em}header span{font-size:.82rem;color:#315848}
.hero{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:1.35rem 0}
.hero div{min-width:0}h1{font-size:clamp(1.5rem,4.3vw,2.35rem);line-height:1.35;margin:0;letter-spacing:.01em}
.hero p{font-size:.91rem;margin:.6rem 0 0}
.hero svg{width:130px;flex:none}
main .breakfast{box-shadow:0 8px 28px #103a2710;border-color:#c2d5c7}
main .breakfast summary{font-size:clamp(1.1rem,3.4vw,1.35rem)}
main .breakfast summary,main .breakfast .meal-wrap{padding-left:clamp(.85rem,3.7vw,1.7rem);padding-right:clamp(.85rem,3.7vw,1.7rem)}
button.example{font:inherit;font-size:.89rem;font-weight:700;background:#11614e;color:white;border:1px solid #11614e;border-radius:9px;min-height:44px;padding:.5rem 1rem;cursor:pointer}
button.example:focus-visible{outline:3px solid #9d4a0b;outline-offset:3px}
button.example:disabled{background:#dddeda;color:#495952;border-color:#ccd1cb;cursor:default}
.sample{display:flex;align-items:center;gap:.5rem 1rem;flex-wrap:wrap;margin:0 0 1rem}
.sample span{flex:1;min-width:min(220px,100%);font-size:.87rem;line-height:1.55}
footer{font-size:.8rem;color:#475c52;padding-bottom:1.5rem}
@media(max-width:560px){header{padding:.8rem 0}header b{font-size:.95rem}.hero{padding:1rem 0}.hero svg{display:none}}
</style></head>
<body>
<header><b>はりまよりみち</b><span>家族旅の計算機　試作版</span></header>
<main>
<div class="hero"><div><h1>朝食にいくらまで使える？</h1>
<p>同じ人数の見積もりを2つ用意して、外で食べる場合の予算を決めましょう。</p></div>
<svg aria-hidden="true" viewBox="0 0 140 92" fill="none" stroke-linecap="round" stroke-width="3">
<circle cx="42" cy="38" r="25" fill="#f0ae47"/>
<path d="M8 61h43m-34 9h33m-20 9h21" stroke="#bf7422"/>
<path d="M56 36l3 18q4 21 25 21h9q19 0 22-21l3-18z" fill="#fffdf5" stroke="#19624e"/>
<path d="M118 42q16-2 13 9-2 9-16 9M49 80h78M78 28q-7-5 0-12m14 12q-7-6 1-16m12 16q-7-5 0-12" stroke="#19624e"/>
</svg></div>
<div class="sample"><button type="button" class="example" id="try-example">6人分の計算例を入れる</button>
<span id="sample-state" role="status">例は計算練習用の仮の金額です。実際の宿泊料金ではありません。</span></div>
""" + meal_panel(expanded=True) + """
</main>
<footer>オフライン専用。通信・広告・保存機能はありません。料金や空室、予約の可否は宿泊先でご確認ください。</footer>
<script>
""" + BREAKFAST_JS + """
(function(){
  const byId=id=>document.getElementById(id);
  const sample=byId("try-example"), status=byId("sample-state");
  const original=status.textContent;
  const example={room:30000,plan:35800,"extra-room":1200,"extra-plan":200,count:6,outside:3600};
  const fields=Object.keys(example).map(k=>byId("meal-"+k));
  function state(){
    const changed=fields.some(f=>f.defaultValue!==f.value);
    sample.disabled=changed;
    status.textContent=changed?"計算例を入れ直すときは、朝食比較をリセットしてください。":original;
  }
  fields.forEach(f=>f.addEventListener("input",state));
  sample.addEventListener("click",()=>{
    if(sample.disabled)return;
    byId("budget-breakfast").open=true;
    for(const key of Object.keys(example))byId("meal-"+key).value=String(example[key]);
    byId("meal-room").dispatchEvent(new Event("input"));
    status.textContent="6人で朝食1回の計算例です。すべて仮の金額で、実際の宿の料金ではありません。";
    byId("meal-room").focus();
  });
  function afterCalculator(){
    byId("meal-clear").addEventListener("click",state);
    state();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",afterCalculator);
  else afterCalculator();
}());
</script>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output.resolve()
    root = Path(__file__).resolve().parents[1]
    if path.suffix.lower() != ".html" or path.is_relative_to(root):
        parser.error("Choose a new, private .html file outside this repository.")
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(preview())


if __name__ == "__main__":
    main()
