"""Agent-level tests: classification, determinism, shape of every deliverable."""

from __future__ import annotations

import pytest

from src.agents.discovery import classify
from src.config import PROJECT_ROOT, get_settings
from src.pipeline import Pipeline
from src.schemas import Market, PhotoSignals, Purpose
from src.utils.imaging import analyze_photo
from src.utils.security import validate_upload

from tests.conftest import MEMO, SAMPLE_PHOTO


@pytest.fixture(scope="module")
def photo_signals() -> PhotoSignals:
    settings = get_settings()
    validated = validate_upload("sample.jpg", "image/jpeg", SAMPLE_PHOTO.read_bytes(), settings)
    metrics = analyze_photo(validated.image)
    return PhotoSignals(
        **metrics,
        source_format=validated.source_format,
        exif_present=validated.exif_present,
        gps_stripped=True,
        bytes_in=validated.bytes_in,
        sha256_12=validated.sha256_12,
    )


@pytest.fixture(scope="module")
def report(photo_signals):
    settings = get_settings()
    result = Pipeline(settings, cache_size=0).run(
        photo=photo_signals,
        memo=MEMO,
        markets=[Market.PH, Market.TW, Market.EU],
        purpose=Purpose.PERSONAL,
        security_evidence={
            "upload": {
                "allowed_extensions": [".jpg", ".jpeg", ".png", ".webp"],
                "magic_bytes": True,
                "source_format": "JPEG",
                "bytes_in": 1234,
                "size_limit_mb": 8,
                "pixel_limit": 24_000_000,
                "reencoded": True,
                "exif_forwarded": False,
                "source_exif": False,
                "source_gps": False,
            },
            "session": {
                "isolated": True,
                "dir_mode": "0700",
                "ttl_minutes": 30,
                "cleanup": "periodic sweep + shutdown purge",
            },
            "masking": {"enabled": True},
            "web": {"xss_rendering": "textContent only", "csp": "default-src 'self'"},
            "logging": {"masked": "yes"},
        },
    )
    return result.report


# --------------------------------------------------------------------------- #
# classification
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "memo,expected",
    [
        ("한강에서 치킨 먹으면서 돗자리 펴고 야경 봄", "hanriver_park"),
        ("지하철 2호선 만원 출퇴근, 손잡이 잡고 서 있음", "transit"),
        ("전통시장에서 어머니랑 반찬 사고 국수 먹음", "traditional_market"),
        ("코인노래방에서 혼자 두 시간 불렀다", "karaoke_pcbang"),
        ("원룸에서 빨래 건조대에 옷 널고 라면 끓임", "apartment_life"),
    ],
)
def test_classification_picks_the_right_scene(memo, expected):
    category, confidence, scores = classify(memo)
    assert category.key == expected
    assert confidence >= 0.5
    assert scores[expected] > 0


def test_classification_falls_back_gracefully():
    category, confidence, scores = classify("그냥 아무 생각 없이 멍하니 있음")
    assert category.key == "everyday_detail"
    assert scores == {}
    assert confidence <= 0.5


# --------------------------------------------------------------------------- #
# pipeline output shape
# --------------------------------------------------------------------------- #
def test_pipeline_runs_five_agents_in_order(report):
    agents = [run.agent for run in report.meta.runs]
    assert agents == ["discovery", "video", "writer", "finance", "legal_security"]
    assert all(run.duration_ms >= 0 for run in report.meta.runs)
    assert report.meta.llm_cost_usd == 0.0


def test_hook_timeline_is_contiguous_03s_slices(report):
    beats = report.discovery.hook_timeline
    assert len(beats) in {4, 5}
    for index, beat in enumerate(beats):
        assert beat.t_start == pytest.approx(index * 0.3, abs=1e-6)
        assert beat.t_end == pytest.approx((index + 1) * 0.3, abs=1e-6)
        assert beat.visual_stimulus and beat.curiosity_trigger
    assert report.discovery.hook_window_sec == pytest.approx(len(beats) * 0.3)


def test_cuts_sum_to_runtime_and_start_at_zero(report):
    cuts = report.video.cuts
    assert cuts[0].t_start == 0.0
    assert cuts[-1].t_end == pytest.approx(report.video.total_runtime_sec, abs=0.05)
    assert round(sum(c.duration_sec for c in cuts), 1) == report.video.total_runtime_sec
    assert cuts[0].duration_sec == pytest.approx(report.discovery.hook_window_sec, abs=0.05)
    for previous, current in zip(cuts, cuts[1:]):
        assert current.t_start == pytest.approx(previous.t_end, abs=0.05)
    assert report.video.total_runtime_sec in {15, 18, 21, 24, 30, 33}


