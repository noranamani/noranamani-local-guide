"""Static Cloudflare Pages error document. No script, dynamic URL, ad, or tracking."""

NOT_FOUND = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,follow">
<meta name="description" content="お探しのページが見つかりません。はりまよりみちの案内から探し直してください。">
<title>ページが見つかりません｜はりまよりみち</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f6f8f9;color:#243949;font:1rem/1.75 system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:38rem;margin:clamp(1rem,10vh,6rem) auto;padding:clamp(1.2rem,5vw,2.5rem);background:white;border-top:5px solid #19574e;border-radius:12px}
p{margin:.8rem 0}strong{color:#1d6053}small{display:inline-block;background:#e3f1e9;color:#1d6053;padding:.14em .75em;border-radius:1.2em;font-weight:700;letter-spacing:.06em}
h1{line-height:1.5;font-size:clamp(1.28rem,4.8vw,1.85rem);margin:1rem 0}
nav{display:grid;gap:.65rem;margin-top:1.4rem}
a{display:block;padding:.7rem .9rem;color:#1d6053;font-weight:700;border:1px solid #1d6053;text-decoration:none;border-radius:.7rem}a:first-child{background:#19574e;color:white}
footer{max-width:38rem;margin:0 auto 1rem}footer a:first-child{background:white;color:#19574e}
a:focus-visible{outline:3px solid #aa4d12;outline-offset:3px}a:hover{text-decoration:underline;text-underline-offset:.2em}
</style></head>
<body><main><p><strong>はりまよりみち</strong></p><small>404</small>
<h1>ページが見つかりません</h1>
<p>URLが違うか、ページが移動した可能性があります。近くのお出かけ先や、家族旅行の予算を調べ直せます。</p>
<nav aria-label="探し直す"><a href="https://harima-yorimichi.pages.dev/">はりまよりみちのトップ</a><a href="https://harima-yorimichi.pages.dev/travel-budget">家族旅行の費用を計算する</a></nav>
</main><footer class="site-footer"><a href="https://harima-yorimichi.pages.dev/about">このサイトについて</a></footer></body></html>
"""
