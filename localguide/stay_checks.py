"""Manually reviewed examples for existing overnight articles. No data collection."""
from dataclasses import dataclass
from html import escape

from .core import safe_url


@dataclass(frozen=True)
class Visit:
    stop: str
    heading: str
    notice: str
    venue: str
    subtotal: int
    admission: str
    access: str
    lodging: str
    capacity: str
    plan: str
    references: tuple[tuple[str, str], ...]


# First checked against the operators' published guidance on 2026-12-23 JST.
# Dates here apply only to the sidebar, never to an article's SEO review clock.
VISITS = {
    "awaji-family-one-night": Visit(
        stop="淡路島 国営明石海峡公園",
        heading="6人で泊まれる棟と公園の駐車場所",
        notice="12月31日と1月1日は休園。冬の12〜2月は海岸南駐車場と海岸口ゲートが閉まります。",
        venue="淡路島 国営明石海峡公園",
        subtotal=1400,
        admission="大人450円×2人と淡路口の普通車1台500円。"
                  "中学生以下は入園無料です。",
        access="身体障害者手帳・療育手帳・精神障害者保健福祉手帳のいずれかを提示すると、本人と付添1人の入園料が無料です。"
               "6人で普通車1台なら駐車料も免除。"
               "本人が小学生で大人1人が付添なら、残る大人1人分の450円を見込みます。",
        lodging="ウェルネスパーク五色",
        capacity="丘の上のログハウスとサンセットログハウスは各棟8人まで。"
                 "3歳から1人に数えます。"
                 "ロッジは5人までなので、この6人ならログハウスの方を調べます。",
        plan="棟の近くに車を1台置けます。"
             "雨なら荷物を運ぶ距離も確認。"
             "花さじき、イングランドの丘、橋の通行料は別に見積もります。",
        references=(
            ("ログハウスの定員", "https://www.takataya.jp/loghouse"),
            ("宿の駐車場所", "https://www.takataya.jp/faq"),
            ("公園の休園日・入園料・駐車料", "https://awaji-kaikyopark.kkr.mlit.go.jp/about"),
        ),
    ),
    "himeji-ako-family-one-night": Visit(
        stop="兵庫県立歴史博物館",
        heading="雨の日の博物館と6人で泊まる部屋",
        notice="2026年12月21日〜2027年1月4日は休館。1月5日に開館予定です。休館日は屋内の行き先を入れ替えてください。",
        venue="兵庫県立歴史博物館",
        subtotal=400,
        admission="開館日の2階常設有料ゾーンで大人200円×2人。"
                  "高校生以下もチケットを受け取りますが無料です。"
                  "特別展・企画展は料金が変わります。",
        access="障がい者料金の対象となる大人は手帳またはミライロIDの提示で50円、介護者は本人1人につき1人無料です。"
               "博物館に一般駐車場はありません。"
               "姫路城と続けて回るなら周辺の有料駐車場を選び、両方の滞在時間で計算します。",
        lodging="赤穂ハイツ",
        capacity="特別和洋室（54㎡）は定員2〜6人で喫煙可。"
                 "禁煙が条件なら別の部屋も検討してください。"
                 "通常の和洋室は5人まで。"
                 "赤穂海浜公園オートキャンプ場のコテージも上限は種類ごとに5人と4人です。",
        plan="2室に分けるなら、大人1人と小学生2人ずつで受け付けるか、寝具を何組用意できるかを確かめます。"
             "姫路城や赤穂での体験料は別です。",
        references=(
            ("赤穂ハイツの部屋別定員", "https://ako-haitu.jp/rooms/"),
            ("コテージの上限", "https://www.ako-autocamp.com/cottage/"),
            ("博物館の観覧料", "https://rekihaku.pref.hyogo.lg.jp/guide/information/"),
            ("年末年始の休館", "https://rekihaku.pref.hyogo.lg.jp/topics/21871/"),
            ("周辺駐車場", "https://rekihaku.pref.hyogo.lg.jp/access/"),
        ),
    ),
    "okayama-kurashiki-family-one-night": Visit(
        stop="岡山後楽園",
        heading="共通券の差額と、倉敷で泊まる部屋",
        notice="岡山城は12月29〜31日が休館。休館日や特別展で共通券の販売が止まる場合があります。",
        venue="岡山後楽園・岡山城",
        subtotal=1600,
        admission="共通券800円×大人2人。"
                  "単券は両施設とも大人500円で計2,000円。"
                  "2か所なら400円安く、雨で岡山城だけなら大人2人で1,000円です。"
                  "小学生は両施設とも無料。"
                  "後楽園の高校生以下無料は2027年3月31日までの案内です。",
        access="両施設とも対象の手帳等で本人と介護者1人が無料。"
               "共通券を買う前に適用を確認します。"
               "後楽園の普通車は通常40分100円。"
               "減免には日本で交付された対象の手帳等が必要です。"
               "入園時に正門の券売り場で駐車券と一緒に提示すると駐車料が無料になります。"
               "烏城公園駐車場は対象手帳を精算前に提示すると半額です。",
        lodging="倉敷シーサイドホテル",
        capacity="和室18畳は5〜8人用で禁煙。"
                 "一部は室内に浴室がないため、部屋のお風呂を使いたい場合は要確認です。"
                 "普通車の駐車は原則無料で予約不要です。",
        plan="倉敷市立自然史博物館の分は別です。"
             "後の2日分の例には共通券が含まれます。"
             "岡山市に泊まる案と、初日に倉敷へ移る案の駐車時間も比べます。",
        references=(
            ("ホテルの和室", "https://www.kurashiki-seaside.co.jp/rooms.html"),
            ("宿の駐車条件", "https://www.kurashiki-seaside.co.jp/faq.html"),
            ("後楽園の券と減免", "https://okayama-korakuen.jp/goriyo/441.html"),
            ("岡山城と烏城公園駐車場", "https://okayama-castle.jp/guide/"),
        ),
    ),
    "naruto-tokushima-family-one-night": Visit(
        stop="徳島県立博物館",
        heading="土日の博物館と、車で泊まるときの注意",
        notice="12月29日〜1月4日と原則月曜日は休館。祝日などで月曜が開館する週は、翌日の休館も確かめてください。",
        venue="徳島県立博物館",
        subtotal=800,
        admission="通常の土日なら常設展は大人400円×2人。"
                  "長期休暇などの免除がない平日なら小学生100円×4人も必要で計1,200円です。"
                  "開館する祝日・振替休日は常設展が全員無料です。",
        access="障がいのある方と介助者1人は、証明できるものの提示で常設展と企画展が無料です。"
               "幅の広い駐車区画とエレベーターがあります。"
               "企画展には常設展の祝日料金を使えません。",
        lodging="プチホテル017",
        capacity="徳島市の和洋室「ファミリーデラックスルーム」は定員9人。"
                 "和室のスタンダードファミリーは5人までです。"
                 "6人で使うベッドと敷布団の内訳を確認します。",
        plan="宿の駐車場は予約制。"
             "入口の1台分は軽自動車専用で、幅・高さとも1.8mまでです。"
             "6人で乗る車は裏手の区画に入るかを確認。"
             "渦の道とエディは年齢区分が異なるので、後の中高生を含む試算と合算しません。",
        references=(
            ("客室と寝具", "https://017reina.com/rooms/"),
            ("宿の駐車区画", "https://017reina.com/access/"),
            ("博物館の観覧料", "https://museum.bunmori.tokushima.jp/indexnew_admission.html"),
            ("博物館の休館日", "https://museum.bunmori.tokushima.jp/indexnew_kaikan.html"),
            ("駐車場と館内設備", "https://museum.bunmori.tokushima.jp/guidance.html"),
        ),
    ),
    "sanin-family-one-night": Visit(
        stop="青山剛昌ふるさと館",
        heading="移転する展示の予約と、荷物を運ぶ距離",
        notice="現館の営業は2027年1月11日まで。新館は3月28日開館予定です。1月12日〜3月27日は展示を旅程から外してください。",
        venue="青山剛昌ふるさと館の現館",
        subtotal=2600,
        admission="現館の当日券で大人700円×2人と小学生300円×4人。"
                  "新館は2027年3月1日から前売り開始予定で、当面は完全予約制です。"
                  "現館の金額や割引は新館の見積もりに使いません。",
        access="現館は手帳等の提示で本人と付添1人の個人券が半額。"
               "対象が小学生1人と付添の大人1人の場合、150円と350円を引いて6人で2,100円です。"
               "館前はバス専用。"
               "普通車は道の駅大栄と現館の間の無料駐車場を使います。",
        lodging="松江市宍道ふるさと森林公園",
        capacity="旅行記に登場する宿で、別の日に6人で泊まる例です。"
                 "ログハウスは年齢を問わず1棟14人まで。"
                 "旅行記の当日に使った棟を示すものではありません。",
        plan="棟のそばに駐車できず、荷物は駐車場から40〜100m運びます。"
             "雨なら荷物の分け方や傘、チェックインまでの時間を見直します。",
        references=(
            ("ログハウスの定員と駐車場所", "https://www.forestpark.or.jp/stay/loghouse/"),
            ("現館の利用条件", "https://www.gamf.jp/42.html"),
            ("新館の日程と前売り", "https://www.gamf.jp/3864.html"),
        ),
    ),
}


