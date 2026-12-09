"""Modifiers, exclusions and small lexicons.

Modifiers colour the scene (time, weather, company, emotion, season). The
exclusion list keeps idol/celebrity IP out of every deliverable: matches are
flagged for removal, never used as creative material.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Modifier:
    key: str
    label_en: str
    label_ko: str
    signals: tuple[str, ...]
    visual_implication: str


TIME_MODIFIERS: tuple[Modifier, ...] = (
    Modifier("dawn", "dawn", "새벽", ("새벽", "동트", "해뜨기", "dawn", "sunrise", "5시", "6시"), "low warm side light, long shadows, empty streets"),
    Modifier("morning", "morning", "아침", ("아침", "출근", "morning", "아침밥"), "cool daylight, movement, steam from cups"),
    Modifier("afternoon", "afternoon", "오후", ("오후", "점심", "낮", "afternoon", "lunch"), "flat top light, high saturation, busy background"),
    Modifier("evening", "evening", "저녁", ("저녁", "퇴근", "노을", "evening", "sunset", "dusk"), "golden hour, silhouettes, window reflections"),
    Modifier("night", "night", "밤", ("밤", "야식", "야경", "night", "자정"), "point lights, high contrast, warm/cool mix"),
    Modifier("late_night", "late night", "심야", ("새벽", "심야", "자정", "2시", "3시", "막차", "late night", "midnight", "2am"), "single-source light, deep shadows, quiet soundscape"),
)

WEATHER_MODIFIERS: tuple[Modifier, ...] = (
    Modifier("rain", "rain", "비", ("비", "장마", "우산", "rain", "monsoon", "storm"), "wet reflections, umbrella frames, muted palette"),
    Modifier("snow", "snow", "눈", ("눈", "첫눈", "한파", "snow", "frost"), "white balance shift, breath visible, quiet"),
    Modifier("heat", "heat", "폭염", ("폭염", "더위", "무더위", "hot", "heatwave", "습", "찜통"), "haze, sweat, iced drinks, blown highlights"),
    Modifier("cold", "cold", "한파", ("추위", "한파", "영하", "cold", "freezing", "winter"), "steam as subject, layered clothing, blue shadows"),
    Modifier("clear", "clear", "맑음", ("맑", "화창", "clear", "sunny"), "hard shadows, saturated sky, crisp edges"),
)

COMPANY_MODIFIERS: tuple[Modifier, ...] = (
    Modifier("solo", "alone", "혼자", ("혼자", "혼밥", "혼술", "1인", "alone", "solo", "by myself"), "single-subject framing, negative space, no dialogue"),
    Modifier("pair", "with one other", "둘", ("친구", "둘", "같이", "동생", "friend", "together", "with my"), "two-shot, over-the-shoulder, shared object"),
    Modifier("crowd", "in a crowd", "여럿", ("사람들", "줄", "만원", "축제", "crowd", "queue", "people"), "depth layers, focus isolation, ambient noise"),
    Modifier("family", "family", "가족", ("가족", "엄마", "아빠", "할머니", "family", "mom", "dad"), "hands and table framing, no faces needed"),
)

EMOTION_MODIFIERS: tuple[Modifier, ...] = (
    Modifier("tired", "tired", "지침", ("지침", "피곤", "야근", "tired", "exhausted"), "slow push-in, low camera, held beats"),
    Modifier("content", "content", "만족", ("만족", "행복", "좋다", "content", "happy", "cozy"), "warm grade, steady handheld, longer holds"),
    Modifier("rushed", "rushed", "급함", ("급", "바쁘", "늦", "rushed", "late", "busy"), "whip pans, speed ramps, short cuts"),
    Modifier("proud", "proud", "뿌듯", ("뿌듯", "해냈", "성공", "proud", "made it"), "hero angle, centred composition, reveal beat"),
    Modifier("lonely", "lonely", "외로움", ("외로", "혼자", "쓸쓸", "lonely", "alone"), "wide negative space, off-centre subject, room tone"),
)

SEASON_MODIFIERS: tuple[Modifier, ...] = (
    Modifier("spring", "spring", "봄", ("봄", "벚꽃", "개화", "spring", "cherry"), "pink palette, soft light"),
    Modifier("summer", "summer", "여름", ("여름", "장마", "휴가", "summer"), "high contrast, saturated, sweat and ice"),
    Modifier("autumn", "autumn", "가을", ("가을", "단풍", "추석", "autumn", "fall"), "amber palette, long shadows"),
    Modifier("winter", "winter", "겨울", ("겨울", "김장", "크리스마스", "winter", "christmas"), "blue-orange split, steam, warm interiors"),
)

ALL_MODIFIER_GROUPS: dict[str, tuple[Modifier, ...]] = {
    "time": TIME_MODIFIERS,
    "weather": WEATHER_MODIFIERS,
    "company": COMPANY_MODIFIERS,
    "emotion": EMOTION_MODIFIERS,
    "season": SEASON_MODIFIERS,
}


#: Idol / celebrity / franchise terms that must never enter a deliverable.
#: Matching is intentionally broad and case-insensitive; a hit becomes a flag,
#: not creative material.
IP_EXCLUSIONS: tuple[str, ...] = (
    "bts", "방탄", "blackpink", "블랙핑크", "newjeans", "뉴진스", "aespa", "에스파",
    "ive", "아이브", "twice", "트와이스", "stray kids", "스트레이키즈", "exo", "엑소",
    "seventeen", "세븐틴", "enhypen", "엔하이픈", "le sserafim", "르세라핌", "itzy", "있지",
    "nct", "엔시티", "txt", "투모로우바이투게더", "red velvet", "레드벨벳", "girls generation",
    "소녀시대", "super junior", "슈퍼주니어", "bigbang", "빅뱅", "psy", "싸이",
    "아이유", "iu", "유재석", "강호동", "손흥민", "김연아", "faker", "페이커",
    "아이돌", "idol", "연예인", "celebrity", "k-pop star", "kpop idol",
    "pororo", "뽀로로", "카카오프렌즈", "kakao friends", "라인프렌즈", "line friends",
    "sanrio", "산리오", "hello kitty", "disney", "디즈니", "marvel", "마블",
)

#: Korean stopwords for keyword extraction (kept small on purpose).
KO_STOPWORDS: frozenset[str] = frozenset(
    """
    그리고 그런데 그래서 하지만 근데 진짜 너무 아주 정말 좀 잘 안 못 이 그 저 것 수 등 및
    합니다 했습니다 있는 있는데 하다 하면서 이제 우리 저는 제가 나는 내가 오늘 어제 지금 여기
    거기 사람 때 좀 더 가장 완전 많이 조금 다시 계속 그냥 막 왜 뭐 어떻게 언제 어디 누가
    """.split()
)

EN_STOPWORDS: frozenset[str] = frozenset(
    """
    a an the and or but so then this that these those i me my we our you your he she it they
    is are was were be been being am do does did have has had will would can could should
    just really very too also not no yes at in on of to for with from by about as up down
    today yesterday now here there when where who what how why some more most much many
    """.split()
)
