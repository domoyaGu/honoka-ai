# 监听另一个对话（默认 938e605c 原神 coser 出片）是否卡住 / 退出 / 报错。
# 用法: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/videomon-other-chat.ps1
$ErrorActionPreference = "SilentlyContinue"
$tid = if ($env:HONOKA_VIDEOMON_CHAT) { $env:HONOKA_VIDEOMON_CHAT } else { "938e605c-76e2-4f51-b96d-5695f53254aa" }
$root = Join-Path $env:USERPROFILE ".cursor\projects\d-git-honoka-ai\agent-transcripts\$tid"
$main = Join-Path $root "$tid.jsonl"
$frames = "D:\git\honoka-ai\原神\coser\定妆\frames_抄"
$outDir = "D:\git\honoka-ai\原神\coser\output"
$stateFile = Join-Path $env:USERPROFILE ".cursor\projects\d-git-honoka-ai\videomon-state.json"
$now = Get-Date
$alerts = @()

function Get-JsonlTail([string]$path, [int]$n = 40) {
  if (-not (Test-Path $path)) { return @() }
  return Get-Content $path -Tail $n
}

if (-not (Test-Path $main)) {
  Write-Output ('AGENT_LOOP_TICK_videomon {"ts":"' + $now.ToString("o") + '","alerts":["找不到对话 transcript: ' + $tid + '"],"notify":true,"prompt":"另一个对话 transcript 丢失，告诉用户。"}')
  exit 0
}

$mainItem = Get-Item $main
$idleMin = [math]::Round((($now - $mainItem.LastWriteTime).TotalMinutes), 1)
$tail = Get-JsonlTail $main 50
$lastTurn = ($tail | Where-Object { $_ -match '"type":"turn_ended"' } | Select-Object -Last 1)
$turnStatus = $null
$turnError = $null
if ($lastTurn -match '"status":"([^"]+)"') { $turnStatus = $Matches[1] }
if ($lastTurn -match '"error":"([^"]*)"') { $turnError = $Matches[1] }
$recent = ($tail -join "`n")

$freshMp4 = $false
$newestMp4Age = 999
if (Test-Path $outDir) {
  $mp4s = @(Get-ChildItem $outDir -Filter *.mp4 -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending)
  if ($mp4s.Count -gt 0) {
    $newestMp4Age = [math]::Round((($now - $mp4s[0].LastWriteTime).TotalMinutes), 1)
    if ($newestMp4Age -le 12) { $freshMp4 = $true }
  }
}

# 只看更短尾部，减少「旧 Aborted」误报
$hot = (Get-JsonlTail $main 12) -join "`n"
if ($hot -match 'Failed to generate video') { $alerts += "GenerateVideo 失败" }
if ($hot -match 'GenerateVideo' -and $hot -match 'Aborted' -and -not $freshMp4) {
  $alerts += "GenerateVideo Aborted"
}
if ($hot -match 'Failed to generate image|持续空错') { $alerts += "出图失败/空错（视频前置）" }
if ($turnStatus -in @('error', 'aborted') -and $turnError -ne 'user_stopped_generation') {
  $alerts += "主对话异常结束: $turnStatus / $turnError"
}
if ($turnError -eq 'user_stopped_generation' -and $idleMin -ge 3) {
  $alerts += "主对话被停止后未恢复（idle ${idleMin}m）"
}
# 成功收尾且在等用户时不算卡住；仅当热尾仍像「生成进行中」才报警
$hotLooksBusy = $hot -match '正在生成|GenerateVideo|node run|credit estimate|AwaitShell|补抄|出片中'
$lastWasSuccessIdle = ($turnStatus -eq 'success' -and -not $turnError)
if ($idleMin -ge 12 -and $hotLooksBusy -and -not $freshMp4 -and -not $lastWasSuccessIdle) {
  $alerts += "主对话闲置 ${idleMin}m，疑似卡住（上次 $($mainItem.LastWriteTime.ToString('HH:mm:ss'))）"
}

