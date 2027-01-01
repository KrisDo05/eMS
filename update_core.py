"""Release validation and safe installer independent of the GUI."""
import os
import hashlib
import json
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

API = "https://api.github.com/repos/KrisDo05/eMS/releases/latest"

def read(url):
    with urlopen(Request(url, headers={"User-Agent":"eMS-Updater","Accept":"application/vnd.github+json" if url==API else "*/*"}),timeout=12 if url==API else 60) as response:
        if url==API:
            data=response.read(2*1024*1024+1)
            if len(data)>2*1024*1024:raise ValueError("Release response is too large")
            return data
        return response.read()

def version(s):
    if not isinstance(s,str) or not re.fullmatch(r"v?\d+\.\d+\.\d+",s):
        raise ValueError("Unsupported release tag")
    return tuple(map(int,s.lstrip("v").split(".")))

def asset_url(url,name,tag):
    expected=f"https://github.com/KrisDo05/eMS/releases/download/{tag}/{name}"
    if url!=expected:
        raise ValueError("Unexpected release asset URL")
    return url

def latest_release():
    try:
        result=json.loads(read(API))
    except HTTPError as exc:
        if exc.code==404: return None
        raise
    if not isinstance(result,dict):
        raise ValueError("Invalid release response")
    if result.get("draft") or result.get("prerelease"):
        return None
    version(result.get("tag_name"))
    return result

@dataclass(frozen=True)
class VerifiedDownload:
    path: Path
    sha256: str

def download_verified_release(release,current_version):
    if release.get("draft") or release.get("prerelease") or version(release["tag_name"])<=version(current_version):
        raise ValueError("No newer stable release")
    tag=release["tag_name"]
    assets={item["name"]:item["browser_download_url"] for item in release["assets"]}
    exe_url=asset_url(assets["eMS.exe"],"eMS.exe",tag)
    hash_url=asset_url(assets["eMS.exe.sha256"],"eMS.exe.sha256",tag)
    fields=read(hash_url).decode("ascii").split()
    expected=fields[0].lower() if fields else ""
    if not re.fullmatch(r"[0-9a-f]{64}",expected):
        raise ValueError("Checksum mismatch")
    payload=read(exe_url)
    if hashlib.sha256(payload).hexdigest()!=expected:
        raise ValueError("Checksum mismatch")
    target=Path(tempfile.mkdtemp(prefix="ems-update-"))/"eMS.exe"
    target.write_bytes(payload)
    return VerifiedDownload(target,expected)

def download_release(release,current_version):
    return download_verified_release(release,current_version).path

def installer_environment():
    """A restarted frozen executable must have a fresh bootloader environment."""
    env={k:v for k,v in os.environ.items() if k.upper()!="PSMODULEPATH"}
    env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
    return env

# Destination staging is on the same volume as the existing executable.
# File.Replace atomically swaps an existing file; keep a unique backup.
# Wait/retry accounts for the PyInstaller parent process releasing its handle.
INSTALL_SCRIPT = r"""param($old,$new,$parentId,$expectedHash,[switch]$smokeTest)
$ErrorActionPreference = 'Stop'
$log = $old + '.update.log'
$backup = $old + '.bak.' + [Guid]::NewGuid().ToString('N')
$pending = $old + '.pending.' + [Guid]::NewGuid().ToString('N')
$rejected = $old + '.rejected.' + [Guid]::NewGuid().ToString('N')
$swapped = $false
function Write-Log($message) {
    try { Add-Content -LiteralPath $log -Value ((Get-Date -Format s) + ' ' + $message) -Encoding UTF8 } catch {}
}
function Start-App {
    # Required by PyInstaller for a new onefile process at the same EXE path.
    $env:PYINSTALLER_RESET_ENVIRONMENT = '1' 
    if ($smokeTest) { return Start-Process -FilePath $old -ArgumentList '--smoke-test' -PassThru }
    return Start-Process -FilePath $old -PassThru
}
try {
    if ((Get-FileHash -LiteralPath $new -Algorithm SHA256).Hash.ToLower() -ne $expectedHash) { throw 'Checksum mismatch' }
    Wait-Process -Id $parentId -Timeout 60 -ErrorAction SilentlyContinue
    if (Get-Process -Id $parentId -ErrorAction SilentlyContinue) { throw 'Previous app is still running.' }
    Copy-Item -LiteralPath $new -Destination $pending
    if ((Get-FileHash -LiteralPath $pending -Algorithm SHA256).Hash.ToLower() -ne $expectedHash) { throw 'Checksum mismatch' }
    for ($i=0; $i -lt 30; $i++) {
        try {
            [System.IO.File]::Replace($pending,$old,$backup)
            $swapped = $true
            break
        } catch {
            if ($i -eq 29) { throw }
            Start-Sleep -Milliseconds 500
        }
    }
    $app = Start-App
    if ($smokeTest) {
        if (-not $app.WaitForExit(120000)) { Stop-Process -Id $app.Id -Force; throw 'Updated application timed out.' }
        if ($app.ExitCode -ne 0) { throw ('Updated application failed: ' + $app.ExitCode) }
    } else {
        Start-Sleep -Seconds 5
        $app.Refresh()
        if ($app.HasExited -and $app.ExitCode -ne 0) { throw ('Updated application failed: ' + $app.ExitCode) }
    }
    Write-Log 'Update installed; previous executable retained.'
    exit 0
} catch {
    Write-Log ('Update failed: ' + $_.Exception.Message)
    try {
        if ($swapped) {
            for ($i=0; $i -lt 30; $i++) {
                try { [System.IO.File]::Replace($backup,$old,$rejected); break }
                catch { if ($i -eq 29) { throw }; Start-Sleep -Milliseconds 500 }
            }
            Write-Log 'Rolled back to previous executable.'
        }
        if (-not $smokeTest -and (Test-Path -LiteralPath $old) -and -not (Get-Process -Id $parentId -ErrorAction SilentlyContinue)) { Start-App | Out-Null }
    } catch { Write-Log ('Recovery failed: ' + $_.Exception.Message) }
    exit 1
} finally {
    Remove-Item -LiteralPath $pending -Force -ErrorAction SilentlyContinue
}
"""
