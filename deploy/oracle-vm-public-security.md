# Oracle Compute 공개 배포 보안 기준

이 문서는 Creator Studio 정적 사이트를 Oracle Cloud Infrastructure(OCI)에 공개할 때의 최소 기준입니다. 실제 배포 전 모든 항목을 충족해야 합니다. 정부 가이드 항목별 적용 상태와 증적은 [KISA 2026 통제 매핑표](kisa-2026-control-matrix.md)에서 관리합니다.

## 1. 권장 구조

```text
인터넷
  └─ 80/443
      └─ OCI NSG
          └─ Nginx 정적 웹 VM
              └─ /var/www/creator-agent-office (output/만)

관리자
  └─ OCI Bastion의 시간 제한 SSH
      └─ VM private IP:22
```

- 애플리케이션은 정적 파일만 제공하며 DB·API·업로드 서버를 두지 않습니다.
- SSH 22번을 `0.0.0.0/0` 또는 `::/0`에 열지 않습니다.
- OCI는 Security List보다 애플리케이션별 Network Security Group(NSG) 사용을 권장합니다.
- Bastion은 특정 IP에서 정해진 시간 동안만 SSH 접근을 허용하는 방식으로 사용합니다.

## 2. OCI 생성 기준

- 별도 Compartment와 최소 권한 IAM 정책을 사용합니다.
- 지원 중인 최소 설치 OS 이미지를 선택하고 생성 직후 전체 보안 업데이트를 적용합니다.
- 부트 볼륨 암호화를 유지합니다.
- NSG 인바운드는 TCP 80, 443만 인터넷에 허용합니다.
- SSH는 OCI Bastion에서 오는 연결 또는 관리자 현재 IP /32만 임시 허용합니다.
- 필요하지 않은 IPv6를 켜지 않습니다. 켰다면 IPv6 NSG 규칙도 동일하게 제한합니다.
- Cloud Guard, Vulnerability Scanning, VCN Flow Logs를 활성화합니다.

## 3. VM 기준

- root 직접 로그인과 SSH 비밀번호 로그인을 금지하고 키 인증만 사용합니다.
- 배포 전용 비로그인 계정 또는 최소 권한 계정을 사용합니다.
- Nginx worker가 웹 루트에 쓸 수 없도록 소유권과 권한을 고정합니다.
- OS 방화벽에서도 80/443만 허용하고, 22번은 Bastion/관리자 IP만 허용합니다.
- 자동 보안 업데이트를 활성화하고 `deploy/logrotate-creator-office.example`을 검토·설치합니다.
- `deploy/sshd-hardening.conf.example`은 기존 SSH 세션을 유지한 상태에서 `sshd -t`와 새 접속을 검증한 뒤 적용합니다.
- 로그에는 IP가 포함되므로 목적과 보존기간을 정하고 최소 기간만 보관합니다.
- OCI 메타데이터 서비스 접근은 필요한 프로세스만 허용합니다.

권장 웹 루트 권한 예시:

```sh
sudo install -d -o root -g www-data -m 0755 /var/www/creator-agent-office
sudo find /var/www/creator-agent-office -type d -exec chmod 0755 {} \;
sudo find /var/www/creator-agent-office -type f -exec chmod 0644 {} \;
```

## 4. 도메인·TLS

- 실제 도메인을 준비한 뒤 `deploy/nginx-hardened.conf.example`의 `office.example.com`을 교체합니다.
- ACME 인증서 발급을 위해 80번은 챌린지와 HTTPS 리다이렉트에만 사용합니다.
- 인증서 자동 갱신과 `nginx -t` 검증을 설정합니다.
- 첫 공개에서는 HSTS를 1일로 검증하고, 인증서 갱신과 서브도메인이 안정된 뒤 기간 확대를 검토합니다.
- HSTS `includeSubDomains`와 `preload`는 전체 도메인이 준비되기 전 사용하지 않습니다.

## 5. 배포 파일 제한

VM으로 보내는 파일은 아래 여섯 개뿐입니다.

```text
output/index.html
output/dashboard.html
output/_headers
output/assets/app.css
output/assets/app.js
output/assets/agent-orchestra-v3.png
```

`input/`, `data/`, `logs/`, 프롬프트, PowerShell, 키, JSON 검수본은 배포하지 않습니다. 저장소 전체를 웹 루트에 clone하지 않습니다.

## 6. 공개 전 검증

- GitHub Actions `Security checks`가 성공해야 합니다.
- `nginx -t`가 성공해야 합니다.
- HTTP가 HTTPS로 이동하고 TLS 1.2/1.3만 허용되는지 확인합니다.
- CSP에서 `connect-src 'none'`이 실제 응답 헤더로 전달되는지 확인합니다.
- 22번이 인터넷 전체에 노출되지 않았는지 외부 포트 점검을 합니다.
- 공개 HTML에 촬영 주소, 원문 URL, 음성 파일명·해시가 없는지 다시 확인합니다.
- Cloud Guard와 Vulnerability Scanning의 미해결 High/Critical 항목이 없어야 합니다.
- VM에서 `sudo bash deploy/verify-oracle-host.sh <실제도메인>`과 동일한 검증 스크립트를 실행하고 결과를 보관합니다.
- GitHub `main` Ruleset에서 PR과 `static-security` 검사를 필수로 지정합니다.

## 공식 참고자료

- Oracle Compute 보안: https://docs.oracle.com/en-us/iaas/Content/Security/Reference/compute_security.htm
- Oracle NSG: https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securityrules.htm
- Oracle Bastion: https://docs.oracle.com/en-us/iaas/Content/Bastion/Concepts/bastionoverview.htm
- Oracle Cloud Guard·취약점 스캔: https://docs.oracle.com/en-us/iaas/Content/Security/Concepts/security_features.htm
- OWASP 보안 헤더: https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html
