# Creator Studio · TikTok Agent Office MVP

다섯 팀장을 선택해 과장 인원을 0–10명으로 조절하는 브라우저 전용 정적 대시보드입니다. 사진·메모·명령은 서버로 전송하지 않으며 현재 탭의 메모리에서만 처리됩니다.

## 공개 안전 구조

- 인터넷에 배포되는 것은 `output/`의 정적 파일뿐입니다.
- `run_mvp.ps1`은 실제 기획, 촬영 장소, 원문 URL, 음성 파일명·해시를 `data/mvp_data.json`에만 저장하고 공개 HTML에는 넣지 않습니다.
- CSP는 외부 연결, 외부 스크립트, 프레임, 폼 전송, 워커를 차단합니다.
- 화면 출력은 `textContent` 기반이며 `innerHTML`, `eval`, `fetch`, XHR, WebSocket을 사용하지 않습니다.
- 사진 미리보기는 허용 이미지 파일을 브라우저 메모리의 Blob URL로만 표시합니다.
- 세션 JSON을 불러오면 법적 확인 상태는 신뢰하지 않고 항상 초기화합니다.
- 법적 게이트는 브라우저 자기확인일 뿐 서버 서명·법률 판정·무결성 증거가 아닙니다.

## 로컬 실행

1. 비공개 입력은 `input/`에 둡니다.
2. `input/generated_post.json`을 준비합니다.
3. 공개 안전 출력과 비공개 내부 데이터를 갱신합니다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_mvp.ps1
```

4. 로컬 전용 서버로 확인합니다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\serve_local.ps1
```

## Oracle 공개 배포

아직 Oracle VM을 만들기 전이라면 [Oracle 공개 배포 보안 가이드](deploy/oracle-vm-public-security.md)를 먼저 따릅니다. 도메인과 HTTPS가 준비되기 전에는 사이트를 공개하지 않습니다.

Nginx 예시는 `deploy/nginx-hardened.conf.example`이며 다음을 전제로 합니다.

- OCI NSG 인바운드: 80/443만 공개
- 22번 SSH: 인터넷 전체 공개 금지, OCI Bastion 또는 관리자 단일 IP만 허용
- 웹 루트: `/var/www/creator-agent-office`에 `output/`의 허용 파일만 배치
- TLS 1.2/1.3, 초기 HSTS 1일, 요청 속도·동시 연결 제한
- Cloud Guard, Vulnerability Scanning, OS 자동 보안 업데이트 활성화

## 공개 전 필수 확인

- GitHub Actions의 `Security checks` 통과
- `output/index.html`에 촬영 주소·음성 해시·원문 URL이 없는지 확인
- 기본 Nginx 사이트 제거, 실제 도메인과 인증서 경로 적용
- Oracle NSG와 OS 방화벽에서 22번 전체 공개 금지
- TLS와 보안 헤더 외부 점검
- GitHub 저장소 공개 전 커밋 이력의 비밀값 검사

상세 보안 정책은 [SECURITY.md](SECURITY.md), 정부 가이드 통제 매핑과 운영 증적은 [KISA 2026 통제 매핑표](deploy/kisa-2026-control-matrix.md)를 참고하세요.

> 이 구성은 KISA·개인정보보호위원회 가이드를 참고한 자체 점검 기준이며, 정부 인증·ISMS 인증 또는 법적 적합성 보증이 아닙니다.