def test_directing_sheet_uses_required_camera_vocabulary(report):
    moves = " ".join(c.camera_move for c in report.video.cuts).lower()
    assert "tilt" in moves
    assert "zoom" in moves
    assert "pov shift" in moves


def test_writer_produces_four_panels_and_localised_lines(report):
    panels = report.writer.webtoon_panels
    assert [p.panel_index for p in panels] == [1, 2, 3, 4]
    assert all(p.visual_description and p.subtitle_en for p in panels)
    beats = report.writer.shortform_script
    assert [b.beat for b in beats] == ["hook", "build", "turn", "payoff", "loop"]
    for beat in beats:
        assert set(beat.localized_lines) == {"PH", "TW", "EU"}
        assert all(beat.localized_lines.values())
    assert set(report.writer.localisation_notes) == {"PH", "TW", "EU"}


def test_finance_reports_real_token_numbers(report):
    ledger = report.finance.token_ledger
    assert ledger["measured_input_tokens"] > 0
    assert ledger["measured_output_tokens"] > 0
    assert ledger["actual_cost_usd"] == 0.0
    assert ledger["hypothetical_cost_usd"] > 0
    assert len(report.finance.osmu) >= 5
    assert len(report.finance.monetization) == 4
    assert len(report.finance.token_strategy) >= 4


def test_legal_security_checks_have_evidence(report):
    checks = report.legal_security.security_checks
    assert len(checks) >= 10
    assert all(check.evidence for check in checks)
    assert all(check.status in {"pass", "partial", "fail"} for check in checks)
    assert report.legal_security.pre_publish_gate
    assert "not legal advice" in report.legal_security.disclaimer


def test_markdown_contains_every_section(report):
    from src.renderers.markdown import render_markdown

    markdown = render_markdown(report)
    for heading in (
        "# Previs Report",
        "## 1. Discovery",
        "## 2. Directing sheet",
        "## 3. 4-cut webtoon",
        "## 4. Revenue & token strategy",
        "## 5. Compliance & security audit",
    ):
        assert heading in markdown
    assert "| --- |" in markdown  # tables render
    assert str(PROJECT_ROOT) not in markdown


# --------------------------------------------------------------------------- #
# policy behaviour
# --------------------------------------------------------------------------- #
def test_idol_ip_is_flagged_and_excluded(photo_signals):
    result = Pipeline(get_settings(), cache_size=0).run(
        photo=photo_signals,
        memo="편의점에서 BTS 노래 들으면서 라면 먹는 중",
        markets=[Market.PH],
        purpose=Purpose.PERSONAL,
    )
    assert result.report.discovery.ip_flags
    assert "bts" in result.report.discovery.ip_flags[0].lower()
    item = next(i for i in result.report.legal_security.legal_checklist if i.area == "Idol / celebrity IP")
    assert item.status == "action-required"


def test_brand_purpose_requires_ad_disclosure(photo_signals):
    result = Pipeline(get_settings(), cache_size=0).run(
        photo=photo_signals,
        memo=MEMO,
        markets=[Market.EU],
        purpose=Purpose.BRAND,
    )
    item = next(i for i in result.report.legal_security.legal_checklist if i.area == "Advertising disclosure")
    assert item.status == "action-required"


def test_same_input_is_deterministic(photo_signals):
    settings = get_settings()
    first = Pipeline(settings, cache_size=0).run(
        photo=photo_signals,
        memo=MEMO,
        markets=[Market.PH, Market.TW, Market.EU],
        purpose=Purpose.PERSONAL,
    ).report
    second = Pipeline(settings, cache_size=0).run(
        photo=photo_signals,
        memo=MEMO,
        markets=[Market.PH, Market.TW, Market.EU],
        purpose=Purpose.PERSONAL,
    ).report
    assert first.discovery.ontology == second.discovery.ontology
    assert first.video.cuts == second.video.cuts
    assert first.writer.webtoon_panels == second.writer.webtoon_panels
    assert first.meta.report_id != second.meta.report_id


def test_cache_marks_repeat_runs(photo_signals):
    pipeline = Pipeline(get_settings(), cache_size=4)
    kwargs = dict(
        photo=photo_signals,
        memo=MEMO + " 캐시",
        markets=[Market.PH],
        purpose=Purpose.PERSONAL,
    )
    first = pipeline.run(**kwargs).report
    second = pipeline.run(**kwargs).report
    assert first.meta.cache_hit is False
    assert second.meta.cache_hit is True
    assert second.discovery.ontology.core_object == first.discovery.ontology.core_object
