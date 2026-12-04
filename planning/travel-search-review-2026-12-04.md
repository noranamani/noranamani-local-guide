# 旅行記事の検索公開レビュー 2026-12-04
所有者の旅行記事SEO公開・収益化依頼により、既存3記事を再確認し approved に変更。既存の正式URL、90日の記事確認期限、検索対象の判定関数は変更しない。旅行一覧も既存判定により対象化。確認日時は2026-12-04 15:00 JST。公開済みの旅行年・実訪問順は所有者の以前の説明と照合した。追加の家族の個人情報・宿泊金額・確定していない訪問日は公開しない。
## 根拠
- 淡路: https://awajihanasajiki.jp/ 、 https://awaji-kaikyopark.kkr.mlit.go.jp/about 、 https://www.england-hill.com/ 。花畑・開花案内、園内案内、体験案内を確認。モデルコースであって実訪問ではない。地域ごとの日程・花や体験の確認手順を追記。
- 山陰: https://mizuki.sakaiminato.net/road/ 、 https://www.forestpark.or.jp/ 、 https://izumooyashiro.or.jp/ 、 https://gamf.jp/ 、 https://www.torican.jp/spot/detail_1064.html 。訪問先と公式案内を確認。宿泊施設のコテージ/ログハウスの案内を確認。実訪問記事としてタイトル・カードの表記を修正。現行料金は掲載しない。
- 姫路・赤穂: https://www.city.himeji.lg.jp/castle/0000007738.html 、 https://rekihaku.pref.hyogo.lg.jp/guide/information/ 、 https://www.hyogo-park.or.jp/akokaihin/contents/about/index.html 、 https://www.hyogo-tourism.jp/fcnet/location/detail_1369.html 。姫路城周辺と赤穂海浜公園の施設、塩の展示を確認。モデルコースと明記。
公式サイトの参照は手動の閲覧・内容の確認のみ（検索キャッシュの場合は取得時点の情報）。料金や開館日、割引、空室、体験の実施予定は今回の固定情報として認定しない。自動巡回は追加しない。広告HTMLは従来の2件を完全一致で保持し、第三の広告は作成しない。楽天API・広告へのクリックなし。検索登録の可否と実際のインデックスは区別し、Search Console送信は未実施。
## 検証
既存の回帰テストは historical preview fixture を明示し、現在のSEO対象4ページと既存の対象を区別する。既存の日次公開・施設・イベントの判定は変更しない。CI unittest/preview を確認した後マージし、Cloudflare公開後のlive probeでメタ、canonical、sitemapを検証する。
