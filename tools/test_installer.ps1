# Self-test for installer.ps1. Uses a COPY of the mod and a FAKE game folder in %TEMP%.
# Your real game and this repository are never touched.
$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
$Root = Join-Path $env:TEMP ('csg_installer_test_' + (Get-Date -Format 'HHmmss'))
$TestRepo = Join-Path $Root 'repo'
$Game = Join-Path $Root 'Age2HD'
$fails = 0
function Check($ok, $msg) {
    if ($ok) { Write-Host "  PASS  $msg" -ForegroundColor Green }
    else     { Write-Host "  FAIL  $msg" -ForegroundColor Red; $script:fails++ }
}
function Run($action) {
    $out = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $TestRepo 'tools\installer.ps1') `
             -Action $action -GamePath $Game -Yes 2>&1 | Out-String
    return $out
}
function Hash($p) { (Get-FileHash -LiteralPath $p -Algorithm MD5).Hash }

Write-Host "Test folder: $Root"
# 1. copy the mod (resources + tools only)
New-Item -ItemType Directory -Force -Path $TestRepo | Out-Null
Copy-Item -Recurse -LiteralPath (Join-Path $Repo 'resources') -Destination $TestRepo
Copy-Item -Recurse -LiteralPath (Join-Path $Repo 'tools') -Destination $TestRepo
Remove-Item -LiteralPath (Join-Path $TestRepo 'tools\game_path.txt') -ErrorAction SilentlyContinue

# 2. fake game: every 2nd mod file exists as an "original", plus one file the mod never touches
$modRes = Join-Path $TestRepo 'resources'
$files = @(Get-ChildItem -LiteralPath $modRes -Recurse -File | ForEach-Object { $_.FullName.Substring($modRes.Length).TrimStart('\') })
$existing = @(); $new = @()
for ($i = 0; $i -lt $files.Count; $i++) {
    if ($i % 2 -eq 0) { $existing += $files[$i] } else { $new += $files[$i] }
}
New-Item -ItemType Directory -Force -Path (Join-Path $Game 'resources\_common\drs') | Out-Null
foreach ($rel in $existing) {
    $t = Join-Path $Game "resources\$rel"
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $t) | Out-Null
    Set-Content -LiteralPath $t -Value "ORIGINAL $rel"
}
$untouched = Join-Path $Game 'resources\_common\drs\graphics\9999_original_only.slp'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $untouched) | Out-Null
Set-Content -LiteralPath $untouched -Value 'NOT PART OF THE MOD'
$origHash = @{}
foreach ($rel in $existing) { $origHash[$rel] = Hash (Join-Path $Game "resources\$rel") }
Write-Host "Mod files: $($files.Count)  (fake originals: $($existing.Count), new: $($new.Count))"

# 3. install
Write-Host "`n[install]"
$o = Run 'install'
$allInstalled = $true
foreach ($rel in $files) {
    $t = Join-Path $Game "resources\$rel"
    if (-not (Test-Path -LiteralPath $t) -or (Hash $t) -ne (Hash (Join-Path $modRes $rel))) { $allInstalled = $false; Write-Host "     not installed: $rel" }
}
Check $allInstalled 'every mod file is in the game folder'
$bk = Join-Path $TestRepo 'backup_original\resources'
$backupOk = $true
foreach ($rel in $existing) {
    $b = Join-Path $bk $rel
    if (-not (Test-Path -LiteralPath $b) -or (Hash $b) -ne $origHash[$rel]) { $backupOk = $false; Write-Host "     bad backup: $rel" }
}
Check $backupOk 'every replaced original was backed up unchanged'
$added = @(Get-Content -LiteralPath (Join-Path $TestRepo 'backup_original\added_files.txt') | Where-Object { $_ })
Check ($added.Count -eq $new.Count) "added_files.txt lists the $($new.Count) new files"
Check ((Get-Content -LiteralPath $untouched) -eq 'NOT PART OF THE MOD') 'unrelated game file untouched'

# 4. install again: backups must still be the originals
Write-Host "`n[install again]"
$o2 = Run 'install'
$backupOk2 = $true
foreach ($rel in $existing) { if ((Hash (Join-Path $bk $rel)) -ne $origHash[$rel]) { $backupOk2 = $false } }
Check $backupOk2 'second install keeps the original backups'
Check ($o2 -match '0 files installed') 'second install skips files that are already up to date'

# 4b. auto mode (what Steam runs before the game): must not ask anything and change nothing now
Write-Host "`n[auto]"
$o5 = Run 'auto'
$backupOk3 = $true
foreach ($rel in $existing) { if ((Hash (Join-Path $bk $rel)) -ne $origHash[$rel]) { $backupOk3 = $false } }
Check ($o5 -match '0 files installed') 'auto mode runs without questions and skips up-to-date files'
Check $backupOk3 'auto mode keeps the original backups'

# 5. status
Write-Host "`n[status]"
$o3 = Run 'status'
Check ($o3 -match "Installed and up to date: $($files.Count)") 'status reports everything up to date'

# 6. uninstall
Write-Host "`n[uninstall]"
$o4 = Run 'uninstall'
$restored = $true
foreach ($rel in $existing) { if ((Hash (Join-Path $Game "resources\$rel")) -ne $origHash[$rel]) { $restored = $false; Write-Host "     not restored: $rel" } }
Check $restored 'originals restored'
$gone = $true
foreach ($rel in $new) { if (Test-Path -LiteralPath (Join-Path $Game "resources\$rel")) { $gone = $false; Write-Host "     still there: $rel" } }
Check $gone 'files added by the mod were removed'
Check (-not (Test-Path -LiteralPath (Join-Path $TestRepo 'backup_original'))) 'backup folder moved aside after restore'
Check ((Get-Content -LiteralPath $untouched) -eq 'NOT PART OF THE MOD') 'unrelated game file still untouched'

Write-Host ''
if ($fails -eq 0) {
    Write-Host 'ALL TESTS PASSED' -ForegroundColor Green
    Remove-Item -Recurse -Force -LiteralPath $Root
} else {
    Write-Host "$fails TEST(S) FAILED - test files kept in $Root" -ForegroundColor Red
    Write-Host '--- installer output (first install) ---'; Write-Host $o
    Write-Host '--- installer output (uninstall) ---'; Write-Host $o4
}
