"""Market profiles for the Philippines, Taiwan and Europe.

Used by the Discovery (keywords), Writer (localised lines) and Legal-Security
(compliance) agents. Nothing here is legal advice; it is a checklist generator.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MarketProfile:
    code: str
    name_en: str
    name_ko: str
    language: str
    caption_style: str
    platforms: tuple[str, ...]
    monetisation: tuple[str, ...]
    laws: tuple[str, ...]
    sensitivities: tuple[str, ...]
    phrase_samples: dict[str, str]


MARKET_PROFILES: dict[str, MarketProfile] = {
    "PH": MarketProfile(
        code="PH",
        name_en="Philippines",
        name_ko="필리핀",
        language="Filipino / Taglish captions, English subtitles",
        caption_style="Warm, communal, lightly self-deprecating; Taglish particles (grabe, sulit, sana all) read as native Gen-Z.",
        platforms=("TikTok PH", "Facebook Reels", "Instagram Reels", "Shopee / Lazada affiliate"),
        monetisation=("Shopee & Lazada affiliate links", "TikTok Shop live selling", "local F&B brand deals", "Facebook bonus / Reels payout"),
        laws=(
            "Data Privacy Act of 2012 (RA 10173) — consent before processing identifiable images",
            "Civil Code Art. 26 — privacy and dignity of person",
            "Intellectual Property Code (RA 8293) — music, fonts, footage",
            "Consumer Act (RA 7394) — no misleading price or health claims",
            "FDA Philippines — food/nutrition claims require substantiation",
        ),
        sensitivities=(
            "Do not frame poverty, informal settlements or street labour as comedy",
            "Catholic imagery and religious practice: respectful distance only",
            "Family and elder respect is a strong norm; avoid mocking hierarchy",
            "Typhoon/flood context is recent trauma for many viewers — no disaster aesthetic",
        ),
        phrase_samples={
            "hook": "Ano 'yan?",
            "wonder": "Ang galing!",
            "appetite": "Ang sarap!",
            "value": "Sulit!",
            "close": "Sana all.",
            "invite": "Tara, try natin.",
        },
    ),
    "TW": MarketProfile(
        code="TW",
        name_en="Taiwan",
        name_ko="대만",
        language="Traditional Chinese captions (繁體中文), no simplified characters",
        caption_style="Playful, comparison-driven, heavy on '太扯' / '超' intensifiers; food and price comparisons land hardest.",
        platforms=("TikTok TW", "Instagram Reels", "YouTube Shorts", "Dcard / Threads sharing"),
        monetisation=("PChome / momo affiliate", "convenience-store co-branding", "travel affiliate (KKday/Klook)", "YouTube Shorts fund"),
        laws=(
            "Personal Data Protection Act (個人資料保護法) — image and data consent",
            "Copyright Act (著作權法) — music, footage, meme assets",
            "Civil Code Art. 18 — personality rights (portrait, name)",
            "Fair Trade Act (公平交易法) — advertising must not mislead",
            "Food Safety and Sanitation Act — food claims",
        ),
        sensitivities=(
            "Use Traditional Chinese only; simplified characters read as a political statement",
            "Avoid PRC flags, maps, or 'Chinese Taipei' framing unless quoting an official context",
            "Food origin disputes (kimchi, bubble tea) — describe, do not claim ownership",
            "Do not use Taiwanese people as background 'locals' without consent",
        ),
        phrase_samples={
            "hook": "這是什麼？",
            "wonder": "太扯了吧",
            "appetite": "看起來超好吃",
            "value": "也太便宜",
            "close": "好想去韓國",
            "invite": "下次一起去",
        },
    ),
    "EU": MarketProfile(
        code="EU",
        name_en="Europe",
        name_ko="유럽",
        language="English captions with metric units (€, °C, km)",
        caption_style="Dry, deadpan, detail-led; irony over hype; prices in euros and comparisons to local norms.",
        platforms=("TikTok EU", "Instagram Reels", "YouTube Shorts", "Reddit / Threads"),
        monetisation=("brand whitelisting", "Amazon EU affiliate", "tourism board campaigns", "Patreon / memberships"),
        laws=(
            "GDPR (EU 2016/679) — lawful basis for identifiable images, right to erasure",
            "Copyright Directive (EU 2019/790) — platform licensing, quotation exceptions",
            "UCPD (2005/29/EC) — no misleading claims, clear ad disclosure",
            "Food Information Regulation (EU 1169/2011) — nutrition/health claims",
            "AI Act (EU 2024/1689) — transparency for synthetic or AI-altered media",
            "Digital Services Act (EU 2022/2065) — platform content obligations",
        ),
        sensitivities=(
            "Disclose paid partnerships and gifted products per national rules (e.g. UK CAP, DE UWG)",
            "Avoid 'eco-friendly' / 'sustainable' claims without evidence (Green Claims Directive)",
            "Minors' faces and school settings need heightened care (GDPR Art. 8)",
            "Do not present a local ritual as a novelty 'hack' — frame as observation",
        ),
        phrase_samples={
            "hook": "Wait — what is that?",
            "wonder": "This is not what I expected.",
            "appetite": "That looks unreal.",
            "value": "€2 for all of this?",
            "close": "Adding this to the list.",
            "invite": "Save this for Seoul.",
        },
    ),
}

MARKET_ORDER: tuple[str, ...] = ("PH", "TW", "EU")


def get_profile(code: str) -> MarketProfile:
    return MARKET_PROFILES.get(code, MARKET_PROFILES["EU"])
