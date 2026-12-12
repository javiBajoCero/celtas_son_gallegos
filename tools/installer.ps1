# Celtas son Gallegos - installer for Age of Empires II HD
# Started by install_mod.bat. Works on Windows PowerShell 5.1 and newer.
#
# What it does
#   Install   : backs up every game file the mod will replace (only the first time, so the
#               backup always holds the ORIGINAL file), then copies the mod over the game.
#   Uninstall : puts the original files back and deletes files the mod added.
#   Status    : shows which mod files are installed, missing or outdated.
#
# The game preloads its data, so Steam workshop mods do not work for this; copying is the way.

param([string]$Action = '', [string]$GamePath = '', [switch]$Yes)

$ErrorActionPreference = 'Stop'
$Repo       = Split-Path -Parent $PSScriptRoot
$ModRes     = Join-Path $Repo 'resources'
$BackupRoot = Join-Path $Repo 'backup_original'
$BackupRes  = Join-Path $BackupRoot 'resources'
$AddedList  = Join-Path $BackupRoot 'added_files.txt'
$LogFile    = Join-Path $BackupRoot 'install_log.txt'
$GameCfg    = Join-Path $PSScriptRoot 'game_path.txt'

function Write-Title($t) { Write-Host ''; Write-Host "== $t ==" -ForegroundColor Cyan }
function Write-Ok($t)    { Write-Host $t -ForegroundColor Green }
function Write-Warn($t)  { Write-Host $t -ForegroundColor Yellow }
function Write-Bad($t)   { Write-Host $t -ForegroundColor Red }

function Test-Game($p) {
    return ($p -and (Test-Path -LiteralPath (Join-Path $p 'resources\_common\drs')))
}

