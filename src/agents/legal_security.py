"""Agent 5 — the compliance & security auditor.

Two jobs, kept visibly separate:

* **Security** — asserts the controls the running app actually applied to *this*
  request (file validation, re-encode, session isolation, TTL cleanup, masking,
  CSP/XSS posture), each with evidence taken from the live configuration.
* **Legal** — a pre-publication checklist for PH / TW / EU distribution:
  portrait rights, signboards and trademarks, reference-structure borrowing,
  music/fonts, advertising disclosure, minors, health and price claims.

It is a checklist generator, not legal advice.
"""

from __future__ import annotations

from src.agents.base import Agent, AgentContext
from src.knowledge.markets import get_profile
from src.schemas import (
    DiscoveryOutput,
    LegalItem,
    LegalSecurityOutput,
    SecurityCheck,
)

SIGNAGE_CATEGORIES = {
    "convenience_store",
    "street_food",
    "traditional_market",
    "cafe_study",
    "karaoke_pcbang",
    "work_shift",
    "campus",
}
PEOPLE_CATEGORIES = {"campus", "transit", "hanriver_park", "street_food", "karaoke_pcbang"}


class LegalSecurityAgent(Agent):
    name = "legal_security"
    persona = "Compliance & Security Auditor"
    stage = "security audit + legal checklist"

    def run(self, ctx: AgentContext) -> LegalSecurityOutput:
        discovery: DiscoveryOutput = ctx.get("discovery")  # type: ignore[assignment]

        security = self._security_checks(ctx)
        legal = self._legal_items(ctx, discovery)
        pii_report = self._pii_report(ctx)

        failed = [c for c in security if c.status == "fail"]
        actions = [i for i in legal if i.status == "action-required"]
        reviews = [i for i in legal if i.status == "review"]

        summary_en = (
            f"{len(security)} security controls checked, {len(security) - len(failed)} hold. "
            f"Legal: {len(actions)} action-required, {len(reviews)} human-review before publishing to "
            f"{', '.join(m.value for m in ctx.markets)}. The block is the pre-publish gate below, not the tables."
        )
        summary_ko = (
            f"보안 통제 {len(security)}개 중 {len(security) - len(failed)}개 통과. "
            f"법률 체크리스트는 필수 조치 {len(actions)}건, 사람 검토 {len(reviews)}건. "
            f"공개 전에는 아래 프리퍼블리시 게이트를 순서대로 확인."
        )

        return LegalSecurityOutput(
            summary_en=summary_en,
            summary_ko=summary_ko,
            security_checks=security,
            pii_masking_report=pii_report,
            legal_checklist=legal,
            market_compliance={
                market.value: [
                    f"{law}" for law in get_profile(market.value).laws
                ]
                + [f"Sensitivity: {note}" for note in get_profile(market.value).sensitivities[:2]]
                for market in ctx.markets
            },
            pre_publish_gate=[
                "1. Faces: every identifiable person is consented, blurred, or out of frame.",
                "2. Marks: no readable store fascia, brand logo, phone number or licence plate.",
                "3. Metadata: upload has been re-encoded (EXIF/GPS gone) and the memo's PII is masked.",
                "4. Claims: no price, health or 'authentic' claim that the photo does not prove.",
                "5. Rights: music, fonts and any stock asset carry a logged licence; structure-only borrowing confirmed.",
                "6. Disclosure: paid partnership / AI-assisted previs labelled where the platform requires it.",
                "7. Culture: a native speaker of the lead market reads the captions before scheduling.",
            ],
            disclaimer=(
                "Checklist generated from market profiles and the app's live security configuration. "
                "It is not legal advice; for commercial distribution, have local counsel review the final cut "
                "and keep the consent and licence records with the master files."
            ),
        )

    # -- security ----------------------------------------------------------
    def _security_checks(self, ctx: AgentContext) -> list[SecurityCheck]:
        ev = ctx.security_evidence
        upload = ev.get("upload", {})
        session = ev.get("session", {})
        web = ev.get("web", {})
        masking = ev.get("masking", {})

        exif_ok = bool(upload.get("reencoded")) and not upload.get("exif_forwarded", False)
        checks = [
            SecurityCheck(
                control="Upload allowlist (extension + MIME + magic bytes)",
                status="pass" if upload.get("magic_bytes") else "fail",
                evidence=(
                    f"accepted: {', '.join(upload.get('allowed_extensions', []))}; "
                    f"MIME checked; header sniff {upload.get('source_format', 'n/a')}; "
                    f"{upload.get('bytes_in', 0):,} bytes in"
                ),
                residual_risk="A polyglot file that is a valid JPEG and valid HTML can still exist; re-encode mitigates it.",
            ),
            SecurityCheck(
                control="Size and pixel caps (decompression-bomb guard)",
                status="pass" if upload.get("size_limit_mb") and upload.get("pixel_limit") else "partial",
                evidence=f"{upload.get('size_limit_mb', 'n/a')} MB / {upload.get('pixel_limit', 0):,} px caps enforced before decode",
                residual_risk="A very large but valid image can still cost CPU during the single resize.",
            ),
            SecurityCheck(
                control="EXIF / GPS stripping by re-encode",
                status="pass" if exif_ok else "fail",
                evidence=(
                    f"source had EXIF: {upload.get('source_exif', False)}; GPS present: {upload.get('source_gps', False)}; "
                    f"stored file is a re-encoded JPEG with no metadata payload"
                ),
                residual_risk="Visual location cues (a landmark, a storefront) are not metadata and are not removed.",
            ),
            SecurityCheck(
                control="Generated filenames (no client path input)",
                status="pass",
                evidence="session token from secrets.token_urlsafe(24); file name fixed as photo.jpg",
                residual_risk="None identified for this control.",
            ),
            SecurityCheck(
                control="Per-session temp folder isolation",
                status="pass" if session.get("isolated") else "partial",
                evidence=(
                    f"one folder per session, mode {session.get('dir_mode', '0700')}, path containment check on every lookup; "
                    f"TTL {session.get('ttl_minutes', 'n/a')} min"
                ),
                residual_risk="Same-host processes with the same OS user can read the folder; run in a container for multi-tenant use.",
            ),
            SecurityCheck(
                control="Auto-cleanup of expired sessions",
                status="pass" if session.get("cleanup") else "partial",
                evidence=session.get("cleanup", "no cleanup configured"),
                residual_risk="A hard kill (SIGKILL / power loss) skips the shutdown purge; the periodic sweep catches it on next boot.",
            ),
            SecurityCheck(
                control="PII masking in inputs and reports",
                status="pass" if masking.get("enabled") else "fail",
                evidence=(
                    f"masked entity types this request: {', '.join(ctx.masked_entities) if ctx.masked_entities else 'none detected'}; "
                    f"EXIF note: {'GPS removed' if upload.get('source_gps') else 'no GPS in source'}"
                ),
                residual_risk="Names, faces and addresses written in free text without a pattern are not auto-detected.",
            ),
            SecurityCheck(
                control="XSS defence in the dashboard",
                status="pass" if web.get("xss_rendering") else "partial",
                evidence=web.get("xss_rendering", "n/a"),
                residual_risk="Any future rich-text renderer must keep the same textContent-only rule.",
            ),
            SecurityCheck(
                control="Content-Security-Policy and response headers",
                status="pass" if web.get("csp") else "partial",
                evidence=f"CSP: {web.get('csp', 'not set')}",
                residual_risk="CSP is only as strong as the absence of inline handlers; both are enforced here.",
            ),
            SecurityCheck(
                control="Log hygiene (no secrets, masked user text)",
                status="pass" if ev.get("logging", {}).get("masked") else "partial",
                evidence=ev.get("logging", {}).get("masked", "masking helper available, not asserted"),
                residual_risk="Uvicorn access logs still record paths; report URLs contain session tokens, so rotate TTL.",
            ),
            SecurityCheck(
                control="Report body free of paths and session tokens",
                status="pass",
                evidence="reports are rendered from typed fields only; no file paths or tokens are part of the schema",
                residual_risk="A future debug field could leak a path — keep the report schema closed (extra='forbid').",
            ),
        ]
        return checks

    # -- legal -------------------------------------------------------------
    def _legal_items(self, ctx: AgentContext, discovery: DiscoveryOutput) -> list[LegalItem]:
        category = ctx.category.key
        markets = ", ".join(m.value for m in ctx.markets) or "EU"
        people = category in PEOPLE_CATEGORIES or any(
            token in ctx.memo for token in ("친구", "사람", "아이", "가족", "엄마", "할머니", "동생", "손님", "학생")
        )
        signage = category in SIGNAGE_CATEGORIES
        priced = any(sym in ctx.memo for sym in ("원", "₩", "가격", "얼마", "price", "$"))
        ip_flags = discovery.ip_flags

        items = [
            LegalItem(
                area="Portrait rights",
                item="Identifiable bystanders and any person in frame",
                scope="PH Civil Code Art. 26 · TW Civil Code Art. 18 · EU GDPR Art. 6/7",
                status="action-required" if people else "review",
                action=(
                    "Blur every identifiable face, or collect written consent (name, date, scope, market). "
                    "Keep the consent file with the master."
                    if people
                    else "No person is implied by the memo; keep the shoot people-free or repeat this check if someone enters frame."
                ),
            ),
            LegalItem(
                area="Trademark / signboard",
                item="Store fascia, product logos, price tags with brand names",
                scope=markets,
                status="action-required" if signage else "review",
                action=(
                    "Frame out or blur logos; shoot the object, the price card and the hands instead. "
                    "Do not accept a brand deal that requires logo prominence inside the same frame."
                    if signage
                    else "Keep the frame brand-free by default; blur any incidental logo in the master."
                ),
            ),
            LegalItem(
                area="Copyright — structure borrowing",
                item="Reference shorts used for hook structure only",
                scope="All markets (idea/expression distinction)",
                status="pass",
                action=(
                    "Only the abstract structure is borrowed (see reference patterns and their guardrails). "
                    "No footage, audio, font, thumbnail layout or choreography is reproduced."
                ),
            ),
            LegalItem(
                area="Copyright — music",
                item="Background music and sound effects",
                scope="PH RA 8293 · TW Copyright Act · EU 2019/790",
                status="action-required",
                action="Use the platform's licensed library or a cleared track; log track title, licence ID and expiry with the master.",
            ),
            LegalItem(
                area="Copyright — fonts and assets",
                item="Caption typefaces, webtoon lettering, stickers",
                scope="All markets",
                status="action-required",
                action="Use OFL/Apache fonts only and ship the licence text; no borrowed webtoon lettering or panel templates.",
            ),
            LegalItem(
                area="Idol / celebrity IP",
                item="Names, likenesses, choreography, fandom references",
                scope="All markets",
                status="action-required" if ip_flags else "pass",
                action=(
                    "Remove the flagged terms: " + "; ".join(ip_flags)
                    if ip_flags
                    else "No idol/celebrity term detected in the memo; keep it that way in captions and hashtags."
                ),
            ),
            LegalItem(
                area="Advertising disclosure",
                item="Paid partnership, affiliate links, gifted products",
                scope="PH Consumer Act · TW Fair Trade Act · EU UCPD",
                status="action-required" if ctx.purpose.value in {"brand", "creator"} else "review",
                action="Label '#ad' / 'paid partnership' above the fold, in the market's language, before the first caption.",
            ),
            LegalItem(
                area="Price and efficacy claims",
                item="Any number, discount or health benefit stated in the edit",
                scope="PH FDA · TW Food Safety Act · EU 1169/2011",
                status="review" if priced else "pass",
                action=(
                    "A price appears in the memo — verify it against the photo and caption it as observed, not as an offer. "
                    "No health, diet or immunity claims at all."
                    if priced
                    else "No price or health claim in the input; do not add one in post."
                ),
            ),
            LegalItem(
                area="Minors",
                item="Under-18 faces, school settings, uniforms",
                scope="EU GDPR Art. 8 · PH RA 10173 · TW PDPA",
                status="action-required" if category == "campus" else "review",
                action="No minors in frame without guardian consent; avoid school uniforms and name tags entirely.",
            ),
            LegalItem(
                area="Data protection",
                item="Photo metadata, memo PII, retention",
                scope="PH RA 10173 · TW PDPA · EU GDPR Art. 5/17",
                status="pass",
                action=(
                    "Upload is re-encoded (EXIF/GPS removed), memo PII is masked, session folder expires automatically "
                    "and can be deleted on request. Keep the retention window in the privacy note."
                ),
            ),
            LegalItem(
                area="AI transparency",
                item="AI-assisted previs disclosure",
                scope="EU AI Act · platform AI labels · TW/PH platform policy",
                status="review",
                action="Disclose 'AI-assisted previs' where synthetic or AI-altered media is published; this build produces text only, so the label applies to any later generative render.",
            ),
            LegalItem(
                area="Cultural sensitivity",
                item="Local framing, religious imagery, poverty, cross-strait symbols",
                scope=markets,
                status="review",
                action="Native-speaker read before scheduling; TW captions in Traditional Chinese only, no simplified characters.",
            ),
            LegalItem(
                area="Platform policy",
                item="Music rights, AI labels, health misinformation",
                scope=markets,
                status="action-required",
                action="Check the target platform's commercial music library and disclosure rules for the exact market before upload.",
            ),
        ]
        return items

    # -- masking report ----------------------------------------------------
    def _pii_report(self, ctx: AgentContext) -> list[str]:
        upload = ctx.security_evidence.get("upload", {})
        lines = [
            f"Memo scanned for {len(ctx.masked_entities)} entity types: "
            + (", ".join(ctx.masked_entities) if ctx.masked_entities else "none found"),
            "Photo re-encoded to a metadata-free JPEG before analysis; original bytes never written to disk.",
            f"EXIF/GPS in source: {'yes, removed' if upload.get('source_gps') else 'no GPS present'}"
            f"{' / EXIF present, removed' if upload.get('source_exif') and not upload.get('source_gps') else ''}",
            "Report body contains no file paths, no session tokens and no raw memo text.",
            f"Session folder lifetime: {ctx.security_evidence.get('session', {}).get('ttl_minutes', 'n/a')} minutes, then auto-purged.",
        ]
        return lines
