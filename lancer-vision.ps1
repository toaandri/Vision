$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    throw 'Exécute scripts\setup.ps1 avant de lancer Vision.'
}
$env:YOLO_CONFIG_DIR = Join-Path $PWD '.cache\ultralytics'
.\.venv\Scripts\python.exe -m vision.app
