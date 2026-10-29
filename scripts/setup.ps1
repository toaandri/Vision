$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:UV_CACHE_DIR = Join-Path $PWD '.cache\uv'
if (-not (Test-Path '.tools\bin\uv.exe')) {
    python -m pip install --index-url https://pypi.org/simple --target .tools uv==0.12.23
    if ($LASTEXITCODE -ne 0) { throw 'Installation de uv impossible.' }
}
$uv = Join-Path $PWD '.tools\bin\uv.exe'
& $uv python install 3.12.15 --install-dir .runtime --no-bin
if ($LASTEXITCODE -ne 0) { throw 'Installation de Python impossible.' }
$runtime = Get-ChildItem '.runtime' -Directory -Filter 'cpython-3.12*-windows-x86_64-none' |
    Sort-Object Name -Descending | Select-Object -First 1
& $uv venv .venv --python (Join-Path $runtime.FullName 'python.exe') --allow-existing
if ($LASTEXITCODE -ne 0) { throw 'Création de l’environnement impossible.' }
if (Test-Path 'requirements-lock.txt') {
    & $uv pip sync --python .venv\Scripts\python.exe requirements-lock.txt
} else {
    & $uv pip install --python .venv\Scripts\python.exe -e '.[dev,evaluation]'
}
if ($LASTEXITCODE -ne 0) { throw 'Installation des dépendances impossible.' }
