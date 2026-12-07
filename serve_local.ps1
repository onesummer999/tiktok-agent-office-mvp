<#
.SYNOPSIS
  Creator Studio TikTok Agent Office MVP - 보안 강화 로컬 테스트 서버 (127.0.0.1 전용)
.DESCRIPTION
  run_mvp.ps1으로 대시보드를 최신화한 뒤 scripts/hardened_server.py를 실행합니다.
  - 127.0.0.1(로컬호스트) 전용 바인딩
  - 디렉터리 리스팅 차단(403), 서버 배너 숨김, GET/HEAD만 허용(405)
  - 엄격한 CSP(script-src 'self'; style-src 'self'; connect-src 'none') 및 보안 헤더 적용
#>
param(
    [int]$Port = 8787
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$OutputDir = Join-Path $RootDir "output"
$RunScript = Join-Path $RootDir "run_mvp.ps1"
$ServerScript = Join-Path (Join-Path $RootDir "scripts") "hardened_server.py"

& powershell -NoProfile -ExecutionPolicy Bypass -File $RunScript

Write-Host ""
Write-Host "====================================================" -ForegroundColor Green
Write-Host " CREATOR STUDIO 보안 강화 로컬 서버 시작 (127.0.0.1 전용)" -ForegroundColor Green
Write-Host " - 주소 : http://127.0.0.1:$Port/dashboard.html" -ForegroundColor Green
Write-Host " - CSP script-src 'self' / 디렉터리 리스팅 차단 / 배너 숨김" -ForegroundColor Green
Write-Host " - 종료 : Ctrl + C" -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Green
Write-Host ""

python $ServerScript $Port $OutputDir
