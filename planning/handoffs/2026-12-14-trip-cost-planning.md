# 宿泊予算の逆算とWindowsでの検証復旧

2026-12-14 10:53 JST ｜ レビュー依頼用、公開は所有者確認待ち。基点 main `fafc82d`、作業ブランチ `codex/trip-cost-planning-20261214`。Codexが実装・検証し、Web版ChatGPTが差分とCIを確認、所有者が公開可否を判断する。PRのCommitsとChecksが最新のSHAと実行結果の正本。

## 目的と受け入れ条件

家族旅行の総額を比べる際、先に宿泊以外の予算を確保してから候補を絞れるようにする。検索・予約の改善は仮説であり、流入・予約増は未測定。料金の自動取得、提携先の追加、課金は行わない。

- 目標予算から移動費、食費、割引適用後の入場料などを引く。候補の宿代を入れ替えても上限は変わらない。1室1泊の平均は任意の室数と泊数が正しい場合のみ切り捨てで表示。予算超過・未入力・不正値を区別。
- 宿泊記事5本から試算へ進み、公開対象として生成できた日帰り／宿泊一覧だけへ戻れる。トップと試算の見出し・説明に対象地域と使い方を明記。申込や値引きは保証しない。
- 料金や人数の送信・永続保存なし。既存の承認済み広告とPR表示、写真、検索条件を維持。

## 作業範囲と障害の切り分け

- `localguide/core.py` の排他処理をWindowsの1バイト非待機ロックとPOSIXのflockに分岐。二重起動を止め、正常終了・例外後に再取得可能にした。
- `localguide/site.py` で生成ファイルのLFを固定し、確認用HTMLのバイト一致を保つ。トップと試算の説明、存在する旅行カテゴリの判定を更新。
- `localguide/travel_budget.py`、`localguide/travel_guides.py` が試算と記事リンク。対応テストは `tests/test_pipeline.py`、`test_nearby_guides.py`、`test_travel_budget.py`、`test_travel_guides.py`。
- 既存の日次施設更新と監査は [更新実行](https://github.com/noranamani/noranamani-local-guide/actions/runs/49180587643) と [監査実行](https://github.com/noranamani/noranamani-local-guide/actions/runs/49180624246) を照合。Windowsでのテスト不具合はこれらの本番処理と区別した。取得・スケジュール・データ・画像・審査中の旅行記事は無変更。

## 検証

- Windowsの初回は277件中48エラー（fcntl非対応47、改行1）。修正後 `python -m unittest discover -s tests -q` は278件成功。別ディレクトリで `python -m scripts.cloudflare_build` と `python -m localguide validate --site` が成功。8データセット、35ファイル、施設4件、イベント0件。
- オフラインChromium 1440・768・390・320pxで一般15ページを確認。横あふれ・JS例外・欠落ローカル素材なし。予算50,000円、道路代4,000円、食費6,000円、宿泊費28,000円で総額38,000円、宿泊枠40,000円、2室2泊なら10,000円。宿泊費を42,500円に変更しても枠は同じで2案差14,500円。超過・0円・未入力・小数泊・燃費0・初期化・比較消去も確認。試算操作中の追加通信とWeb Storage書込は0。
- Windows互換修正だけのビルドと比較。内部参照408→417、リンク先・フラグメント欠落0。承認済み楽天 `source_html` 5/5が原文のまま。外部参照127件、noindex 3ページ、canonical、サイトマップ、robots、確認用HTML、画像は同一。外部の予約完了テストは行っていない。

## 次の確認と取り消し

最新CIのunittestとpreviewが両方成功してから、予算の文言・広告前の導線・既存PRとの競合をレビューする。未マージ、Cloudflare本番は変更なし。承認後は既存の公開手順で反映し、公開URL・検索・既存の集計値で推移を検証する。公開前はPRを閉じればよい。反映後は対象コミットだけをrevertするPRを作成し、現行の施設データを維持して再ビルドする。
