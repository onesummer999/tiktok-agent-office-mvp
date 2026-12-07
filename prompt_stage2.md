# Creator Studio · TikTok Agent Office MVP — Stage 2 Prompt (JSON 변환 전용)

> **사용 방법**: 1단계(`prompt_stage1.md`) 대화가 완료된 같은 GPT 채팅창에 아래 프롬프트를 그대로 입력하세요.
> 출력된 **순수 JSON 블록만 복사**해 `input/generated_post.json`으로 저장한 뒤 `run_mvp.ps1`을 실행하세요.

---

## 아래 프롬프트를 복사해서 GPT에 입력하세요

```text
방금 1단계에서 확정한 기획 초안을 'Creator Studio TikTok Agent Office MVP' 대시보드가 읽을 수 있는 단일 JSON 객체로 변환하세요.

[엄격한 출력 규칙]
1. 설명 문장, 인사말, 주석 없이 오직 유효한 JSON 코드 블록 1개만 출력하세요.
2. UTF-8 기준 표준 JSON 문법만 사용하세요(후행 쉼표 금지, 큰따옴표 필수).
3. 발신자가 제공하지 않은 특정 지역명·상호를 임의로 넣지 말고 shooting_address에 발신자가 직접 제공한 촬영 주소/장소만 기록하세요.
4. 실제 영상 렌더링, 자동 게시, 실시간 수집, AI 음성 복제 기능은 포함하지 마세요.
5. 법적 게이트(legal_gate_notes)는 자동 판정이 아니라 '사람이 확인해야 할 체크 포인트'만 작성하세요.
6. 아래 스키마의 모든 키를 유지하세요.

[필수 JSON 스키마]
{
  "schema_version": "1.2",
  "project_title": "콘텐츠 프로젝트 제목",
  "shooting_address": "보내는 사람이 직접 입력한 촬영 주소 또는 촬영 장소 (상세 개인정보 제외)",
  "created_at": "YYYY-MM-DD HH:MM",
  "target_platform": "TikTok (9:16)",
  "estimated_duration_sec": 24,
  "concept_summary": "한 줄 핵심 기획 의도",
  "target_audience": "예상 시청자 설명",
  "reference_analysis": {
    "source_url": "참고 틱톡 URL 또는 '스크린샷 기반 입력'",
    "source_attribution": "원출처/본인 직접 촬영/권리 메모",
    "hook_pattern": "0~3초 후킹 구조 분석",
    "retention_pattern": "중반 리텐션 및 컷 리듬 분석",
    "cta_pattern": "결말 및 행동 유도 분석",
    "creator_angle": "촬영자 관점 차별화 포인트"
  },
  "ontology_graph": {
    "core_theme": "핵심 주제 노드",
    "nodes": [
      { "id": "place", "label": "촬영 공간 노드", "items": ["본인 촬영 장소 1", "본인 촬영 장소 2"] },
      { "id": "emotion", "label": "정서·톤 노드", "items": ["담백함", "일상 기록"] },
      { "id": "action", "label": "시청자 행동 노드", "items": ["저장", "댓글 소통"] }
    ]
  },
  "signals": [
    {
      "source": "발신자 입력 URL/스크린샷",
      "signal_type": "후킹 구조",
      "note": "관찰된 구조 특징 (크롤링 아님)"
    }
  ],
  "finance_memo": {
    "goal": "콘텐츠 목표",
    "conversion_note": "전환·확장 메모",
    "token_mode": "절약"
  },
  "caption_draft": "틱톡 본문 캡션 초안",
  "hashtags": ["#일상기록", "#직접촬영", "#숏폼기획"],
  "team_briefs": {
    "discover": {
      "recommended_managers": 3,
      "focus": "디스커버 팀장 핵심 지시",
      "checklist": ["체크항목 1", "체크항목 2"]
    },
    "writer": {
      "recommended_managers": 2,
      "focus": "라이터 팀장 핵심 지시",
      "checklist": ["체크항목 1", "체크항목 2"]
    },
    "video": {
      "recommended_managers": 4,
      "focus": "영상 팀장 핵심 지시 (실제 렌더링 제외, 장면·모션·자막·음성 계획만)",
      "checklist": ["체크항목 1", "체크항목 2"]
    },
    "finance": {
      "recommended_managers": 1,
      "focus": "재무 본부장 핵심 지시",
      "checklist": ["체크항목 1", "체크항목 2"]
    },
    "legal": {
      "recommended_managers": 2,
      "focus": "법률 RAG 본부장 핵심 지시",
      "checklist": ["체크항목 1", "체크항목 2"]
    }
  },
  "scenes": [
    {
      "scene_no": 1,
      "time_range": "0.0s–3.0s",
      "photo_slot": "사용할 사진 파일명 또는 설명",
      "motion_plan": "느린 줌인 (100% -> 108%), 컷 전환 방식",
      "subtitle": "화면에 띄울 짧은 자막",
      "voice_script": "실제 녹음할 나레이션 대사",
      "voice_direction": "톤/속도/강조 가이드",
      "voice_file_ref": "input/voice/ 내 매칭할 녹음 파일명(없으면 빈 문자열)"
    }
  ],
  "legal_gate_notes": {
    "copyright_source": "사람이 확인할 저작권·원출처 메모",
    "portrait_privacy": "사람이 확인할 초상권·얼굴·차량번호·상세주소 개인정보 메모",
    "ad_sponsorship": "사람이 확인할 광고·협찬·유료제휴 표시 메모",
    "ai_disclosure": "사람이 확인할 AI 생성/합성 요소 표시 메모",
    "trademark_location": "사람이 확인할 상표·로고 및 발신자 입력 촬영 주소의 촬영 규정 메모"
  }
}
```
