# 近場9施設の掲載審査準備（2026年12月17日）

[依頼と再確認記録](https://github.com/noranamani/noranamani-local-guide/pull/89#issuecomment-7790144257) と [12月15日の確認資料](nearby-editorial-review-2026-12-15.md) を引き継ぐ。作業日は所有者の審査日を兼ねない。**一括審査は保留**。現在の [掲載データ](../data/nearby_spots.json) の `reviewed_on` は2026年10月19日。60日目の12月18日までが対象。

## 確認の範囲

大中以外の8施設は12月15日の先行確認を引き継ぎ、現行の案内と参照先を照合した。各欄は所有者が判断する項目。リンク先の画像・文章の転載権を取得したという意味はない。

|施設と現行リンク|案内で区別する内容|リンク・素材の確認先|
|---|---|---|
|[権現総合公園](https://www.city.kakogawa.lg.jp/soshikikarasagasu/kensetsubu/koenryokuchika/news/46090.html)|市の年齢別遊具と駐車エリアの区別|市|
|[みとろの丘（みとろフルーツパーク）](https://www.city.kakogawa.lg.jp/soshikikarasagasu/chiikishinkobu/mitorofurutsupaku/1415852687342.html)|園内、屋内施設、店舗ごとの営業条件|市|
|[日岡山公園](https://kako-navi.jp/spot/18930.html)|観光協会のこども広場と市の運動施設の区別|観光協会|
|[浜の宮公園](https://www.city.kakogawa.lg.jp/soshikikarasagasu/kensetsubu/koenryokuchika/toshikeikaku/park/45884.html)|自由広場とプール等の個別条件|市|
|[加古川海洋文化センター](https://www.city.kakogawa.lg.jp/shiseijoho/kakogawashinoshisetsu/kyoiku_bunkashisetsu/1416287804503.html)|市の名称表記、遊び場と図書室の利用時間の違い|市|
|[大中遺跡公園](https://www.town.harima.lg.jp/kyodoshiryokan/kanko/kyodoshiryokan/kodainomura.html)|史跡と町立公園の範囲、駐車案内の差異（下記）|町への一報と個別ページの扱い|
|[石ケ谷公園](https://e-akashi.jp/isi-park/)|運営者の大型遊具案内と付帯施設の条件|公園運営者|
|[鶴林寺公園](https://www.city.kakogawa.lg.jp/soshikikarasagasu/kensetsubu/koenryokuchika/toshikeikaku/park/45661.html)|公園の芝生・機関車と寺院の拝観の区別|市|
|[志方東公園](https://www.city.kakogawa.lg.jp/soshikikarasagasu/kensetsubu/koenryokuchika/toshikeikaku/park/45740.html)|芝生広場と予約制運動施設、有料照明の区別|市|

## 大中遺跡公園の判断を分ける

- [町の郷土資料館の案内](https://www.town.harima.lg.jp/kyodoshiryokan/kanko/kyodoshiryokan/kodainomura.html) は季節別の開園・休園日と300円、[町の施設情報](https://www.town.harima.lg.jp/eizen/chosejoho/machiyakuba/universal.html) は町立公園について24時間と200円を記載。[兵庫県立考古博物館のアクセス](https://www.hyogo-koukohaku.jp/modules/info/index.php?action=PageView&page_id=11) は町営駐車場を300円としている。町の資料は先行確認と今回の公式検索結果、博物館は今回の案内本文で照合した。対象範囲の一致は未確認。利用時間・料金を一つに決めず、来園前の確認を促す現行文を維持する。
- [町のリンク条件](https://www.town.harima.lg.jp/kikaku/sitepolicy/chosakuken-link.html) は企画課への連絡を求め、トップページへのリンクを推奨している。必要なのは連絡の事実確認。返信必須とは読み取れない。連絡済みなら再送せず、確認できない場合に限り所有者が既存の案を使って対応する。自動送信はしない。連絡先・個人名・メール本文や画像を公開記録に残さない。
- 現行の個別ページへのリンクを維持できるか、既存の独自文と [画像台帳](../localguide/assets/nearby_image_manifest.json) の利用範囲が適切かを所有者が審査する。町への連絡だけで他の8施設を含めた承認にはしない。AI生成イメージの表示とローカル画像10点（表紙と各施設）を維持する。

## 次に判断すること

- [ ] 所有者が、企画課への一報の有無・実施日・手段を確認する。
- [ ] 所有者が9施設の通常リンク、掲載内容、画像と利用範囲を審査する。特に町の個別ページ、観光協会、石ケ谷の運営者の扱いを明確にする。
- [ ] 上記がそろった後に限り、実際に審査して承認した日付と根拠を記録して、最新mainから別の更新PRを作る。画像台帳の日付、CSV取得許諾、他の確認日は自動で変更しない。本文訂正やリンク変更を要する場合も差分を審査する。
- [ ] 9件のまま通常の全試験、静的生成、リンク・画像・広告・検索設定の照合とCIを行う。所有者の本番反映承認後に公開経路で配信を確認する。

連絡・審査のいずれかが未確認なら日付は据え置く。12月19日0時（日本時間）以降の生成では、近場ページを閲覧可能なまま `noindex,follow` とし、同ページのcanonicalとサイトマップ項目を除く。静的配信のため表示が切り替わるのは次の正常ビルドの反映後。トップと旅行費用計算は引き続き独立して判定する。一括日付を使うため、8施設の確認だけで期限を延ばさない。大中だけの扱いを分ける場合は個別に提案し、承認前の除外はしない。
