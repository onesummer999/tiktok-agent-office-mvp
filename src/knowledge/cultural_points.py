"""Korean local-scene knowledge base.

Each entry encodes what a scene *is* in Korean daily life, which part of it
travels to Gen-Z viewers in the Philippines, Taiwan and Europe, and which
visual anchors a director should hunt for. The agents combine these entries
with the user's memo and photo measurements — no external lookup, no API.

Content policy: entries describe *places, objects and rituals*, never idols,
celebrities, or trademarked characters. Brand-facing notes always say to blur
logos rather than feature them.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    key: str
    label_en: str
    label_ko: str
    signals: tuple[str, ...]
    cultural_point: str
    tensions: tuple[str, ...]
    payoffs: tuple[str, ...]
    anchors: tuple[str, ...]
    market_angles: dict[str, str]
    keywords: dict[str, tuple[tuple[str, str], ...]]
    capture_hints: tuple[str, ...]
    brand_fits: tuple[str, ...]
    avoid: tuple[str, ...]


CATEGORIES: tuple[Category, ...] = (
    Category(
        key="convenience_store",
        label_en="24-hour convenience store",
        label_ko="24시 편의점",
        signals=(
            "편의점", "삼각김밥", "컵라면", "컵밥", "도시락", "야식", "심야", "24시", "24시간",
            "라면", "banana milk", "바나나맛우유", "onsen", "온수", "전자레인지", "편돌이", "알바",
            "convenience store", "cvS", "ramen", "kimbap",
        ),
        cultural_point=(
            "The 24-hour convenience store is Korea's open-all-night living room: a single-serving "
            "ritual of cup ramen, triangle kimbap and banana milk, eaten standing at a window counter."
        ),
        tensions=(
            "a meal alone at 2 a.m. looks lonely from outside but feels like freedom from inside",
            "a meal that costs almost nothing but still feels like a ritual",
            "fluorescent store light versus the warmth of the first slurp",
        ),
        payoffs=(
            "the first slurp fogging the window",
            "the cashier's silent nod of solidarity",
            "a receipt that totals a full meal in pocket change",
        ),
        anchors=("cup ramen", "triangle kimbap", "window counter", "fluorescent ceiling", "steam"),
        market_angles={
            "PH": "Manila runs on 24/7 convenience stores too, but the self-cook ramen station turns a purchase into a tiny performance.",
            "TW": "Taiwan treats the convenience store as a national institution; Korea adds the in-store boiling station and the midnight counter.",
            "EU": "Late-night solo eating with no bar tab — a safe, cheap, brightly-lit city fantasy for viewers used to kitchens closing at 22:00.",
        },
        keywords={
            "PH": (
                ("korean convenience store dinner", "cheap late-night meal ideas"),
                ("ramen hack no stove", "dorm-friendly cooking"),
            ),
            "TW": (
                ("韓國便利商店 泡麵機", "how Korean convenience stores cook ramen"),
                ("韓式宵夜 一個人", "solo late-night eating in Korea"),
            ),
            "EU": (
                ("korean convenience store food", "what locals actually eat at night"),
                ("seoul 2am street", "safe night city ambience"),
            ),
        },
        capture_hints=(
            "shoot the boiling-water button press in macro",
            "keep the window reflection so the street reads behind the steam",
            "capture the price tag, not the brand fascia",
        ),
        brand_fits=("convenience retail", "instant noodles", "single-serve drinks", "delivery app", "meal kits"),
        avoid=("store fascia logos (GS25, CU, 7-Eleven) unless blurred", "noodle mascots", "staff faces without consent"),
    ),
    Category(
        key="street_food",
        label_en="bunsik street food",
        label_ko="분식·포장마차",
        signals=(
            "분식", "떡볶이", "순대", "튀김", "어묵", "김밥", "포장마차", "야시장", "붕어빵",
            "호떡", "닭강정", "컵떡볶이", "street food", "tteokbokki", "odeng",
        ),
        cultural_point=(
            "Bunsik is Korea's cheapest communal table: oil, red sauce and paper cups, eaten shoulder "
            "to shoulder with strangers under a plastic sheet."
        ),
        tensions=(
            "the stall looks improvised but the recipe is decades old",
            "spicy food eaten in freezing weather, happily",
            "a queue of strangers becomes a shared table in ninety seconds",
        ),
        payoffs=(
            "the cheese pull or sauce drip in slow motion",
            "the vendor's practiced one-hand ladle flip",
            "a paper cup of broth handed over free",
        ),
        anchors=("red sauce", "steam tray", "paper cup", "plastic stool", "hand-written price sign"),
        market_angles={
            "PH": "Street snacking is universal in Manila; the appeal is the winter-cold version of it — steam as a character.",
            "TW": "Taiwan's night markets are the reference point, so frame Korea's stalls as the colder, saucier cousin.",
            "EU": "Street food as theatre: cooking in front of you, eaten standing, for the price of a coffee.",
        },
        keywords={
            "PH": ("korean street food winter", "cheap eats seoul night"),
            "TW": ("韓國街頭小吃 冬天", "辣炒年糕 路邊攤"),
            "EU": ("seoul street food stall", "eating standing up korea"),
        },
        capture_hints=(
            "get the steam backlit by the stall lamp",
            "one close-up of sauce being poured, one wide of the queue",
            "film the vendor's hands, not their face, unless consent is given",
        ),
        brand_fits=("gochujang / sauce brands", "frozen bunsik", "food tourism board", "kitchenware"),
        avoid=("vendor faces without consent", "shop signage with phone numbers", "claiming health benefits"),
    ),
    Category(
        key="late_night_study",
        label_en="late-night study cell",
        label_ko="공시생·독서실",
        signals=(
            "공시생", "고시원", "독서실", "스터디카페", "시험", "공부", "자격증", "수능", "야근",
            "과제", "논문", "도서관", "책상", "형광등", "study", "exam", "library", "cram",
        ),
        cultural_point=(
            "The study cell is a one-square-metre life: a partitioned desk, a timer, a cup of "
            "instant coffee, and a country that treats endurance as a personality."
        ),
        tensions=(
            "the smallest room in the building holds the biggest ambition",
            "a place designed for silence is full of tiny noises",
            "everyone is alone together",
        ),
        payoffs=(
            "the timer hitting zero",
            "the single highlighter stroke that finishes a chapter",
            "stepping out into daylight after losing track of time",
        ),
        anchors=("partitioned desk", "desk lamp", "timer", "instant coffee", "sticky notes"),
        market_angles={
            "PH": "Exam pressure is a shared language; the novelty is the architecture — a cell built for one.",
            "TW": "Taiwan's cram-school culture mirrors it; the difference is the 24-hour self-study café.",
            "EU": "A quiet shock at the intensity: a country that industrialised studying.",
        },
        keywords={
            "PH": ("korean study cafe", "exam season korea"),
            "TW": ("韓國 讀書室", "考試地獄 韓國"),
            "EU": ("korean study culture", "cram school asia"),
        },
        capture_hints=(
            "frame one desk so the partition edges cut the image into thirds",
            "record room tone — page turns, chair wheels, a timer click",
            "never photograph other students' faces or screens",
        ),
        brand_fits=("stationery", "energy drinks", "study apps", "desk lamps", "noise-cancelling headphones"),
        avoid=("other students' faces or notes", "exam answer sheets", "academic claims"),
    ),
    Category(
        key="transit",
        label_en="rush-hour transit",
        label_ko="출퇴근 지하철",
        signals=(
            "지하철", "버스", "환승", "만원", "출근", "퇴근", "출퇴근", "킥보드", "택시", "정류장",
            "2호선", "막차", "subway", "commute", "bus", "metro", "train",
        ),
        cultural_point=(
            "Seoul's subway at rush hour is a choreography of restraint: no eye contact, headphones in, "
            "eleven million people agreeing to be quiet together."
        ),
        tensions=(
            "extreme density without conversation",
            "everyone is late and nobody runs",
            "a private bubble carried through a crowd",
        ),
        payoffs=(
            "the doors closing on a perfect beat",
            "the one empty seat appearing",
            "a stranger's tiny kindness — a bag moved, a nod",
        ),
        anchors=("handrail", "platform screen door", "headphones", "arrival board", "crowd silhouette"),
        market_angles={
            "PH": "Manila's traffic is legendary; a metro that actually runs on time reads as science fiction.",
            "TW": "Taipei's MRT is the obvious comparison — same order, different volume of people.",
            "EU": "Familiar metro grammar with a different density: a city that runs on 5-minute headways.",
        },
        keywords={
            "PH": ("seoul subway rush hour", "korea commute life"),
            "TW": ("首爾 地鐵 通勤", "韓國 上班族"),
            "EU": ("seoul metro morning", "commute asia megacity"),
        },
        capture_hints=(
            "lock the camera to the door line and let people cross the frame",
            "one close-up of a hand on the rail, one wide of the platform",
            "avoid readable faces and destination text of private destinations",
        ),
        brand_fits=("headphones", "commute apps", "transit cards", "coffee-to-go", "sneakers"),
        avoid=("unconsented close-ups of passengers", "station names used as endorsement", "safety claims"),
    ),
    Category(
        key="apartment_life",
        label_en="one-room apartment life",
        label_ko="원룸·자취방",
        signals=(
            "원룸", "오피스텔", "자취", "옥탑방", "반지하", "빨래", "세탁", "건조대", "베란다",
            "이사", "월세", "1인가구", "one room", "studio", "laundry", "rent",
        ),
        cultural_point=(
            "The one-room is a whole adult life compressed: bed, desk, drying rack and fridge within "
            "four steps, and a window that decides the mood of the day."
        ),
        tensions=(
            "tiny space, fully furnished life",
            "laundry as weather",
            "the window is the only horizon",
        ),
        payoffs=(
            "sunlight hitting the drying rack at the right angle",
            "a two-burner meal that looks like a restaurant plate",
            "the door closing at the end of a day",
        ),
        anchors=("drying rack", "single window", "small fridge", "folded laundry", "two-burner stove"),
        market_angles={
            "PH": "Condo living is aspirational in Metro Manila; the Korean one-room is the affordable version of it.",
            "TW": "Taipei's small-rental culture is close enough that viewers compare prices immediately.",
            "EU": "Tiny-living content without the minimalist aesthetic tax: real clutter, real rent.",
        },
        keywords={
            "PH": ("korean one room apartment", "tiny apartment living"),
            "TW": ("韓國 套房 生活", "小坪數 租屋"),
            "EU": ("seoul studio apartment", "small space living asia"),
        },
        capture_hints=(
            "use the window as the key light and let the room stay slightly dark",
            "one top-down of the floor plan made by objects",
            "clear any mail, bills or name tags before shooting",
        ),
        brand_fits=("home appliances", "storage furniture", "laundry care", "interior rental platforms"),
        avoid=("mail with names/addresses", "building numbers", "landlord signage"),
    ),
    Category(
        key="cafe_study",
        label_en="café as office",
        label_ko="카페 작업",
        signals=(
            "카페", "아메리카노", "얼죽아", "디저트", "노트북", "작업", "카공", "커피", "브런치",
            "cafe", "coffee", "laptop", "latte",
        ),
        cultural_point=(
            "The Korean café is rented living space: one iced Americano buys four hours of air "
            "conditioning, Wi-Fi and permission to sit alone."
        ),
        tensions=(
            "a social space used in total silence",
            "one drink, an entire afternoon, no guilt",
            "the aesthetic is the product",
        ),
        payoffs=(
            "the first sip next to a finished draft",
            "ice rattling as the laptop closes",
            "a view that makes the work look romantic",
        ),
        anchors=("iced americano", "laptop", "window seat", "wood table", "dessert case"),
        market_angles={
            "PH": "Café-hopping is already a Gen-Z default in Manila; the Korean twist is treating it as a workspace.",
            "TW": "Taipei has the same café-work culture; compare iced coffee sizes and plug access.",
            "EU": "The European café tolerates lingering, but Korea industrialised it — a cultural mirror.",
        },
        keywords={
            "PH": ("korean cafe study", "iced americano culture"),
            "TW": ("韓國 咖啡廳 讀書", "冰美式 文化"),
            "EU": ("seoul cafe work culture", "cafe as office asia"),
        },
        capture_hints=(
            "shoot the condensation ring on the table as a time stamp",
            "keep other customers out of focus and unidentifiable",
            "one insert of a receipt with the price, no card numbers",
        ),
        brand_fits=("coffee chains", "laptop accessories", "stationery", "dessert brands"),
        avoid=("café brand logos unless licensed", "other customers' faces", "fabricated productivity claims"),
    ),
    Category(
        key="traditional_market",
        label_en="traditional market",
        label_ko="전통시장",
        signals=(
            "시장", "전통시장", "야시장", "상인", "반찬", "정육", "채소", "좌판", "고등어", "건어물",
            "market", "vendor", "produce",
        ),
        cultural_point=(
            "The traditional market is Korea's loudest archive: hand-written prices, free samples, "
            "and vendors who remember your grandmother."
        ),
        tensions=(
            "chaos that is actually a precise order",
            "the cheapest ingredients with the most ceremony",
            "an analogue economy still running at full volume",
        ),
        payoffs=(
            "a vendor adding one extra piece for free",
            "the sound of a knife on a block",
            "a bag so full it needs two hands",
        ),
        anchors=("hand-written price card", "steel tray", "weighing scale", "plastic awning", "produce crates"),
        market_angles={
            "PH": "Wet-market energy is familiar; the Korean version is the packaging and the free samples.",
            "TW": "Traditional markets are a shared heritage; viewers compare broth, prices and tidiness.",
            "EU": "Farmers-market romance, but open at 6 a.m. and negotiated loudly.",
        },
        keywords={
            "PH": ("korean traditional market", "market food tour seoul"),
            "TW": ("韓國 傳統市場", "市場 美食"),
            "EU": ("seoul market tour", "asia food market"),
        },
        capture_hints=(
            "record the ambient sound — it is half the asset",
            "shoot the price cards and hands, not vendor faces",
            "ask before filming any stall",
        ),
        brand_fits=("food tourism", "seasoning brands", "marketplace apps", "documentary funds"),
        avoid=("vendor faces without consent", "phone numbers and bank slips", "unverified origin claims"),
    ),
    Category(
        key="hanriver_park",
        label_en="Han River picnic",
        label_ko="한강 피크닉",
        signals=(
            "한강", "공원", "돗자리", "치킨", "피크닉", "산책", "자전거", "러닝", "야경", "돛단배",
            "picnic", "river", "park", "chicken",
        ),
        cultural_point=(
            "The Han River park is Seoul's shared balcony: delivery chicken, a picnic mat, a convenience "
            "store bag, and a skyline doing the emotional work."
        ),
        tensions=(
            "nature inside a megacity",
            "a cheap picnic that looks expensive at sunset",
            "thousands of people having separate small evenings",
        ),
        payoffs=(
            "the skyline switching on at once",
            "delivery arriving at the exact mat",
            "the wind taking the paper plate",
        ),
        anchors=("picnic mat", "delivery bag", "river breeze", "skyline", "bicycle"),
        market_angles={
            "PH": "Baywalk sunsets are a national ritual; the Korean version adds delivery-to-your-mat.",
            "TW": "Riverside parks are familiar; the scale and the skyline are the draw.",
            "EU": "A park picnic is ordinary, but delivery to a picnic mat reads as a very Asian convenience.",
        },
        keywords={
            "PH": ("han river picnic", "seoul sunset spot"),
            "TW": ("漢江 野餐", "首爾 夜景"),
            "EU": ("han river park evening", "seoul picnic delivery"),
        },
        capture_hints=(
            "shoot into the sunset for silhouettes, then one detail cut of food",
            "keep the skyline for the final frame — it is the payoff",
            "avoid identifiable strangers in the foreground",
        ),
        brand_fits=("delivery apps", "fried chicken", "beverages", "bicycles", "tourism board"),
        avoid=("unconsented foreground faces", "skyline used as a location ad without permit", "litter shown as cool"),
    ),
    Category(
        key="campus",
        label_en="campus festival day",
        label_ko="대학 캠퍼스",
        signals=(
            "대학", "학교", "캠퍼스", "축제", "강의", "과제", "조별", "동아리", "MT", "학식",
            "campus", "university", "festival", "student",
        ),
        cultural_point=(
            "Korean campus life runs on a compressed clock: same uniform-free crowd, 16-week semesters, "
            "festival nights that erase the hierarchy for one week."
        ),
        tensions=(
            "uniformity and sudden self-expression",
            "a campus that looks like a park and works like a factory",
            "the cafeteria tray that everyone photographs and nobody reviews"
        ),
        payoffs=(
            "the festival lights coming on over a crowd",
            "a cafeteria tray that costs less than a coffee",
            "the library at 11 p.m. still full",
        ),
        anchors=("cafeteria tray", "notice board", "festival stage light", "lecture hall", "student ID lanyard"),
        market_angles={
            "PH": "Campus festival culture is huge in the Philippines; the Korean version is the scale and the food prices.",
            "TW": "Taiwanese university life is a close comparison — viewers compare dorms and cafeteria prices.",
            "EU": "Free tuition debates make a 2,000-won cafeteria tray a political object.",
        },
        keywords={
            "PH": ("korean university festival", "campus life korea"),
            "TW": ("韓國 大學 校慶", "學生餐廳 價格"),
            "EU": ("korean campus life", "student cafeteria asia"),
        },
        capture_hints=(
            "one wide of the crowd, one detail of a tray, one of a notice board",
            "never film student IDs, names on doors, or grades",
            "get consent for any face in focus",
        ),
        brand_fits=("student apps", "stationery", "campus food", "telecom youth plans"),
        avoid=("student IDs and names", "minors' faces", "exam results", "institutional endorsement claims"),
    ),
    Category(
        key="home_food",
        label_en="home table / kimchi",
        label_ko="집밥·김장",
        signals=(
            "집밥", "반찬", "김치", "김장", "된장", "계란말이", "라면", "명절", "엄마", "할머니",
            "장보기", "냉장고", "home cooking", "kimchi", "banchan",
        ),
        cultural_point=(
            "The Korean home table is a rotation of small plates: not a recipe but a system for "
            "turning one shopping trip into a week of meals."
        ),
        tensions=(
            "abundance made of leftovers",
            "a fridge full of containers and nothing to eat",
            "the labour of love that is never counted",
        ),
        payoffs=(
            "the table filling up plate by plate",
            "a hand stealing a piece before dinner",
            "the fridge door closing on next week's meals",
        ),
        anchors=("side-dish containers", "rice bowl", "kimchi jar", "gas range", "kitchen table"),
        market_angles={
            "PH": "Filipino households also run on leftovers and rice; the banchan system is the new idea.",
            "TW": "Taiwan's home cooking has the same small-plate logic — viewers compare pickles and soy.",
            "EU": "Meal-prep content without the plastic: a week of food from one afternoon.",
        },
        keywords={
            "PH": ("korean home cooking banchan", "korean fridge tour"),
            "TW": ("韓國 家常菜 小菜", "韓式 冰箱"),
            "EU": ("banchan meal prep", "korean home table"),
        },
        capture_hints=(
            "top-down of the full table after it is set, before anyone eats",
            "close-up of hands, not faces, to keep it universal",
            "no brand labels on jars; decant or turn them",
        ),
        brand_fits=("kitchenware", "fermentation brands", "groceries", "meal planning apps"),
        avoid=("family faces without consent", "health or diet claims", "branded packaging"),
    ),
    Category(
        key="karaoke_pcbang",
        label_en="coin karaoke / PC bang",
        label_ko="코인노래방·PC방",
        signals=(
            "노래방", "코인노래방", "PC방", "피시방", "오락실", "뽑기", "게임", "노래", "마이크",
            "karaoke", "pc bang", "arcade", "gaming",
        ),
        cultural_point=(
            "Coin karaoke and PC bang are Korea's pressure valves: small rooms, hourly pricing, and "
            "zero judgement about singing or losing badly."
        ),
        tensions=(
            "a private room inside a public building",
            "competitive gaming with snacks as a food group",
            "the same three songs every time",
        ),
        payoffs=(
            "the high note that lands",
            "a game-winning frame frozen on screen",
            "the bill that is smaller than expected",
        ),
        anchors=("microphone", "coin slot", "neon light", "PC monitor glow", "snack tray"),
        market_angles={
            "PH": "Karaoke is a Filipino family institution; the Korean coin room is the solo, private version.",
            "TW": "Taiwan has KTV culture; the coin booth is the cheap, no-commitment alternative.",
            "EU": "Gaming cafés are niche in Europe; the hourly, snack-included model is the novelty.",
        },
        keywords={
            "PH": ("korean coin karaoke", "pc bang gaming"),
            "TW": ("韓國 投幣式KTV", "PC房 文化"),
            "EU": ("korean pc bang", "coin karaoke seoul"),
        },
        capture_hints=(
            "shoot the screen glow on a face-free silhouette",
            "record the room's muffled sound bleed — it sells the place",
            "keep lyrics off screen for copyright safety",
        ),
        brand_fits=("gaming peripherals", "snack brands", "beverage", "entertainment apps"),
        avoid=("song lyrics on screen", "game footage with publisher IP", "other customers' faces"),
    ),
    Category(
        key="photo_booth",
        label_en="four-cut photo booth",
        label_ko="네컷 사진",
        signals=(
            "사진관", "즉석사진", "네컷", "셀카", "필름", "포토부스", "사진", "인생네컷", "photo booth",
            "selfie", "film", "four cut",
        ),
        cultural_point=(
            "The four-cut photo booth is Gen-Z Korea's friendship certificate: a couple of coins, four "
            "frames, a strip that ends up on the back of a phone case."
        ),
        tensions=(
            "a mass-produced object treated as a personal relic",
            "four chances to look natural",
            "the strip is the social contract",
        ),
        payoffs=(
            "the strip printing out",
            "the fourth frame where everyone gives up and laughs",
            "two people splitting the strip",
        ),
        anchors=("photo strip", "curtain", "ring light", "marker pens", "phone case"),
        market_angles={
            "PH": "Photo booths are a mall staple in Manila; the Korean four-cut format and sticker culture travel instantly.",
            "TW": "Taiwanese photo booths are everywhere; the Korean strip is already a known import.",
            "EU": "Analogue photo culture is trending; the cheap, fast, four-frame ritual is the hook.",
        },
        keywords={
            "PH": ("korean four cut photo", "photo booth pose ideas"),
            "TW": ("韓國 四格拍貼", "拍貼機 姿勢"),
            "EU": ("korean photo booth", "four cut photobooth trend"),
        },
        capture_hints=(
            "shoot the printing slot in macro — the mechanical reveal is the hook",
            "show the strip, not the brand of the booth",
            "get written consent from everyone in frame",
        ),
        brand_fits=("photo booth chains", "phone cases", "stationery", "camera apps"),
        avoid=("booth brand marks", "friends' faces without consent", "third-party artwork in the frame"),
    ),
    Category(
        key="delivery_solo",
        label_en="delivery-for-one",
        label_ko="혼밥·배달",
        signals=(
            "배달", "혼밥", "혼술", "1인분", "문 앞", "리뷰", "배달앱", "포장", "혼자", "solo dining",
            "delivery", "takeout", "alone",
        ),
        cultural_point=(
            "Korea normalised eating alone in public: single-portion menus, delivery to your door, and "
            "a review culture that treats a plastic container seriously."
        ),
        tensions=(
            "a meal for one plated like a meal for two",
            "the delivery rider knows the building better than the tenant",
            "eating alone without apology",
        ),
        payoffs=(
            "unboxing the containers into a real plate",
            "the rider's message arriving at the exact minute",
            "the review photo that looks like a restaurant shoot",
        ),
        anchors=("delivery bag", "plastic containers", "door handle", "single plate", "review photo"),
        market_angles={
            "PH": "Food delivery is already huge in Metro Manila; the Korean single-portion system is the new detail.",
            "TW": "Taiwan's delivery apps are everywhere; viewers compare packaging and minimum orders.",
            "EU": "The solo-dining stigma still exists in parts of Europe; Korea's indifference is the appeal.",
        },
        keywords={
            "PH": ("korean solo dining", "delivery unboxing korea"),
            "TW": ("韓國 一人吃饭", "外送 開箱"),
            "EU": ("eating alone korea", "seoul delivery food"),
        },
        capture_hints=(
            "overhead unboxing, hands only, container labels turned away",
            "keep the door threshold out of frame (address safety)",
            "shoot the plate-up as the transformation beat",
        ),
        brand_fits=("delivery platforms", "single-serve food", "tableware", "review communities"),
        avoid=("address, unit number, or door code in frame", "rider's face or plate", "fake review claims"),
    ),
    Category(
        key="work_shift",
        label_en="part-time shift",
        label_ko="알바·야근",
        signals=(
            "알바", "야근", "회사", "사무실", "인턴", "출근", "퇴근", "회식", "탕비실", "명찰",
            "part-time", "shift", "office", "overtime", "work",
        ),
        cultural_point=(
            "The part-time shift is Korea's universal first job: a uniform, a POS screen, a break room "
            "with a microwave, and a coworker who becomes a friend for exactly one semester."
        ),
        tensions=(
            "invisible labour made visible for eight seconds",
            "the break room is the only private place",
            "everyone is someone's customer",
        ),
        payoffs=(
            "the clock-out",
            "a shared snack in the break room",
            "the first pay slip",
        ),
        anchors=("uniform", "POS screen", "break room", "time clock", "name tag (blurred)"),
        market_angles={
            "PH": "Service-work culture is deeply familiar; the Korean uniform-and-POS detail is the new texture.",
            "TW": "Taiwan's convenience-store and café part-time economy is a direct comparison.",
            "EU": "Zero-hour contracts make the Korean shift system legible and debate-worthy.",
        },
        keywords={
            "PH": ("korean part time job", "convenience store shift"),
            "TW": ("韓國 打工", "便利商店 打工"),
            "EU": ("working in korea", "seoul part time job"),
        },
        capture_hints=(
            "blur name tags, staff boards and POS customer data",
            "one insert of hands, one of the clock",
            "never film a customer or their payment screen",
        ),
        brand_fits=("job platforms", "uniform suppliers", "energy drinks", "personal finance apps"),
        avoid=("employer names", "coworker faces without consent", "customer data on screens", "wage complaints framed as fact"),
    ),
)

CATEGORY_BY_KEY: dict[str, Category] = {c.key: c for c in CATEGORIES}

#: Fallback when nothing matches — keeps the pipeline useful for any photo.
DEFAULT_CATEGORY = Category(
    key="everyday_detail",
    label_en="everyday Korean detail",
    label_ko="일상의 디테일",
    signals=(),
    cultural_point=(
        "The ordinary Korean detail — a hand-written sign, a stacked delivery box, a bus-stop queue — "
        "is the part foreign viewers cannot Google, which is exactly why it travels."
    ),
    tensions=(
        "ordinary to locals, exotic to outsiders",
        "the detail that is too small to photograph and too specific to forget",
    ),
    payoffs=(
        "a close-up that answers a question the viewer did not know they had",
        "the moment the ordinary object reveals its purpose",
    ),
    anchors=("hand-written sign", "street furniture", "packaging", "queue", "window reflection"),
    market_angles={
        "PH": "A small, specific slice of Korean daily life — the kind of detail that reads as a travel secret.",
        "TW": "A detail close enough to Taiwanese daily life to compare, different enough to save.",
        "EU": "The anti-tourist angle: what a local notices and a visitor walks past.",
    },
    keywords={
        "PH": ("korean daily life", "seoul local detail"),
        "TW": ("韓國 日常", "首爾 生活 細節"),
        "EU": ("korean everyday life", "seoul hidden detail"),
    },
    capture_hints=(
        "one macro detail, one wider frame that explains it",
        "keep signage text legible but brand-free",
    ),
    brand_fits=("tourism content", "documentary channels", "stationery", "local guides"),
    avoid=("readable personal data", "brand logos", "unconsented faces"),
)


#: Korean surface words → the English visual anchor they map to.
#: Used to pick a *named* core object out of a Korean memo instead of guessing.
ANCHOR_KO: dict[str, str] = {
    "컵라면": "cup ramen",
    "라면": "cup ramen",
    "삼각김밥": "triangle kimbap",
    "김밥": "gimbap roll",
    "바나나맛우유": "banana milk",
    "바나나우유": "banana milk",
    "창가": "window counter",
    "카운터": "window counter",
    "형광등": "fluorescent ceiling",
    "증기": "steam",
    "김이": "steam",
    "떡볶이": "tteokbokki tray",
    "순대": "sundae plate",
    "어묵": "fish-cake skewer",
    "튀김": "fried snack basket",
    "호떡": "sweet pancake griddle",
    "칸막이": "partitioned desk",
    "독서실": "partitioned desk",
    "스탠드": "desk lamp",
    "타이머": "timer",
    "포스트잇": "sticky notes",
    "메모지": "sticky notes",
    "손잡이": "handrail",
    "스크린도어": "platform screen door",
    "이어폰": "headphones",
    "헤드폰": "headphones",
    "전광판": "arrival board",
    "인파": "crowd silhouette",
    "건조대": "drying rack",
    "빨래": "drying rack",
    "창문": "single window",
    "냉장고": "small fridge",
    "가스레인지": "two-burner stove",
    "인덕션": "two-burner stove",
    "아메리카노": "iced americano",
    "얼죽아": "iced americano",
    "노트북": "laptop",
    "가격표": "hand-written price card",
    "쟁반": "steel tray",
    "저울": "weighing scale",
    "천막": "plastic awning",
    "돗자리": "picnic mat",
    "배달": "delivery bag",
    "야경": "skyline",
    "자전거": "bicycle",
    "식판": "cafeteria tray",
    "게시판": "notice board",
    "축제": "festival stage light",
    "반찬": "side-dish containers",
    "반찬통": "side-dish containers",
    "밥그릇": "rice bowl",
    "김치통": "kimchi jar",
    "김치": "kimchi jar",
    "식탁": "kitchen table",
    "마이크": "microphone",
    "동전": "coin slot",
    "네온": "neon light",
    "모니터": "PC monitor glow",
    "과자": "snack tray",
    "네컷": "photo strip",
    "사진": "photo strip",
    "커튼": "curtain",
    "명찰": "name tag",
    "유니폼": "uniform",
    "계산대": "POS screen",
    "포스": "POS screen",
    "휴게실": "break room",
    "탕비실": "break room",
    "포장 용기": "plastic containers",
    "접시": "single plate",
    "문고리": "door handle",
}
