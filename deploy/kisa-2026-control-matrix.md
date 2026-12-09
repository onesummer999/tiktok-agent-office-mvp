# KISA 2026 공개 운영 보안 통제 매핑

기준일: 2026-12-08

참고 기준:

- KISA 「주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드」(2025-12-24 공개)
- 개인정보보호위원회 「개인정보의 안전성 확보조치 기준 안내서」(2024.10.)
- OCI Compute·Networking·Bastion·Cloud Guard 공식 보안 권고

이 문서는 자체 점검표이며 정부 인증, ISMS 인증, 법률 자문 또는 완전한 적합성 보증이 아니다.

| 영역 | 통제 | 구현·증적 | 상태 |
|---|---|---|---|
| 자산·범위 | 공개 웹 루트를 `output/`으로 한정 | README, GitHub Actions 허용목록 | 구현 |
| 비밀관리 | 키·환경변수·개인 입력 커밋 차단 | `.gitignore`, Actions 금지파일·비밀패턴 검사 | 구현 |
| 데이터 최소화 | 주소·원문 URL·음성 파일명·해시를 공개 HTML에서 제거 | `run_mvp.ps1`, 공개 HTML 검사 | 구현 |
| 입력보호 | JSON 2MB, 이미지 MIME·25MB·20개 제한, SVG 차단 | `app.js`, `run_mvp.ps1` | 구현 |
| XSS 방어 | `textContent` 사용, 위험 DOM API와 외부 실행 차단 | `app.js`, Actions 정적검사 | 구현 |
| 외부전송 | 브라우저 `connect-src 'none'`, 폼·워커·프레임 차단 | CSP 메타·응답 헤더 | 구현 |
| 웹서버 | 버전·목록 노출 차단, GET/HEAD만 허용, 민감 확장자 차단 | Nginx 설정, `nginx -t` | 배포 시 검증 |
| TLS | TLS 1.2/1.3, 인증서 자동갱신, 초기 HSTS 1일 | Nginx·ACME 설정 | 배포 시 검증 |
| Host 보호 | 알 수 없는 HTTP Host와 TLS handshake 거부 | Nginx default server | 구현 |
| 과부하 완화 | IP별 요청·동시연결 제한, 짧은 timeout | Nginx 설정 | 구현 |
| 네트워크 | NSG 80/443만 공개, 22 전체 공개 금지 | OCI NSG 화면·VCN Flow Logs | 수동 증적 |
| 관리자 접근 | OCI Bastion 또는 관리자 /32, 키 인증만 사용 | Bastion 세션·SSH 설정 | 배포 시 검증 |
| OS 계정 | root·비밀번호 로그인 금지, 최소 권한 배포 계정 | SSH 설정 예시 | 배포 시 검증 |
| 패치 | OS·Nginx 자동 보안 업데이트 | OS Management/업데이트 로그 | 수동 증적 |
| 모니터링 | Cloud Guard·Vulnerability Scanning·VCN Flow Logs | OCI 콘솔 결과 | 수동 증적 |
| 로그 | 접근 제한, 회전·압축, 목적에 맞는 최소 보존 | logrotate 예시 | 배포 시 검증 |
| 무결성 | 공개 파일 허용목록·symlink 금지·쓰기권한 차단 | Actions, 호스트 검증 스크립트 | 구현 |
| 법적 검수 | 콘텐츠 변경·불신 JSON 반입 시 확인 초기화 | `app.js` | 구현 |
| 사고대응 | 키 폐기·격리·로그 보존·신고 판단 절차 | `SECURITY.md` | 문서화 |
| 변경관리 | PR 보안검사 후 main 병합 | GitHub Actions, PR 기록 | 구현 |
| 브랜치 보호 | main에 보안검사 필수·직접 push 제한 | GitHub Ruleset | 수동 설정 필요 |

## 공개 전 증적 묶음

다음 자료를 날짜별로 보관한다.

1. GitHub `Security checks` 성공 URL과 커밋 SHA
2. OCI NSG 인바운드 규칙 화면
3. OCI Bastion 설정과 허용 CIDR
4. `nginx -t` 결과
5. `deploy/verify-oracle-host.sh <domain>` 결과
6. Cloud Guard·Vulnerability Scanning 미해결 High/Critical 목록
7. 인증서 만료일과 자동갱신 테스트 결과
8. OS 업데이트 및 재부팅 기록
9. 로그 접근권한·회전 설정 확인 결과
10. 장애·침해사고 발생 시 조치 기록

## 주기

- 배포마다: GitHub 검사, 공개파일·헤더·TLS 검증
- 월 1회: 패치, Cloud Guard, 취약점 스캔, 계정·키 확인
- 분기 1회: NSG·IAM·Bastion·로그 보존정책 검토
- 사고·중대 변경 후: 즉시 전체 재점검
