# Open the game for Faig to look at the generated helm himself.
#
#     powershell -File tools/scripts/helmlook.ps1
#
# Dev profile, ToddTest, the helm already on. Unlike helmcheck.ps1 there is no
# viewer script and nothing closes the game: zenar_camera_prefs makes the mouse
# orbit the camera around a standing character instead of turning him.
#   Tab - third person, mouse wheel - zoom, F12 - screenshot.
#   The console key (~) does not reach the game under a Russian layout.
# Before launching, ask the stack session ("Генерация 3Д моделей") whether the
# GPU is free; the game and the local models share 6 GB.
param(
  [string]$Data = "tools\build\gen-helm",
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
  '--content', 'zenar_gen_helm.esp', '--content', 'zenar_camera_prefs.omwscripts',
  '--skip-menu', '--start', 'ToddTest', '--no-sound',
  '--script-run', "`"$wt\tools\viewer\$Equip`""
) -join ' '
$p = Start-Process $exe -ArgumentList $argline -PassThru
Write-Output "pid $($p.Id) - close the game yourself when done"
