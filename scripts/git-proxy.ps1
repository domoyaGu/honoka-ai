# 本仓 Git：默认走本地代理；代理不通才直连。
# 用法（参数原样传给 git）：
#   powershell -NoProfile -File .\scripts\git-proxy.ps1 pull
#   powershell -NoProfile -File .\scripts\git-proxy.ps1 status -sb
#   powershell -NoProfile -File .\scripts\git-proxy.ps1 fetch origin
# 环境变量 HONOKA_GIT_PROXY 可覆盖，默认 http://127.0.0.1:7897

$ErrorActionPreference = "Continue"
$Proxy = if ($env:HONOKA_GIT_PROXY) { $env:HONOKA_GIT_PROXY } else { "http://127.0.0.1:7897" }
$GitCmd = @($args)

function Test-HonokaProxy([string]$ProxyUrl) {
  try {
    $u = [Uri]$ProxyUrl
    $client = New-Object System.Net.Sockets.TcpClient
    $iar = $client.BeginConnect($u.Host, $u.Port, $null, $null)
    $ok = $iar.AsyncWaitHandle.WaitOne(800)
    if (-not $ok) { $client.Close(); return $false }
    $client.EndConnect($iar)
    $client.Close()
    return $true
  } catch {
    return $false
  }
}

function Invoke-HonokaGit {
  param(
    [string[]]$GitConfigArgs,
    [string[]]$Cmd
  )
  # 所有 git 输出走主机，避免污染函数返回值（PowerShell 会把管道输出和 return 拼在一起）
  & git @GitConfigArgs @Cmd 2>&1 | ForEach-Object { Write-Host $_ }
  return [int]$LASTEXITCODE
}

if ($GitCmd.Count -eq 0) {
  Write-Host "用法: powershell -File .\scripts\git-proxy.ps1 <git 子命令…>"
  Write-Host "示例: powershell -File .\scripts\git-proxy.ps1 pull"
  exit 2
}

$proxyCfgs = @(
  "-c", "http.proxy=$Proxy",
  "-c", "https.proxy=$Proxy",
  "-c", "url.https://github.com/.insteadOf=git@github.com:",
  "-c", "url.https://github.com/.insteadOf=ssh://git@github.com/"
)
$directCfgs = @(
  "-c", "http.proxy=",
  "-c", "https.proxy="
)

$useProxy = Test-HonokaProxy $Proxy
if ($useProxy) {
  Write-Host "[honoka-git] 代理可用 → $Proxy"
  $code = Invoke-HonokaGit -GitConfigArgs $proxyCfgs -Cmd $GitCmd
  if ($code -eq 0) { exit 0 }
  Write-Host "[honoka-git] 代理路径失败 (exit=$code)，改直连重试…"
  $code = Invoke-HonokaGit -GitConfigArgs $directCfgs -Cmd $GitCmd
  exit $code
}

Write-Host "[honoka-git] 代理不通 → 直连"
$code = Invoke-HonokaGit -GitConfigArgs $directCfgs -Cmd $GitCmd
exit $code
