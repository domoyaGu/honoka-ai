# 即梦 CLI：强制直连，不走本机代理。
# 用法：
#   powershell -NoProfile -File .\scripts\jimeng-noproxy.ps1 version
#   powershell -NoProfile -File .\scripts\jimeng-noproxy.ps1 generate-video ...
# 环境变量 HONOKA_JIMENG 可指定 exe；默认搜 %USERPROFILE%\.local\share\jimeng-novel\releases\

$ErrorActionPreference = "Continue"
$GitCmd = @($args)

# 清掉常见代理变量，避免 jimeng HTTP 走 7897
foreach ($v in @("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy", "GIT_HTTP_PROXY", "GIT_HTTPS_PROXY")) {
  Remove-Item "Env:$v" -ErrorAction SilentlyContinue
}

function Resolve-JimengExe {
  if ($env:HONOKA_JIMENG -and (Test-Path $env:HONOKA_JIMENG)) { return $env:HONOKA_JIMENG }
  $cmd = Get-Command jimeng-novel -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  $root = Join-Path $env:USERPROFILE ".local\share\jimeng-novel\releases"
  if (Test-Path $root) {
    $hit = Get-ChildItem $root -Recurse -Filter "jimeng-novel.exe" -ErrorAction SilentlyContinue |
      Sort-Object FullName -Descending |
      Select-Object -First 1
    if ($hit) { return $hit.FullName }
  }
  return $null
}

$exe = Resolve-JimengExe
if (-not $exe) {
  Write-Host "[jimeng-noproxy] 找不到 jimeng-novel.exe；可设 HONOKA_JIMENG=完整路径"
  exit 127
}

if ($GitCmd.Count -eq 0) {
  Write-Host "用法: powershell -File .\scripts\jimeng-noproxy.ps1 <jimeng-novel 参数…>"
  Write-Host "示例: powershell -File .\scripts\jimeng-noproxy.ps1 status -j"
  Write-Host "exe: $exe"
  exit 2
}

Write-Host "[jimeng-noproxy] 直连（已清 HTTP(S)_PROXY）→ $exe"
& $exe @GitCmd
exit $LASTEXITCODE
