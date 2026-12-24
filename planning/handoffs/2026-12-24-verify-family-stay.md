# 旅行記事の公開直後に古い試算を検出する

2026-12-24 JST。noranamani/noranamani-local-guide、基点 main 4dfe379、検査 9c8f7f1。担当は Codex。所有者が承認した既存5本の公開確認を補うもの。記事の内容と設定の変更はない。

## 再現と対処

[PR #99の記録](https://github.com/noranamani/noranamani-local-guide/pull/99#issuecomment-8014744944)の通り、関連記事や広告が変更されていないため、Cloudflareの反映中に旧HTMLの5本も公開確認に通った。退避した前後のHTMLで再現し、逆方向の切り戻しでも同じ課題を確認。

- scripts/live_site_probe.py の既存の旅行記事検査に、掲載状況、6人分の観光費と客室例、記事内の移動と朝食比較へのリンクの照合を追加。同じ応答を利用し、旧版残存時は従来の不一致ファイルだけの再試行に任せる。配信先が付加する計測要素や可変の時刻は比較に含めない。
- tests/test_live_site_smoke.py で変更前後、試算や休館日の差、リンク不足、重複、切り戻し、末尾への追加とリクエスト数を検証。HTTP取得先、広告、実行時刻、試行上限、公開物・検索設定は変更しない。

## 確認結果と次の手順

- 同一版は変更前後とも全5件適合。旧版を返す5例と切り戻しで新版を返す5例は従来すべて見逃し、修正後は全件検出。実データの再現に外部通信は不要。
- 対象13件成功。全体は一時ファイルの置換拒否が1件あり、同期対象外の新しいコピーで同じコミットの `python -m unittest discover -s tests -q` が315件成功。`python -m scripts.cloudflare_build` と `python -m localguide validate --site` も成功。38ファイルの差はマニフェストの生成日時だけ。画面変更なし。
- 基点を退避済み。最新のunittestとpreviewを確認し、マージ後の通常の公開検査とCloudflareの状態は別々に確認する。検査の誤判定ならこの変更だけをrevertし、#99の本体と既存データを維持する。最新の結果はこのPRを参照。
