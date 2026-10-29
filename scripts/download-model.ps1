$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$url = 'https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt'
$target = Join-Path $PWD 'models\yolo11n.pt'
if (-not (Test-Path $target)) {
    $temporary = "$target.download"
    try {
        Invoke-WebRequest -Uri $url -OutFile $temporary
        Move-Item -LiteralPath $temporary -Destination $target
    } finally {
        if (Test-Path $temporary) { Remove-Item -LiteralPath $temporary }
    }
}
$hash = Get-FileHash -LiteralPath $target -Algorithm SHA256
if ($hash.Hash -ne '0EBBC80D4A7680D14987A577CD21342B65ECFD94632BD9A8DA63AE6417644EE1') {
    throw 'Le modèle ne correspond pas à la version attendue.'
}
$hash