function Find-Game {
    if (Test-Path -LiteralPath $GameCfg) {
        $p = (Get-Content -LiteralPath $GameCfg -Raw).Trim()
        if (Test-Game $p) { return $p }
    }
    # Old behaviour: the mod folder sits 4 levels below steamapps\common
    $rel = [IO.Path]::GetFullPath((Join-Path $Repo '..\..\..\..\common\Age2HD'))
    if (Test-Game $rel) { return $rel }

    $libs = New-Object System.Collections.Generic.List[string]
    foreach ($k in 'HKCU:\Software\Valve\Steam', 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam') {
        try {
            $item = Get-ItemProperty -Path $k -ErrorAction Stop
            if ($item.SteamPath)   { $libs.Add(($item.SteamPath -replace '/', '\')) }
            if ($item.InstallPath) { $libs.Add($item.InstallPath) }
        } catch { }
    }
    $libs.Add('C:\Program Files (x86)\Steam'); $libs.Add('C:\Program Files\Steam')
    foreach ($s in @($libs)) {
        $vdf = Join-Path $s 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            foreach ($m in [regex]::Matches((Get-Content -LiteralPath $vdf -Raw), '"path"\s+"([^"]+)"')) {
                $libs.Add(($m.Groups[1].Value -replace '\\\\', '\'))
            }
        }
    }
    foreach ($l in ($libs | Select-Object -Unique)) {
        $p = Join-Path $l 'steamapps\common\Age2HD'
        if (Test-Game $p) { return $p }
    }
    return $null
}

function Ask-Game {
    Write-Warn 'I could not find Age of Empires II HD automatically.'
    while ($true) {
        $p = Read-Host 'Paste the Age2HD folder path (the one containing "resources"), or press Enter to cancel'
        if (-not $p) { return $null }
        $p = $p.Trim('"', ' ')
        if (Test-Game $p) { Set-Content -LiteralPath $GameCfg -Value $p -Encoding UTF8; return $p }
        Write-Bad "That folder has no resources\_common\drs inside. Try again."
    }
}

function Get-Game {
    if ($Action -eq 'auto') {          # never ask questions when started from Steam
        if ($GamePath -and (Test-Game $GamePath)) { return $GamePath }
        return (Find-Game)
    }
    if ($GamePath) {
        if (Test-Game $GamePath) { return $GamePath }
        Write-Bad "-GamePath $GamePath has no resources\_common\drs inside."
        return $null
    }
    $g = Find-Game
    if (-not $g) { $g = Ask-Game }
    return $g
}

function Test-GameRunning {
    $p = Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'AoK HD*' }
    if ($p) {
        Write-Bad 'Age of Empires II HD is running. Close the game first, then try again.'
        return $true
    }
    return $false
}

function Get-ModFiles {
    if (-not (Test-Path -LiteralPath $ModRes)) { return @() }
    return @(Get-ChildItem -LiteralPath $ModRes -Recurse -File | ForEach-Object {
        [pscustomobject]@{ Full = $_.FullName; Rel = $_.FullName.Substring($ModRes.Length).TrimStart('\') }
    })
}

function Read-Added {
    if (Test-Path -LiteralPath $AddedList) { return @(Get-Content -LiteralPath $AddedList | Where-Object { $_ }) }
    return @()
}

function Write-Log($t) {
    New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null
    Add-Content -LiteralPath $LogFile -Value ("{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t)
}

function Same-File($a, $b) {
    if (-not (Test-Path -LiteralPath $b)) { return $false }
    if ((Get-Item -LiteralPath $a).Length -ne (Get-Item -LiteralPath $b).Length) { return $false }
    return (Get-FileHash -LiteralPath $a -Algorithm MD5).Hash -eq (Get-FileHash -LiteralPath $b -Algorithm MD5).Hash
}

# ----------------------------------------------------------------- actions
function Do-Install($game) {
    $gameRes = Join-Path $game 'resources'
    $files = Get-ModFiles
    if ($files.Count -eq 0) { Write-Bad 'The mod has no files in resources\.'; return }
    if (Test-GameRunning) { return }

    $added = New-Object System.Collections.Generic.List[string]
    foreach ($a in (Read-Added)) { $added.Add($a) }
    $toBackup = 0; $new = 0
    foreach ($f in $files) {
        $t = Join-Path $gameRes $f.Rel
        if (Test-Path -LiteralPath $t) {
            if (-not (Test-Path -LiteralPath (Join-Path $BackupRes $f.Rel)) -and -not $added.Contains($f.Rel)) { $toBackup++ }
        } else { $new++ }
    }

    Write-Title 'Install / update'
    Write-Host "Game folder : $game"
    Write-Host "Mod files   : $($files.Count)  ($toBackup originals to back up, $new new files)"
    Write-Host "Backups go  : $BackupRoot"
    if (-not $Yes -and (Read-Host 'Continue? (Y/N)') -notmatch '^[yYsS]') { Write-Warn 'Cancelled.'; return }

    New-Item -ItemType Directory -Force -Path $BackupRes | Out-Null
    $i = 0; $copied = 0; $skipped = 0
    foreach ($f in $files) {
        $i++
        Write-Progress -Activity 'Installing Celtas son Gallegos' -Status $f.Rel -PercentComplete (100 * $i / $files.Count)
        $t = Join-Path $gameRes $f.Rel
        $b = Join-Path $BackupRes $f.Rel
        if (Test-Path -LiteralPath $t) {
            # Back up only once, so the backup is always the untouched original.
            if (-not (Test-Path -LiteralPath $b) -and -not $added.Contains($f.Rel)) {
                New-Item -ItemType Directory -Force -Path (Split-Path -Parent $b) | Out-Null
                Copy-Item -LiteralPath $t -Destination $b -Force
            }
            if (Same-File $f.Full $t) { $skipped++; continue }
        } else {
            if (-not $added.Contains($f.Rel)) { $added.Add($f.Rel) }
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $t) | Out-Null
        }
        Copy-Item -LiteralPath $f.Full -Destination $t -Force
        $copied++
    }
    Write-Progress -Activity 'Installing Celtas son Gallegos' -Completed
    Set-Content -LiteralPath $AddedList -Value $added -Encoding UTF8
    Write-Log "INSTALL to $game : $copied copied, $skipped already up to date"
    Write-Ok "Done! $copied files installed, $skipped were already up to date. Venga, a xogar!"
}

function Do-Uninstall($game) {
    $gameRes = Join-Path $game 'resources'
    if (-not (Test-Path -LiteralPath $BackupRoot)) { Write-Warn 'No backup found - nothing to restore.'; return }
    if (Test-GameRunning) { return }
    $backups = @()
    if (Test-Path -LiteralPath $BackupRes) {
        $backups = @(Get-ChildItem -LiteralPath $BackupRes -Recurse -File)
    }
    $added = Read-Added
    Write-Title 'Uninstall (restore original game files)'
    Write-Host "Restore $($backups.Count) original files and remove $($added.Count) files the mod added."
    if (-not $Yes -and (Read-Host 'Continue? (Y/N)') -notmatch '^[yYsS]') { Write-Warn 'Cancelled.'; return }

    foreach ($b in $backups) {
        $rel = $b.FullName.Substring($BackupRes.Length).TrimStart('\')
        $t = Join-Path $gameRes $rel
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $t) | Out-Null
        Copy-Item -LiteralPath $b.FullName -Destination $t -Force
    }
    foreach ($rel in $added) {
        $t = Join-Path $gameRes $rel
        if (Test-Path -LiteralPath $t) { Remove-Item -LiteralPath $t -Force }
    }
    # The game is original again: keep the old backup under a dated name, just in case.
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $old = Join-Path $Repo ("backup_restored_" + $stamp)
    Write-Log "UNINSTALL from $game : $($backups.Count) restored, $($added.Count) removed"
    Move-Item -LiteralPath $BackupRoot -Destination $old
    Write-Ok "Original game files restored. (The used backup was kept in $old - delete it whenever you like.)"
}

function Do-Status($game) {
    $gameRes = Join-Path $game 'resources'
    Write-Title 'Status'
    Write-Host "Game folder: $game"
    if (Test-Path -LiteralPath $BackupRes) {
        $n = @(Get-ChildItem -LiteralPath $BackupRes -Recurse -File).Count
        Write-Host "Backup     : $n original files saved in backup_original"
    } else { Write-Host 'Backup     : none (mod not installed with this installer yet)' }
    $ok = 0; $out = 0; $missing = 0
    foreach ($f in Get-ModFiles) {
        $t = Join-Path $gameRes $f.Rel
        if (-not (Test-Path -LiteralPath $t)) { $missing++; Write-Host "  not installed : $($f.Rel)" -ForegroundColor DarkGray }
        elseif (Same-File $f.Full $t) { $ok++ }
        else { $out++; Write-Warn "  outdated      : $($f.Rel)" }
    }
    Write-Ok "Installed and up to date: $ok"
    if ($out)     { Write-Warn "Outdated (run Install to update): $out" }
    if ($missing) { Write-Host "Not installed: $missing" }
}

function Do-Shortcut($game) {
    $desk = [Environment]::GetFolderPath('Desktop')
    $lnk = Join-Path $desk 'Celtas son Gallegos.lnk'
    $sh = New-Object -ComObject WScript.Shell
    $sc = $sh.CreateShortcut($lnk)
    $sc.TargetPath = Join-Path $Repo 'install_mod.bat'
    $sc.WorkingDirectory = $Repo
    $exe = Join-Path $game 'AoK HD.exe'
    if (Test-Path -LiteralPath $exe) { $sc.IconLocation = "$exe,0" }
    $sc.Description = 'Instalar / desinstalar Celtas son Gallegos'
    $sc.Save()
    Write-Ok "Acceso directo creado en el escritorio: $lnk"
}

function Show-LaunchOption {
    $bat = Join-Path $Repo 'install_mod.bat'
    $line = '"' + $bat + '" auto %command%'
    Write-Title 'Instalar automaticamente al darle a JUGAR en Steam'
    Write-Host '1. En Steam: clic derecho en Age of Empires II (2013) > Propiedades'
    Write-Host '2. En "Opciones de lanzamiento" pega esta linea (ya esta copiada al portapapeles):'
    Write-Host ''
    Write-Host "   $line" -ForegroundColor Yellow
    Write-Host ''
    Write-Host 'Cada vez que juegues, el mod se instala/actualiza solo (tarda un segundo) y arranca el juego.'
    Write-Host 'Para quitarlo, borra esa linea y usa la opcion 2 (desinstalar).'
    try { Set-Clipboard -Value $line } catch { }
}

# -------------------------------------------------------------------- menu
try { $Host.UI.RawUI.WindowTitle = 'Celtas son Gallegos - installer' } catch { }
Write-Host ''
Write-Host '  ==============================================' -ForegroundColor Cyan
Write-Host '     C E L T A S   S O N   G A L L E G O S' -ForegroundColor Cyan
Write-Host '  ==============================================' -ForegroundColor Cyan
Write-Host '     Age of Empires II HD mod - by Javi el fodechincho'

$game = Get-Game
if (-not $game) {
    if ($Action -eq 'auto') { exit 0 }   # Steam start: just launch the game
    Write-Bad 'No game folder - nothing to do.'; exit 1
}

if ($Action) {
    switch ($Action.ToLower()) {
        'install'   { Do-Install $game }
        'uninstall' { Do-Uninstall $game }
        'status'    { Do-Status $game }
        'auto'      { $script:Yes = $true
                      if (Test-GameRunning) { exit 0 }
                      Do-Install $game }
        default     { Write-Bad "Unknown action $Action (use install, uninstall, status or auto)" }
    }
    exit 0
}

while ($true) {
    Write-Host ''
    Write-Host "Game: $game" -ForegroundColor DarkGray
    Write-Host '  1) Install / update the mod (backs up originals first)'
    Write-Host '  2) Uninstall - restore the original game files'
    Write-Host '  3) Status - what is installed'
    Write-Host '  4) Open SLP Studio (graphics viewer/editor)'
    Write-Host '  5) Change game folder'
    Write-Host '  6) Create a desktop shortcut'
    Write-Host '  7) Install automatically every time you press PLAY in Steam'
    Write-Host '  Q) Quit'
    $c = Read-Host 'Choose'
    try {
        switch ($c.ToUpper()) {
            '1' { Do-Install $game }
            '2' { Do-Uninstall $game }
            '3' { Do-Status $game }
            '4' { Start-Process -FilePath (Join-Path $PSScriptRoot 'run_slp_studio.bat') -WorkingDirectory $PSScriptRoot }
            '5' { if (Test-Path -LiteralPath $GameCfg) { Remove-Item -LiteralPath $GameCfg }
                  $g = Ask-Game; if ($g) { $game = $g } }
            '6' { Do-Shortcut $game }
            '7' { Show-LaunchOption }
            'Q' { exit 0 }
            default { Write-Warn 'Pick 1-7 or Q.' }
        }
    } catch {
        Write-Bad "Something went wrong: $($_.Exception.Message)"
    }
}
