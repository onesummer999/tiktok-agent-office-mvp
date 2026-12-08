<#
.SYNOPSIS
  Creator Studio TikTok Agent Office MVP - 로컬 데이터 및 대시보드 갱신 스크립트 (보안 강화판)
.DESCRIPTION
  input/generated_post.json(2MB 제한)과 input/voice/ 음성 메타데이터(파일명·크기·SHA-256 해시)를 읽어
  비공개 내부 데이터는 data/mvp_data.json으로 분리 저장하고,
  공개 정적 출력물(output/index.html, output/dashboard.html, output/assets/, output/_headers)만 갱신합니다.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InputDir = Join-Path $RootDir "input"
$VoiceDir = Join-Path $InputDir "voice"
$DataDir = Join-Path $RootDir "data"
$DeployDir = Join-Path $RootDir "deploy"
$OutputDir = Join-Path $RootDir "output"
$TemplateDir = Join-Path $RootDir "template"
$TemplateAssetsDir = Join-Path $TemplateDir "assets"
$OutputAssetsDir = Join-Path $OutputDir "assets"
$TemplatePath = Join-Path $TemplateDir "dashboard_template.html"
$PostJsonPath = Join-Path $InputDir "generated_post.json"
$InternalDataPath = Join-Path $DataDir "mvp_data.json"
$LegacyPublicDataPath = Join-Path $OutputDir "mvp_data.json"
$OutputHtmlPath = Join-Path $OutputDir "dashboard.html"
$OutputIndexPath = Join-Path $OutputDir "index.html"

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$MaxJsonBytes = 2 * 1024 * 1024

foreach ($dir in @($InputDir, $VoiceDir, (Join-Path $InputDir "photos"), $DataDir, $OutputDir, $OutputAssetsDir)) {
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}

if (Test-Path -LiteralPath $LegacyPublicDataPath) {
    Remove-Item -LiteralPath $LegacyPublicDataPath -Force
}

if (-not (Test-Path -LiteralPath $TemplatePath)) {
    throw "대시보드 템플릿을 찾을 수 없습니다: $TemplatePath"
}

$publicAssetManifest = @("app.css", "app.js", "agent-orchestra-v3.png")
foreach ($assetName in $publicAssetManifest) {
    $sourceAsset = Join-Path $TemplateAssetsDir $assetName
    if (-not (Test-Path -LiteralPath $sourceAsset -PathType Leaf)) {
        throw "공개 자산 매니페스트 파일을 찾을 수 없습니다: $sourceAsset"
    }
    Copy-Item -LiteralPath $sourceAsset -Destination (Join-Path $OutputAssetsDir $assetName) -Force
}
Get-ChildItem -LiteralPath $OutputAssetsDir -File -ErrorAction SilentlyContinue | Where-Object {
    $publicAssetManifest -notcontains $_.Name
} | Remove-Item -Force

$deployHeadersPath = Join-Path $DeployDir "_headers"
if (Test-Path -LiteralPath $deployHeadersPath) {
    Copy-Item -LiteralPath $deployHeadersPath -Destination (Join-Path $OutputDir "_headers") -Force
}

$postObj = $null
$postLoadError = $null

if (Test-Path -LiteralPath $PostJsonPath) {
    try {
        $jsonInfo = Get-Item -LiteralPath $PostJsonPath
        if ($jsonInfo.Length -gt $MaxJsonBytes) {
            $postLoadError = "input/generated_post.json 크기가 2MB 제한을 초과했습니다."
        } else {
            $rawJson = [System.IO.File]::ReadAllText($PostJsonPath, [System.Text.Encoding]::UTF8)
            if ([string]::IsNullOrWhiteSpace($rawJson)) {
                $postLoadError = "input/generated_post.json 파일이 비어 있습니다."
            } else {
                $postObj = $rawJson | ConvertFrom-Json
                if ($null -eq $postObj -or $postObj -isnot [pscustomobject]) {
                    throw "JSON 루트는 객체여야 합니다."
                }
            }
        }
    } catch {
        $postLoadError = "input/generated_post.json 파싱 실패: $($_.Exception.Message)"
    }
} else {
    $postLoadError = "input/generated_post.json 파일이 없습니다. 2단계 GPT 결과 JSON을 해당 경로에 저장하세요."
}

