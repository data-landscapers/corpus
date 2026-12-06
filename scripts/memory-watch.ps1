# memory-watch.ps1 — log the laptop's memory every 20 seconds through the night (housekeeping 240).
#
# Claude Code stops an idle session's background commands when it judges the system critically
# low on memory; four renders died that way between 29 Nov and 6 Dec 2026, and on 6 Dec the
# machine showed 14.8 GB free five seconds after the kill. This keeps the reading the run never
# had: one CSV row per sample, so the minute of a kill can be read against what held the memory.
#
# `scripts/poll-loop.py` starts it, detached, on the night's first tick. Output goes outside both
# repositories — %LOCALAPPDATA%\corpus-memory\YYYY-MM-DD.csv, the date the evening falls on — and
# files older than 30 days are deleted at start. It reports and never acts.
#
#     pwsh -NoProfile -File scripts/memory-watch.ps1 -Until 07:00
param([string]$Until = "07:00", [int]$Every = 20)

$dir = Join-Path $env:LOCALAPPDATA "corpus-memory"
New-Item -ItemType Directory -Force $dir | Out-Null
Get-ChildItem $dir -Filter *.csv | Where-Object LastWriteTime -lt (Get-Date).AddDays(-30) | Remove-Item -Force
$now = Get-Date
$evening = if ($now.Hour -lt 12) { $now.AddDays(-1).Date } else { $now.Date }
$out = Join-Path $dir ("{0:yyyy-MM-dd}.csv" -f $evening)
$stop = [datetime]::ParseExact($Until, "HH:mm", $null)
if ($stop -le $now) { $stop = $stop.AddDays(1) }
if (-not (Test-Path $out)) {
  "time,avail_mb,free_zero_mb,standby_mb,modified_mb,commit_mb,commit_limit_mb,np_pool_mb,paged_pool_mb,gpu_shared_mb,claude_n,claude_mb,python_n,python_mb,top" | Set-Content $out -Encoding utf8
}
$ctr = '\Memory\Available MBytes', '\Memory\Free & Zero Page List Bytes', '\Memory\Standby Cache Normal Priority Bytes',
       '\Memory\Standby Cache Reserve Bytes', '\Memory\Standby Cache Core Bytes', '\Memory\Modified Page List Bytes',
       '\Memory\Committed Bytes', '\Memory\Commit Limit', '\Memory\Pool Nonpaged Bytes', '\Memory\Pool Paged Bytes'
$mb = 1MB
while ((Get-Date) -lt $stop) {
  try {
    $v = @{}; (Get-Counter $ctr -ErrorAction SilentlyContinue).CounterSamples | ForEach-Object { $v[$_.Path.Split('\')[-1]] = $_.CookedValue }
    $gpu = ((Get-Counter '\GPU Adapter Memory(*)\Shared Usage' -ErrorAction SilentlyContinue).CounterSamples | Measure-Object CookedValue -Sum).Sum
    $procs = Get-Process
    $cl = $procs | Where-Object Name -eq 'claude' | Measure-Object PrivateMemorySize64 -Sum
    $py = $procs | Where-Object Name -match '^pythonw?$' | Measure-Object PrivateMemorySize64 -Sum
    $top = ($procs | Sort-Object PrivateMemorySize64 -Descending | Select-Object -First 6 | ForEach-Object { "$($_.Name):$([int]($_.PrivateMemorySize64/$mb))" }) -join ' '
    $standby = $v['standby cache normal priority bytes'] + $v['standby cache reserve bytes'] + $v['standby cache core bytes']
    "{0:HH:mm:ss},{1:F0},{2:F0},{3:F0},{4:F0},{5:F0},{6:F0},{7:F0},{8:F0},{9:F0},{10},{11:F0},{12},{13:F0},{14}" -f (Get-Date),
      $v['available mbytes'], ($v['free & zero page list bytes']/$mb), ($standby/$mb), ($v['modified page list bytes']/$mb),
      ($v['committed bytes']/$mb), ($v['commit limit']/$mb), ($v['pool nonpaged bytes']/$mb), ($v['pool paged bytes']/$mb),
      ($gpu/$mb), $cl.Count, ($cl.Sum/$mb), $py.Count, ($py.Sum/$mb), $top | Add-Content $out -Encoding utf8
  } catch { "{0:HH:mm:ss},error,{1}" -f (Get-Date), ($_.Exception.Message -replace ',', ';') | Add-Content $out -Encoding utf8 }
  Start-Sleep -Seconds $Every
}
