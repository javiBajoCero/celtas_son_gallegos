# Uploads this repo as an UPDATE of the existing Steam Workshop item (same page, same subscribers).
# Uses SteamCMD (Valve's official command-line Steam). You log in yourself; nothing is stored here.
param([string]$ChangeNote = '')

$ErrorActionPreference = 'Stop'
$Repo      = Split-Path -Parent $PSScriptRoot
$ItemId    = '3391782739'          # https://steamcommunity.com/sharedfiles/filedetails/?id=3391782739
$AppId     = '221380'              # Age of Empires II (2013)
$Stage     = Join-Path $env:TEMP 'celtas_son_gallegos_upload'
$Vdf       = Join-Path $env:TEMP 'celtas_son_gallegos_item.vdf'

Write-Host '== Subir actualizacion de Celtas son Gallegos a Steam Workshop ==' -ForegroundColor Cyan

# 1. find steamcmd
$cands = @((Join-Path $PSScriptRoot 'steamcmd\steamcmd.exe'), 'C:\steamcmd\steamcmd.exe', (Join-Path $env:USERPROFILE 'steamcmd\steamcmd.exe'))
$steamcmd = $cands | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $steamcmd) {
    Write-Host 'No encuentro SteamCMD.' -ForegroundColor Yellow
    Write-Host '1. Descargalo de Valve: https://developer.valvesoftware.com/wiki/SteamCMD  (steamcmd.zip para Windows)'
    Write-Host '2. Descomprimelo en C:\steamcmd  (debe quedar C:\steamcmd\steamcmd.exe)'
    Write-Host '3. Vuelve a ejecutar este script.'
    exit 1
}

# 2. copy only what players need into a clean folder
if (Test-Path -LiteralPath $Stage) { Remove-Item -Recurse -Force -LiteralPath $Stage }
New-Item -ItemType Directory -Path $Stage | Out-Null
robocopy $Repo $Stage /E /NFL /NDL /NJH /NJS /NP `
    /XD .git backup_original 'backup_restored_*' __pycache__ steamcmd `
    /XF game_path.txt '*.pyc' | Out-Null
$files = @(Get-ChildItem -LiteralPath $Stage -Recurse -File)
$mb = [math]::Round((($files | Measure-Object Length -Sum).Sum) / 1MB, 1)
Write-Host "Contenido a subir: $($files.Count) archivos, $mb MB"

# 3. change note
if (-not $ChangeNote) { $ChangeNote = Read-Host 'Nota de cambios (lo que veran en Change Notes)' }
if (-not $ChangeNote) { $ChangeNote = 'Update' }
$preview = Join-Path $Stage '_preview-icon.jpg'
$esc = { param($s) $s -replace '\\', '\\' -replace '"', '\"' }
@"
"workshopitem"
{
    "appid"           "$AppId"
    "publishedfileid" "$ItemId"
    "contentfolder"   "$(& $esc $Stage)"
    "previewfile"     "$(& $esc $preview)"
    "changenote"      "$(& $esc $ChangeNote)"
}
"@ | Set-Content -LiteralPath $Vdf -Encoding ASCII

# 4. upload
$user = Read-Host 'Tu usuario de Steam (el de iniciar sesion, no el nombre visible)'
Write-Host 'SteamCMD te pedira la contrasena y el codigo de Steam Guard. Se escriben en SteamCMD, no aqui.' -ForegroundColor Yellow
& $steamcmd +login $user +workshop_build_item $Vdf +quit
if ($LASTEXITCODE -eq 0) {
    Write-Host "Listo. Revisa: https://steamcommunity.com/sharedfiles/filedetails/?id=$ItemId" -ForegroundColor Green
} else {
    Write-Host "SteamCMD termino con error $LASTEXITCODE. Mira el mensaje de arriba." -ForegroundColor Red
}