def visit_for(guide):
    """A sidebar belongs to one approved overnight itinerary and its named stop."""
    visit = VISITS.get(guide["id"])
    if not visit or guide["review_status"] != "approved" or len(guide["days"]) != 2:
        return None
    if (guide["id"] == "sanin-family-one-night") != (guide.get("trip_basis") == "actual_trip"):
        return None
    if any(stop["name"] == visit.stop for day in guide["days"] for stop in day["stops"]):
        return visit
    return None


def visit_html(visit):
    sources = "".join(
        '<li><a href="' + escape(safe_url(url), quote=True) + '" rel="noopener noreferrer">'
        + escape(label) + ' ↗</a></li>'
        for label, url in visit.references
    )
    return (
        '<section id="stay-six" class="notice" aria-labelledby="stay-six-title">'
        '<p class="eyebrow">大人2人・小学生4人の試算例</p>'
        '<h2 id="stay-six-title">' + escape(visit.heading) + '</h2>'
        '<h3>' + escape(visit.venue) + 'での小計　' + f'{visit.subtotal:,}円' + '</h3>'
        '<p>' + escape(visit.admission) + '</p>'
        '<p>' + escape(visit.access) + '</p>'
        '<h3>6人で泊まる部屋の例　' + escape(visit.lodging) + '</h3>'
        '<p>' + escape(visit.capacity) + '</p>'
        '<p>' + escape(visit.plan) + '</p>'
        '<p class="muted">小計は上に記した観光分だけです。ほかの立ち寄り先や食事、移動費を別に見積もってから、'
        '宿に使える額を計算してください。定員は目安です。日程と子どもの年齢を指定し、寝具や食事の条件を確かめましょう。</p>'
        '<details><summary>この試算と部屋の公式情報（2026年12月23日確認）</summary>'
        '<ul>' + sources + '</ul></details></section>'
    )