$voiceExts = @(".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".wma", ".opus")
$voiceList = New-Object System.Collections.ArrayList

if (Test-Path -LiteralPath $VoiceDir) {
    $voiceCandidates = Get-ChildItem -LiteralPath $VoiceDir -File -ErrorAction SilentlyContinue | Sort-Object Name
    foreach ($f in $voiceCandidates) {
        if ($voiceExts -contains $f.Extension.ToLowerInvariant()) {
            $hashInfo = Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256
            [void]$voiceList.Add([ordered]@{
                name        = $f.Name
                size_bytes  = [int64]$f.Length
                sha256      = $hashInfo.Hash.ToLowerInvariant()
                modified_at = $f.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
            })
        }
    }
}

$nowStr = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")

$postsDoc = [ordered]@{
    generated_at = $nowStr
    post         = $postObj
    error        = $postLoadError
}

$graphTheme = $null
$graphNodes = @()
if ($null -ne $postObj -and $null -ne $postObj.PSObject.Properties["ontology_graph"] -and $null -ne $postObj.ontology_graph) {
    $graphTheme = $postObj.ontology_graph.core_theme
    if ($null -ne $postObj.ontology_graph.PSObject.Properties["nodes"] -and $null -ne $postObj.ontology_graph.nodes) {
        $graphNodes = @($postObj.ontology_graph.nodes)
    }
}
$graphDoc = [ordered]@{
    generated_at = $nowStr
    core_theme   = $graphTheme
    nodes        = $graphNodes
}

$signalItems = @()
if ($null -ne $postObj -and $null -ne $postObj.PSObject.Properties["signals"] -and $null -ne $postObj.signals) {
    $signalItems = @($postObj.signals)
}
$signalsDoc = [ordered]@{
    generated_at = $nowStr
    mode         = "manual_input_only_no_crawling"
    items        = $signalItems
}

$voiceDoc = [ordered]@{
    generated_at = $nowStr
    policy       = "metadata_only_no_cloning_no_upload"
    files        = @($voiceList.ToArray())
}

$combinedPayload = [ordered]@{
    generated_at = $nowStr
    posts        = $postsDoc
    graph        = $graphDoc
    signals      = $signalsDoc
    voice        = $voiceDoc
}
$combinedJson = $combinedPayload | ConvertTo-Json -Depth 15
[System.IO.File]::WriteAllText($InternalDataPath, $combinedJson, $Utf8NoBom)

# output/은 인터넷 공개 전용이다. input/에서 읽은 기획·주소·원문 URL·음성 메타데이터를
# 절대로 내장하지 않는다. 전체 데이터는 gitignore 대상인 data/mvp_data.json에만 남긴다.
$publicPostsDoc = [ordered]@{
    generated_at = $nowStr
    mode         = "public_safe"
    post         = $null
    error        = $null
}
$publicGraphDoc = [ordered]@{
    generated_at = $nowStr
    mode         = "public_safe"
    core_theme   = $null
    nodes        = @()
}
$publicSignalsDoc = [ordered]@{
    generated_at = $nowStr
    mode         = "public_safe"
    items        = @()
}
$publicVoiceDoc = [ordered]@{
    generated_at = $nowStr
    mode         = "public_safe"
    policy       = "no_voice_metadata_in_public_output"
    files        = @()
}

function Convert-SafeJson([object]$Obj) {
    $json = $Obj | ConvertTo-Json -Depth 15
    return $json.Replace("&", "\u0026").Replace("<", "\u003c").Replace(">", "\u003e")
}

$templateHtml = [System.IO.File]::ReadAllText($TemplatePath, [System.Text.Encoding]::UTF8)
$assetVersion = (Get-Date).ToString("yyyyMMddHHmmss")
$replacements = [ordered]@{
    "/*__POSTS_DATA__*/"   = Convert-SafeJson $publicPostsDoc
    "/*__GRAPH_DATA__*/"   = Convert-SafeJson $publicGraphDoc
    "/*__SIGNALS_DATA__*/" = Convert-SafeJson $publicSignalsDoc
    "/*__VOICE_DATA__*/"   = Convert-SafeJson $publicVoiceDoc
    "__ASSET_VERSION__"    = $assetVersion
}

$finalHtml = $templateHtml
foreach ($key in $replacements.Keys) {
    if ($finalHtml.IndexOf($key, [System.StringComparison]::Ordinal) -lt 0) {
        throw "템플릿에 필수 자리표시자($key)가 없습니다."
    }
    $finalHtml = $finalHtml.Replace($key, $replacements[$key])
}

[System.IO.File]::WriteAllText($OutputHtmlPath, $finalHtml, $Utf8NoBom)
[System.IO.File]::WriteAllText($OutputIndexPath, $finalHtml, $Utf8NoBom)

$sceneCount = 0
if ($null -ne $postObj -and $null -ne $postObj.PSObject.Properties["scenes"] -and $null -ne $postObj.scenes) {
    $sceneCount = @($postObj.scenes).Count
}
$artExists = Test-Path -LiteralPath (Join-Path $OutputAssetsDir "agent-orchestra-v3.png")

Write-Host ""
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host " CREATOR STUDIO TikTok Agent Office MVP 갱신 완료" -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan
if ($postLoadError) {
    Write-Host " [경고] $postLoadError" -ForegroundColor Yellow
} else {
    Write-Host " - 프로젝트 제목 : $($postObj.project_title)"
    Write-Host " - 장면 계획 수  : $sceneCount 개"
}
Write-Host " - 음성 파일 수  : $($voiceList.Count) 개 (파일명·크기·SHA-256 해시만 목록화)"
Write-Host " - 캐릭터 아트   : $(if ($artExists) { 'output\assets\agent-orchestra-v3.png 준비됨' } else { '미발견 (template\assets\agent-orchestra-v3.png 필요)' })"
Write-Host " - 내부 데이터   : $InternalDataPath (gitignore · 웹 루트 외부)"
Write-Host " - 공개 출력물   : $OutputIndexPath, $OutputHtmlPath (주소·원문·음성 메타데이터 제거)"
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host ""
