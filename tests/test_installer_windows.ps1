param([Parameter(Mandatory=$true)][string]$NewExe,[Parameter(Mandatory=$true)][string]$OldExe)
$ErrorActionPreference = 'Stop'
$NewExe = (Resolve-Path $NewExe).Path
$OldExe = (Resolve-Path $OldExe).Path
$root = Join-Path $env:RUNNER_TEMP ('ems-update-test-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
$env:QT_QPA_PLATFORM = 'offscreen'
$oldHash = (Get-FileHash -LiteralPath $OldExe -Algorithm SHA256).Hash
$newHash = (Get-FileHash -LiteralPath $NewExe -Algorithm SHA256).Hash
$installer = Join-Path $root 'install.ps1'
python -c "from update_core import INSTALL_SCRIPT; from pathlib import Path; import sys; Path(sys.argv[1]).write_text(INSTALL_SCRIPT, encoding='utf-8')" $installer
if ($LASTEXITCODE -ne 0) { throw 'Could not prepare installer script' }
function Stop-TestApp([string]$path) {
    Get-Process -Name eMS -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $path } | Stop-Process -Force -ErrorAction SilentlyContinue
}
function Assert-Hash([string]$path,[string]$expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) { throw ('Unexpected hash for ' + $path) }
}
try {
    # Upgrade from previous stable using the improved installer from a clean shell.
    $legacy = Join-Path $root 'legacy'
    New-Item -ItemType Directory -Path $legacy | Out-Null
    $legacyExe = Join-Path $legacy 'eMS.exe'
    Copy-Item -LiteralPath $OldExe -Destination $legacyExe
    $previous = Start-Process -FilePath $legacyExe -ArgumentList '--smoke-test' -PassThru
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer $legacyExe $NewExe $previous.Id ($newHash.ToLower())
    if ($LASTEXITCODE -ne 0) { throw 'previous stable installer failed' }
    Assert-Hash $legacyExe $newHash
    $legacyBackup = @(Get-ChildItem -LiteralPath $legacy -Filter 'eMS.exe.bak.*')
    if ($legacyBackup.Count -ne 1) { throw 'Expected one previous stable backup' }
    Assert-Hash $legacyBackup[0].FullName $oldHash
    $started = $false
    for ($i=0; $i -lt 40; $i++) {
        $apps = @(Get-Process -Name eMS -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $legacyExe })
        if ($apps.Count -gt 0) { $started=$true; break }
        Start-Sleep -Milliseconds 500
    }
    if (-not $started) { throw 'Updated EXE was not restarted' }
    Stop-TestApp $legacyExe
    Write-Output 'Stable previous stable installer replacement, backup, restart: PASS'

    # The improved installer verifies hash and runs the packaged app in self-test mode.
    $modern = Join-Path $root 'modern'
    New-Item -ItemType Directory -Path $modern | Out-Null
    $modernExe = Join-Path $modern 'eMS.exe'
    Copy-Item -LiteralPath $OldExe -Destination $modernExe
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer $modernExe $NewExe 2147483647 ($newHash.ToLower()) -smokeTest
    if ($LASTEXITCODE -ne 0) { Get-Content ($modernExe+'.update.log') -ErrorAction SilentlyContinue; throw 'Improved installer failed' }
    Assert-Hash $modernExe $newHash
    $backup = @(Get-ChildItem -LiteralPath $modern -Filter 'eMS.exe.bak.*')
    if ($backup.Count -ne 1) { throw 'Expected one previous executable backup' }
    Assert-Hash $backup[0].FullName $oldHash
    Write-Output 'New installer verified replacement and packaged smoke test: PASS'

    # True frozen-to-frozen handoff: updater runs INSIDE onefile, not from the CI shell.
    $frozen = Join-Path $root 'frozen-handoff'
    New-Item -ItemType Directory -Path $frozen | Out-Null
    $frozenExe = Join-Path $frozen 'eMS.exe'
    Copy-Item -LiteralPath $OldExe -Destination $frozenExe
    $payloadDir = Join-Path $root 'payload'
    New-Item -ItemType Directory -Path $payloadDir | Out-Null
    $payload = Join-Path $payloadDir 'eMS.exe'
    Copy-Item -LiteralPath $NewExe -Destination $payload
    $trigger = Start-Process -FilePath $frozenExe -ArgumentList @('--update-restart-test', ('"' + $payload + '"')) -PassThru -Wait
    if ($trigger.ExitCode -ne 0) { throw 'Frozen updater could not start installer' }
    $finished = $false
    for ($i=0; $i -lt 180; $i++) {
        if (Test-Path -LiteralPath ($frozenExe+'.update.log')) {
            $lines = Get-Content -LiteralPath ($frozenExe+'.update.log')
            if ($lines -match 'Update failed:') { throw ($lines -join '; ') }
            if ($lines -match 'Update installed;') { $finished=$true; break }
        }
        Start-Sleep -Seconds 1
    }
    if (-not $finished) { throw 'Frozen-to-frozen installer never completed' }
    Assert-Hash $frozenExe $newHash
    $frozenBackup = @(Get-ChildItem -LiteralPath $frozen -Filter 'eMS.exe.bak.*')
    if ($frozenBackup.Count -ne 1) { throw 'Frozen handoff backup missing' }
    Assert-Hash $frozenBackup[0].FullName $oldHash
    Write-Output 'Frozen onefile updater -> installer -> fresh onefile process: PASS'

    # Valid checksum, invalid executable: startup must fail and restore the previous EXE.
    $broken = Join-Path $root 'broken.exe'
    Set-Content -LiteralPath $broken -Value 'not an executable' -Encoding ascii
    $brokenHash = (Get-FileHash -LiteralPath $broken -Algorithm SHA256).Hash.ToLower()
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer $modernExe $broken 2147483647 $brokenHash -smokeTest
    if ($LASTEXITCODE -eq 0) { throw 'Broken EXE should fail' }
    Get-Content ($modernExe+'.update.log')
    Assert-Hash $modernExe $newHash
    Write-Output 'Automatic rollback after failed startup: PASS'
} finally {
    if ($legacyExe) { Stop-TestApp $legacyExe }
    if ($modernExe) { Stop-TestApp $modernExe }
    if ($frozenExe) { Stop-TestApp $frozenExe }
    Start-Sleep -Seconds 1
    Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue
}

# The deliberately invalid EXE exited 1; all assertions above succeeded.
exit 0