Get-ChildItem (Join-Path $root "subagents") -Filter *.jsonl -ErrorAction SilentlyContinue | Where-Object {
  ($now - $_.LastWriteTime).TotalMinutes -le 20
} | ForEach-Object {
  $joined = (Get-JsonlTail $_.FullName 12) -join "`n"
  $age = [math]::Round((($now - $_.LastWriteTime).TotalMinutes), 1)
  if ($joined -match 'Subagent tree stopped') {
    $alerts += "子代理被停: $($_.BaseName.Substring(0,8)) (${age}m前)"
  }
  elseif ($joined -match '"status":"aborted"|Failed to generate|error: Aborted') {
    $alerts += "子代理失败: $($_.BaseName.Substring(0,8)) (${age}m前)"
  }
}

if (Test-Path $frames) {
  $files = @(Get-ChildItem $frames -File | Where-Object { $_.Extension -match '\.(jpg|png|jpeg|webp)$' })
  $count = $files.Count
  $newest = $files | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  $frameIdle = if ($newest) { [math]::Round((($now - $newest.LastWriteTime).TotalMinutes), 1) } else { 999 }
  # 仅当最近对话仍在谈 frames_抄 硬抄时提示；新流程只软参考则忽略
  if ($count -lt 160 -and $frameIdle -ge 15 -and $recent -match 'frames_抄' -and $recent -notmatch '只当软参考|不要硬抄') {
    $alerts += "逐帧抄停住: ${count} 张，最新闲置 ${frameIdle}m"
  }
}

# 成片目录：仅当热尾仍像生成中、且不是成功等用户时才比 mp4 新鲜度
if ($hotLooksBusy -and -not $lastWasSuccessIdle -and (Test-Path $outDir)) {
  $mp4 = @(Get-ChildItem $outDir -Filter *.mp4 -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending)
  if ($mp4.Count -eq 0) {
    $alerts += "对话在出片，但 output/ 下没有 mp4"
  }
  elseif ((($now - $mp4[0].LastWriteTime).TotalMinutes -gt 20) -and $idleMin -ge 8) {
    $alerts += "出片进行中，但最新 mp4 已 $($mp4[0].LastWriteTime.ToString('HH:mm:ss'))，可能卡住"
  }
}

$prev = $null
$prevSig = ""
if (Test-Path $stateFile) {
  try {
    $prev = Get-Content $stateFile -Raw | ConvertFrom-Json
    $prevSig = @($prev.lastAlerts) -join " || "
  } catch {}
}
$sig = ($alerts | Sort-Object) -join " || "
$shouldNotify = $false
if ($alerts.Count -gt 0 -and $sig -ne $prevSig) { $shouldNotify = $true }
elseif ($alerts.Count -gt 0 -and $prev -and $prev.lastAlertAt) {
  try {
    if (($now - [datetime]$prev.lastAlertAt).TotalMinutes -ge 15) { $shouldNotify = $true }
  } catch { $shouldNotify = $true }
}

$toSave = [ordered]@{
  ts          = $now.ToString("o")
  chat        = $tid
  idleMin     = $idleMin
  turnStatus  = $turnStatus
  turnError   = $turnError
  alerts      = @($alerts)
  notify      = $shouldNotify
  lastAlerts  = if ($shouldNotify) { @($alerts) } elseif ($prev) { @($prev.lastAlerts) } else { @() }
  lastAlertAt = if ($shouldNotify) { $now.ToString("o") } elseif ($prev) { $prev.lastAlertAt } else { $null }
  prompt      = "检查另一个对话(938e605c 原神coser出片)视频/出图是否卡住、退出或报错；有告警就告诉用户，无新问题只简短记状态。"
}
($toSave | ConvertTo-Json -Compress -Depth 6) | Set-Content -Encoding utf8 $stateFile

$payload = ($toSave | ConvertTo-Json -Compress -Depth 6)
if ($shouldNotify) {
  # 告警哨兵：须带空格+{，勿改成 videomon_ok（会被同一前缀误匹配）
  Write-Output "AGENT_LOOP_TICK_videomon $payload"
} else {
  Write-Output "AGENT_LOOP_OK_videomon $payload"
}
