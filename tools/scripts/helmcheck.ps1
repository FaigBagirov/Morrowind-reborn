# One look at a generated helmet in the dev profile, start to screenshots.
#
#     powershell -File tools/scripts/helmcheck.ps1 [-Data tools\build\gen-helm]
#
# Same harness as fitcheck.ps1 (ToddTest, no sound, static viewer camera, F12
# on a timer, closed by pid), with the helm's own small plugin: zenar_gen_helm.esp
# repoints one vanilla helmet (chitin, for now) at the generated mesh and a second
# (chitin mask) at its diagnostic copy. zenar_swap.lua circles the camera and
# changes helm every circle, so 18 shots hold every side in both copies.
# The window must stay in front while the shots run: F12 goes by SendInput to
# the focused window, and dev minimises on focus loss (new-armor, 19.09).
param(
  [string]$Data = "tools\build\gen-helm",
  [int]$LoadSeconds = 45,
  [string]$Equip = "equip_helm.txt"
)
$ErrorActionPreference = "Stop"
$wt = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$exe = "D:\Program Files\OpenMW 0.51.0\openmw.exe"
$cfg = "D:\Documents\My Games\OpenMW\dev"
$argline = @(
  '--replace', 'config', '--config', "`"$cfg`"",
  '--data', "`"$wt\$Data`"",
  '--data', "`"$wt\tools\viewer`"",
  '--content', 'zenar_gen_helm.esp', '--content', 'zenar_swap.omwscripts',
  '--skip-menu', '--start', 'ToddTest', '--no-sound',
  '--script-run', "`"$wt\tools\viewer\$Equip`""
) -join ' '
$p = Start-Process $exe -ArgumentList $argline -PassThru
Write-Output "pid $($p.Id)"
Start-Sleep -Seconds $LoadSeconds
$log = Get-Content (Join-Path $cfg 'openmw.log') -TotalCount 12 |
  Select-String 'Screenshots dir: (.*)$'
$dir = $log.Matches[0].Groups[1].Value.Trim()
& (Join-Path $PSScriptRoot 'shot.ps1') -Target $p.Id -Count 18 -GapSeconds 3 -Dir $dir 2>&1 | Select-Object -Last 3
Write-Output "shots $dir"
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
Write-Output "closed"
