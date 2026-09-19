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
# The shared GPU booking (E:\AI-models\LLM\coord\coord.py, Faig 19.09): game
# first when nobody has started; a heavy job over 2 minutes old makes it wait.
# This file is UTF-8 with a BOM so Windows PowerShell reads the name right.
$coord = 'E:\AI-models\LLM\coord\coord.py'
$who = 'Контекст проекта'
# --pid of this shell, not a session id: whoever runs the script owns the
# booking, and coord.py drops it by itself if the shell dies mid-run.
# Code 1 = queued behind someone: wait our turn (the queue is kept in order),
# up to 20 minutes, then leave the queue rather than block it.
$waited = 0
while ($true) {
  & C:\Python312\python.exe $coord gpu-take $who game "helmcheck: generated helm, two copies" 3 --pid $PID | Out-Null
  $code = $LASTEXITCODE
  if ($code -eq 0) { break }
  if ($code -ne 1 -or $waited -ge 1200) {
    & C:\Python312\python.exe $coord gpu-cancel $who | Out-Null
    & C:\Python312\python.exe $coord status
    throw "GPU not ours (code $code after $waited s) - see the status above; code 2 means write to the owner of the heavy job"
  }
  Start-Sleep -Seconds 20; $waited += 20
}
$p = Start-Process $exe -ArgumentList $argline -PassThru
Write-Output "pid $($p.Id)"
Start-Sleep -Seconds $LoadSeconds
$log = Get-Content (Join-Path $cfg 'openmw.log') -TotalCount 12 |
  Select-String 'Screenshots dir: (.*)$'
$dir = $log.Matches[0].Groups[1].Value.Trim()
& (Join-Path $PSScriptRoot 'shot.ps1') -Target $p.Id -Count 18 -GapSeconds 3 -Dir $dir 2>&1 | Select-Object -Last 3
Write-Output "shots $dir"
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
& C:\Python312\python.exe $coord gpu-release $who | Out-Null
Write-Output "closed"
