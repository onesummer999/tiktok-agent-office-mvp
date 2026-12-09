<div align="center">

# 로컬 → 글로벌 프리비즈

**사진 한 장 + 상황 메모 한 줄 → 촬영 가능한 9:16 콘티, 4컷 웹툰, 수익화 계획, 그리고 PH/TW/EU 컴플라이언스 게이트.**

한국 일상 사진 한 장을 숏폼 팀의 눈으로 읽는 5개 에이전트: 0.3초 훅을 찾고, 러닝타임을 정하고, 컷을 쓰고, 주의를 값으로 매기고, 공개하면 안 되는 것을 공개하지 않게 막습니다.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Multi-Agent](https://img.shields.io/badge/Multi--Agent-5%20sequential-7bf1c0?style=flat-square)](#에이전트-로스터)
[![No Render](https://img.shields.io/badge/No--Render%20%2F%20Low--Token-text--only-8ea6ff?style=flat-square)](#왜-이-프로젝트인가)
[![License](https://img.shields.io/badge/License-MIT-e9eef7?style=flat-square)](LICENSE)

[English](README.md) | **한국어**

<img src="docs/images/dashboard.png" alt="대시보드: 사진 업로드, 메모, 5개 에이전트 리포트" width="100%">

</div>

---

## 왜 이 프로젝트인가?

대부분의 "AI 영상" 도구는 렌더 API를 빌리는 데서 시작합니다. 이 프로젝트는 **이미 가지고 있는 프레임**에서 시작합니다.

| 다른 도구 | 이 프로젝트 |
| --- | --- |
| 공개하기 어려운 영상을 만들어 줌 | **프리비즈**를 만듦: 콘티, 컷 시트, 스크립트, 수익, 법률 게이트 — 전부 텍스트 |
| 프롬프트 → 뻔한 클립 | **사진 측정값 + 메모** → 그 프레임에 붙은 장면 온톨로지 |
| 한 언어, 한 시장 | **필리핀·대만·유럽**에 맞춘 훅 (타글리시, 번체 중국어, 담백한 영어) |
| "바이럴하게" | **0.3초 훅 타임라인**: 시각 자극, 감정 전환, 호기심 트리거, 전환 타이밍 |
| 실행마다 모델 비용 | **결정론적 오프라인 엔진**: 5개 에이전트, 약 4ms, **런당 $0.00** |

편의점 사진 한 장과 메모 한 줄로 실제로 나오는 것:

- **0.3초 온톨로지 분석** — 이 프레임이 문화적으로 무엇이고, 어떤 긴장을 담고, 어떤 보상을 약속하는지.
- **연출 시트** — 서사 밀도로 결정한 러닝타임, 틸트/줌/POV 시프트가 들어간 8컷, 비트에 맞춘 리듬, 컷별 현장음.
- **4컷 웹툰 + 숏폼 스크립트** — 패널 레이아웃, 8단어 이하 대사, 내레이션, 시장별 한 줄.
- **수익과 토큰** — 훅/와우 포인트, OSMU 5종, 수익화 4지점, 실제 실행에서 측정한 토큰 원장.
- **보안·법률 리포트** — 근거와 함께 통과한 11개 통제, PH/TW/EU 13개 법률 항목, 7단계 공개 전 게이트.

Sora도, 유료 API도, 렌더링도 없습니다. "이 촬영을 할 가치가 있는가"를 결정하는 부분만 남겼습니다.

---

## 시스템 아키텍처

```mermaid
flowchart LR
    A["📷 사진 + 📝 상황 메모"] --> B["FastAPI · /api/analyze<br/>확장자 + 매직바이트 검사<br/>EXIF/GPS 제거 · PII 마스킹<br/>세션별 0700 폴더"]
    B --> C1["01 Discovery<br/>0.3초 온톨로지 분석가"]
    C1 --> C2["02 Video<br/>10년 차 틱톡 디렉터"]
    C2 --> C3["03 Writer<br/>30년 차 글로벌 스토리텔러"]
    C3 --> C4["04 Finance<br/>수익·토큰 전략가"]
    C4 --> C5["05 Legal-Security<br/>컴플라이언스·보안 검증관"]
    C5 --> D["9:16 콘티 · 4컷 웹툰<br/>수익화 + 보안 리포트"]
    D --> E1["report.json"]
    D --> E2["report.md"]
    D --> E3["REST / JSON<br/>n8n · MCP · 확장 프로그램"]

    style A fill:#161a24,stroke:#7bf1c0,color:#e9eef7
    style D fill:#161a24,stroke:#8ea6ff,color:#e9eef7
```

<details>
<summary>모듈 구조</summary>

```mermaid
flowchart TB
    subgraph HTTP["src/main.py"]
        R1["GET /"]
        R2["POST /api/analyze"]
        R3["POST /api/analyze/base64"]
        R4["GET /api/report/{id} · /markdown"]
        R5["GET /api/agents · /api/schema/report"]
    end
    subgraph PIPE["src/pipeline.py"]
        P1["순차 러너<br/>타이밍 · 토큰 원장 · 해시 캐시"]
    end
    subgraph AGENTS["src/agents/"]
        A1["discovery.py"]
        A2["video.py"]
        A3["writer.py"]
        A4["finance.py"]
        A5["legal_security.py"]
    end
    subgraph CORE["src/"]
        K["knowledge/<br/>장면 · 패턴 · 시장 · 어휘"]
        S["schemas.py<br/>타입 계약"]
        U["utils/<br/>security · session · imaging · text"]
        M["renderers/markdown.py"]
    end
    R2 --> P1 --> A1 --> A2 --> A3 --> A4 --> A5
    R3 --> P1
    A1 & A2 & A3 & A4 & A5 --> S
    A1 & A2 & A3 --> K
    A4 & A5 --> U
    A5 --> M
```
</details>

**설계 원칙:** 에이전트는 누적된 컨텍스트의 순수 함수입니다. 같은 사진 + 메모 + 시장이면 온톨로지·컷·스크립트가 바이트 단위로 같습니다. temperature도, 드리프트도, 청구서도 없습니다.

---

## 에이전트 로스터

| # | 페르소나 | 핵심 분석 기준 | 산출물 |
| --- | --- | --- | --- |
| 01 | **0.3초 온톨로지 분석가** | 메모 + 사진 신호(광량, 팔레트, 엣지, 구도)로 장면 분류; 문화적 포인트 vs 관광지 클리셰; 긴장 → 보상; 레퍼런스는 **구조만** | 장면 온톨로지 · 레퍼런스 패턴 2개와 가드레일 · 0.3초 훅 타임라인 · 시장별 호기심 키워드 2~3개 · `narrative_load` · 러닝타임 범위 |
| 02 | **10년 차 틱톡 디렉터** | 서사 밀도로 러닝타임 결정; 1컷 = 훅; 컷마다 크기 *또는* 축 하나만 변경; 틸트/줌/POV 시프트 필수; 마지막 프레임은 루프 가능 | 7~9컷 연출 시트(샷, 카메라 무브, 앵글, 행동, 전환, 리듬, 현장음, 자막, 감독 노트) · 장비 · 촬영 체크리스트 |
| 03 | **30년 차 글로벌 스토리텔러** | 4패널: 호기심 → 공감 → 반전 → 보상; 패널당 대사 8단어 이하; 번역이 아닌 집필 | 로그라인 · 스토리 코어 · 4컷 웹툰 · 5비트 타임코드 스크립트 · PH/TW/EU 대사 · 연속성 + 금지 표현 |
| 04 | **수익·토큰 전략가** | 실제 컷 시트에서 훅/와우 포인트 추출; 새 촬영보다 재사용; 추측이 아닌 측정 토큰 | OSMU 5종 · 수익화 4지점과 리스크 · 토큰 절감 5기법 · 토큰 원장 · 우선 실행 3개 |
| 05 | **컴플라이언스·보안 검증관** | 모든 "통과"에는 이번 요청의 근거가 필요; 구조 차용 vs 표현 복제; 시장 법률 + 민감도 | 보안 통제 11개 · PII 리포트 · 법률 13항목(pass / action-required / review) · 시장별 컴플라이언스 · 7단계 공개 전 게이트 |

각 에이전트의 참조 시스템 프롬프트는 [`prompts/`](prompts/)에 있습니다. 동작 감사나 선택적 LLM 어댑터 연결에 쓸 수 있습니다. 배포본 엔진은 모델을 호출하지 않습니다.

---

## 빠른 시작

**1 · 클론**

```bash
git clone https://github.com/onesummer999/local-to-global-previs.git
cd local-to-global-previs
```

**2 · 환경 변수 템플릿 복사**

```bash
cp .env.example .env
```

**3 · 의존성 설치** (Python 3.12+, 가상환경 권장)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**4 · 실행 후 대시보드 열기**

```bash
uvicorn src.main:app --host 127.0.0.1 --port 8787
```

**http://127.0.0.1:8787** 을 열고 사진을 떨어뜨린 뒤 한 줄을 적고 **프리비즈 생성**을 누르세요.

> 처음이라면 [`docs/images/sample-input.jpg`](docs/images/sample-input.jpg)와 아래 메모로 예시를 그대로 재현할 수 있습니다.

---

## 실제 예시

<details>
<summary><strong>입력 — 사진 한 장 + 메모 한 줄 (펼치기)</strong></summary>

| | |
| --- | --- |
| 사진 | [`docs/images/sample-input.jpg`](docs/images/sample-input.jpg) — 1080×1440, 따뜻한 카운터 조명, 김, 컵라면, 삼각김밥, 얼굴 없음, 읽히는 브랜드 없음 |
| 메모 | `퇴근하고 편의점에서 컵라면 끓여 먹는 중. 옆자리 공시생이 삼각김밥 먹고 있음.` |
| 시장 | `PH`, `TW`, `EU` |
| 용도 | `personal` |
| API 호출 | `POST /api/analyze` (멀티파트: `photo`, `memo`, `markets`, `purpose`) |

</details>

<details>
<summary><strong>에이전트 01 · Discovery</strong></summary>

```json
{
  "scene_category": "convenience_store",
  "scene_category_ko": "24시 편의점",
  "category_confidence": 0.86,
  "narrative_load": "medium",
  "suggested_runtime_range": [21, 30],
  "ontology": {
    "core_object": "cup ramen",
    "cultural_point": "The 24-hour convenience store is Korea's open-all-night living room: a single-serving ritual of cup ramen, triangle kimbap and banana milk, eaten standing at a window counter.",
    "tension": "a meal that costs almost nothing but still feels like a ritual",
    "payoff": "a receipt that totals a full meal in pocket change",
    "universal_emotion": "Recognition, not spectacle — the quiet competence of getting through an ordinary day.",
    "localisation_bridge": "Manila runs on 24/7 convenience stores too, but the self-cook ramen station turns a purchase into a tiny performance."
  },
  "reference_patterns": ["Paradox Claim", "Timestamp Tension"],
  "hook_window_sec": 1.5
}
```

오프닝 타임라인 (0.3초 단위):

| t (초) | 시각 자극 | 감정 전환 | 호기심 트리거 | 전환 |
| --- | --- | --- | --- | --- |
| 0.0–0.3 | 화면의 주장이 프레임과 충돌: *'cup ramen' — 그게 저녁 전부라고?* | 회의 → 빠져듦 | 그럴 리가 없는데 | 텍스트 팝과 함께 하드 컷 |
| 0.3–0.6 | 모순을 설명 없이 한 비트 유지 | 빠져듦 → 조바심 | 증명해 봐 | 정지, 움직임 없음 |
| 0.6–0.9 | 물리적 디테일 하나가 주장을 증명: 뚜껑, 개수, 김 | 조바심 → 납득 | 저기 있다 | 스냅 줌 1.4× |
| 0.9–1.2 | 디테일을 주장 옆에 붙여 두고 말로 설명하지 않음 | 납득 → 흥미 | 진짜네 | 디테일에서 컷 |
| 1.2–1.5 | 첫 이미지를 다시 프레이밍: 이제 역설이 명백함 | 흥미 → 공유 | 보내야겠다 | 오프닝 프레임으로 매치 컷 |

</details>

<details>
<summary><strong>에이전트 02 · 연출 시트</strong></summary>

**24초 · 8컷 · 104 BPM · 9:16 · 30fps**

| # | 시간 | 길이 | 샷 | 카메라 무브 | 앵글/구도 | 전환 | 오디오 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.0–1.5 | 1.5초 | 매크로 인서트 | 마이크로 푸시인 1.15× | 중앙, 오브젝트가 화면 70% | 검정에서 2프레임 컷인 | 김 소리 |
| 2 | 1.5–4.4 | 2.9초 | 와이드-미디엄 | 손에서 틸트 업 30° | 대칭, 창문 중앙 | 움직임에 하드 컷 | 뚜껑 딸깍 |
| 3 | 4.4–7.8 | 3.4초 | 인서트 | 슬로우 줌 1.0× → 1.3× | 눈높이 매크로 30cm | 액션에 매치 컷 | 전자레인지 알림 |
| 4 | 7.8–11.6 | 3.8초 | 오버더숄더 | 핸드헬드 드리프트 5cm, 90° | 측면, 손 중앙 | 스피드 램프 1.0→1.6× | 출입문 차임 |
| 5 | 11.6–15.4 | 3.8초 | POV / 손 CU | POV 시프트: 눈높이 → 테이블 높이 | 손에서 30cm | 휩 팬 120° 후 고정 | 김 소리 |
| 6 | 15.4–19.2 | 3.8초 | CU | 슬로우 푸시인 1.1× | 3/4 측면 50cm | 부드러운 하드 컷 | 뚜껑 딸깍 |
| 7 | 19.2–22.1 | 2.9초 | 탑다운 CU | 2보 풀백 + 틸트 다운 | 접시 중앙 | 홀드 후 루프 프레임으로 | 전자레인지 알림 |
| 8 | 22.1–24.0 | 1.9초 | 와이드 | 1컷으로 매치 컷 | 1컷과 동일 | 끊김 없는 루프 | 룸톤 |

</details>

<details>
<summary><strong>에이전트 03 · 4컷 웹툰 &amp; 스크립트</strong></summary>

**로그라인** — 한 사람이 24시 편의점에서 컵라면을 작은 의식으로 만든다. 이야기는 사물이 아니라, 평범한 하루를 잘 견뎌내는 조용한 능숙함에 대한 것이다.

| 패널 | 레이아웃 | 대사 | 자막(EN) | 사운드 |
| --- | --- | --- | --- | --- |
| 1 | 전폭 3:4, 8% 거터 | *Ano 'yan?* | 24-hour convenience store — evening. | 김 소리 |
| 2 | 2단 분할 (40/60) | *Ang galing!* | Step one: cup ramen. | 뚜껑 딸깍 |
| 3 | 와이드 레터박스 + 캡션 밴드 | *Sulit!* | Then the part nobody films: a meal that costs almost nothing but still feels like a ritual. | 전자레인지 알림 |
| 4 | 풀블리드 마지막 패널 | *Sana all.* | a receipt that totals a full meal in pocket change | 출입문 차임 |

숏폼 스크립트의 시장별 한 줄:

| 비트 | PH | TW | EU |
| --- | --- | --- | --- |
| hook | Ano 'yan? | 這是什麼？ | Wait — what is that? |
| build | Ang galing! | 太扯了吧 | This is not what I expected. |
| turn | Sulit! | 也太便宜 | €2 for all of this? |
| payoff | Ang sarap! | 看起來超好吃 | That looks unreal. |
| loop | Tara, try natin. | 下次一起去 | Save this for Seoul. |

</details>

<details>
<summary><strong>에이전트 04 · 수익 &amp; 토큰</strong></summary>

| 항목 | 값 |
| --- | --- |
| 훅 포인트 | `0.00–1.5초 · 매크로 인서트, 마이크로 푸시인 1.15× · 트리거: "그럴 리가 없는데"` |
| 와우 포인트 | `19.2초 · 완성된 상태 — 비트 후 2.9초 홀드` |
| OSMU | 숏츠/틱톡 9:16 · IG 카드뉴스 4장 · 4컷 웹툰 1080×4320 · 스레드 5연속 · PH 여행 가이드 |
| 측정 입력 토큰 | 5,860 |
| 측정 출력 토큰 | 5,236 |
| 재전송하지 않은 컨텍스트 | 단순 전달 대비 37,138자 |
| 실제 비용 | **$0.0000** (오프라인 엔진) |
| 호스팅 모델 환산 | 100만 토큰 $0.15·$0.60 기준 **런당 약 $0.0040** |

</details>

<details>
<summary><strong>에이전트 05 · 보안 &amp; 법률</strong></summary>

| 보안 통제 | 상태 |
| --- | --- |
| 확장자 + MIME + 매직바이트 허용목록 | pass |
| 용량·픽셀 상한 (압축 폭탄 방지) | pass |
| 재인코딩으로 EXIF/GPS 제거 | pass |
| 생성 파일명 (클라이언트 경로 미사용) | pass |
| 세션별 임시 폴더 격리 (0700) | pass |
| 만료 세션 자동 정리 | pass |
| 입력·리포트 PII 마스킹 | pass |
| 대시보드 XSS 방어 | pass |
| CSP + 보안 헤더 | pass |
| 로그 위생 | pass |
| 리포트에 경로·세션 토큰 없음 | pass |

법률: **필수 조치 4건**(간판/상표, 음악, 폰트, 플랫폼 정책), **사람 검토 5건**(초상권, 광고 표시, 미성년자, AI 고지, 문화 민감도), **통과 4건**(구조 차용, 아이돌 IP, 가격·효능 주장, 데이터 보호).

> 이 체크리스트는 시장 프로필과 앱의 실제 보안 설정에서 생성됩니다. 법률 자문이 아닙니다.

</details>

---

## 프로젝트 구조

```text
local-to-global-previs/
├── src/
│   ├── main.py                 FastAPI 앱, 대시보드, 업로드·리포트 엔드포인트
│   ├── pipeline.py             순차 러너, 타이밍, 토큰 원장, 해시 캐시
│   ├── schemas.py              Pydantic 계약 (JSON Schema로도 제공)
│   ├── config.py               환경변수 설정
│   ├── agents/
│   │   ├── base.py             AgentContext / Agent 인터페이스
│   │   ├── discovery.py        0.3초 온톨로지 분석가
│   │   ├── video.py            10년 차 틱톡 디렉터
│   │   ├── writer.py           30년 차 글로벌 스토리텔러
│   │   ├── finance.py          수익·토큰 전략가
│   │   └── legal_security.py   컴플라이언스·보안 검증관
│   ├── knowledge/              한국 장면 15종 · 바이럴 구조 8종 · 시장 3개 · 어휘
│   ├── utils/                  security, session, imaging, text
│   └── renderers/markdown.py   리포트 내보내기
├── prompts/                    참조 시스템 프롬프트 5종
├── templates/ static/          대시보드 (autoescape + textContent 렌더링 + CSP)
├── docs/
│   ├── ARCHITECTURE.md  API.md
│   └── images/                architecture.png · social-preview.png · dashboard.png · sample-input.jpg
├── tests/                      pytest 51개 (API, 에이전트, 보안)
├── scripts/                    이미지 생성기 (Pillow만 사용)
├── requirements.txt  requirements-dev.txt  pyproject.toml
├── .env.example  .gitignore  LICENSE  CONTRIBUTING.md
├── README.md  README_KR.md
```

---

## 30초 API

```bash
# 멀티파트
curl -X POST http://127.0.0.1:8787/api/analyze \
  -F "photo=@my_photo.jpg" \
  -F "memo=퇴근하고 편의점에서 라면 먹는 중" \
  -F "markets=PH,TW,EU" \
  -F "purpose=personal"

# JSON / base64 (n8n, MCP, 크롬 확장)
curl -X POST http://127.0.0.1:8787/api/analyze/base64 \
  -H "Content-Type: application/json" \
  -d '{"image_base64":"...","filename":"photo.jpg","memo":"...","markets":["PH","TW"]}'
```

| 엔드포인트 | 용도 |
| --- | --- |
| `POST /api/analyze` | 사진 + 메모 → 전체 리포트 (JSON + Markdown 인라인) |
| `POST /api/analyze/base64` | 동일, base64 이미지를 담은 JSON 본문 |
| `GET /api/report/{id}` | 리포트 JSON (`?download=1`) |
| `GET /api/report/{id}/markdown` | Markdown 리포트 (`?download=1`) |
| `GET /api/preview/{id}` | 정제된 미리보기 JPEG |
| `DELETE /api/session/{id}` | 세션과 파일 즉시 삭제 |
| `GET /api/agents` | 에이전트 매니페스트 (id, 페르소나, 단계) |
| `GET /api/schema/report` | 리포트 JSON Schema |
| `GET /api/health` | 상태, 제한값, 개인정보 설정 |

전체 레퍼런스: [`docs/API.md`](docs/API.md).

---

## 보안·개인정보

| 계층 | 처리 |
| --- | --- |
| 업로드 | `.jpg/.jpeg/.png/.webp` + MIME 허용목록 + 매직바이트 확인; 디코딩 전 용량 상한; 24MP 픽셀 상한 |
| 메타데이터 | 모든 업로드를 재인코딩 → EXIF·GPS·내장 페이로드가 디스크나 에이전트에 닿지 않음 |
| 파일 | 생성 파일명만 사용; 세션당 `0700` 폴더; 조회마다 경로 포함 관계 검사 |
| 생명주기 | TTL 30분 + 주기적 스윕 + 종료 시 전체 삭제 + `DELETE /api/session/{id}` |
| 텍스트 | 전화·이메일·주민번호·카드·주소·계좌 패턴을 에이전트 투입 전 마스킹 |
| 웹 | Jinja2 autoescape, `textContent` 전용 렌더링, 인라인 핸들러 없음, 엄격한 CSP, `nosniff`, `DENY`, `no-referrer` |
| 리포트 | 파일 경로·세션 토큰·원본 메모 없음 — 스키마는 닫혀 있음(`extra="forbid"`) |
| 네트워크 | `127.0.0.1` 바인딩; 외부 호출·텔레메트리·모델 제공자 없음 |

잔여 위험은 숨기지 않고 매 리포트의 `residual_risk` 열에 적습니다.

---

## 테스트

```bash
pip install -r requirements-dev.txt
pytest -q
```

51개 테스트가 다룹니다: 업로드 허용목록/확장자 불일치/용량 초과/작은 이미지/픽셀 상한, EXIF 제거, PII 마스킹, IP 단어 경계, 세션 격리·만료·경로 탈출, 모든 엔드포인트, JSON·Markdown 생성, 컷 합계 = 러닝타임, 4패널, 결정론적 재실행, 캐시 히트, 법률·보안 상태 로직.

pytest 없이 라이브 스모크 테스트 (빈 포트로 uvicorn을 띄우고 25개 검사를 한 뒤 종료):

```bash
python scripts/smoke_test.py
```

수동으로 하려면:

```bash
uvicorn src.main:app --host 127.0.0.1 --port 8787 &
sleep 2
curl -s -X POST http://127.0.0.1:8787/api/analyze \
  -F "photo=@docs/images/sample-input.jpg" \
  -F "memo=퇴근하고 편의점에서 라면 먹는 중" | head -c 400
kill %1
```

---

## 설정

모두 선택 사항이고 기본값으로 동작합니다. [`.env.example`](.env.example) 참고.

| 변수 | 기본값 | 의미 |
| --- | --- | --- |
| `PREVIS_HOST` / `PREVIS_PORT` | `127.0.0.1` / `8787` | 바인딩 주소 |
| `PREVIS_UPLOAD_MAX_MB` | `8` | 사진 용량 상한 |
| `PREVIS_IMAGE_MAX_PIXELS` | `24000000` | 압축 폭탄 방지 |
| `PREVIS_SESSION_TTL_MINUTES` | `30` | 임시 폴더 수명 |
| `PREVIS_CLEANUP_INTERVAL_SECONDS` | `300` | 정리 주기 |
| `PREVIS_DATA_DIR` | `data` | 세션 루트 (git 제외) |
| `PREVIS_MASK_PII` / `PREVIS_STRIP_EXIF` | `true` | 개인정보 스위치 |
| `PREVIS_ALLOWED_ORIGINS` | 비어 있음 | 확장·n8n UI용 CORS |

---

## 로드맵

- [x] 타입 계약을 가진 5개 순차 에이전트
- [x] XSS 안전 렌더링과 업로드 제한이 있는 웹 대시보드
- [x] JSON + Markdown 리포트 내보내기
- [x] PH / TW / EU 로컬라이제이션과 컴플라이언스 프로필
- [x] 세션 격리, TTL 정리, EXIF 제거, PII 마스킹
- [x] 결정론적 엔진 + 입력 해시 캐시 (런당 $0)
- [x] 51개 테스트와 JSON Schema 엔드포인트
- [ ] n8n 커스텀 노드: "Previs" 트리거 + CS 답변 자동화
- [ ] 크롬 확장: 사진 우클릭 → 원클릭 전송
- [ ] MCP 서버 래퍼로 `analyze` 도구 노출
- [ ] 같은 `Agent` 인터페이스 뒤의 선택적 LLM 어댑터 (자가 호스팅 전용)
- [ ] 웹툰 패널 레이아웃 내보내기 (SVG/PSD 친화)
- [ ] 다중 사진 세션 (한 순간이 아니라 하루)
- [ ] 한국어/영어 UI 토글

---

## 한계와 원칙

- 산출물은 **프리비즈**이지 완성 영상이 아닙니다. 아무것도 렌더링하지 않습니다.
- 사진 분석은 의도적으로 집계값만 씁니다: 얼굴 검출, 신원 추론, OCR 없음.
- 아이돌·연예인 IP는 정책적으로 배제하며, 발견되면 소재가 아니라 제거 플래그로 처리합니다.
- 수익 밴드는 신규 계정 기준 기획 추정치입니다. 견적도, 보장도 아닙니다.
- 법률 체크리스트는 체크리스트입니다. 상업적 배포 전에는 현지 변호사의 최종 검토를 받으세요.

---

## 기여

이슈와 PR을 환영합니다 — [`CONTRIBUTING.md`](CONTRIBUTING.md) 참고. 저장소 소셜 미리보기는 **Settings → Social preview**에서 [`docs/images/social-preview.png`](docs/images/social-preview.png)를 업로드하세요.

## 라이선스

MIT — [`LICENSE`](LICENSE) 참고.

<div align="center"><sub>먼저 찍고, 끝까지 렌더링하지 않는 사람들을 위해.</sub></div>
