import sys, json, hashlib, tempfile, subprocess, os, re
from urllib.error import HTTPError
from pathlib import Path
from urllib.request import Request, urlopen
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QMessageBox
from project_core import VERSION
from i18n import tr

API = "https://api.github.com/repos/KrisDo05/eMS/releases/latest"
def read(url):
    with urlopen(Request(url,headers={"User-Agent":"eMS-Updater"}),timeout=30) as r:
        return r.read()
def version(s):
    if not re.fullmatch(r"v?\d+\.\d+\.\d+",s):
        raise ValueError("Unsupported release tag")
    return tuple(map(int,s.lstrip("v").split(".")))
def asset_url(url, name, tag):
    expected=f"https://github.com/KrisDo05/eMS/releases/download/{tag}/{name}"
    if url != expected: raise ValueError("Unexpected release asset URL")
    return url
class UpdateWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    def __init__(self, release=None):
        super().__init__(); self.release=release
    def run(self):
        try:
            if self.release is None:
                try: self.ready.emit(json.loads(read(API)))
                except HTTPError as exc:
                    if exc.code==404: self.ready.emit(None)
                    else: raise
                return
            assets={a["name"]:a["browser_download_url"] for a in self.release["assets"]}
            tag=self.release["tag_name"]
            payload=read(asset_url(assets["eMS.exe"],"eMS.exe",tag))
            expected=read(asset_url(assets["eMS.exe.sha256"],"eMS.exe.sha256",tag)).decode().split()[0].lower()
            if not re.fullmatch(r"[0-9a-f]{64}",expected) or hashlib.sha256(payload).hexdigest()!=expected: raise ValueError("Checksum mismatch")
            folder=Path(tempfile.mkdtemp(prefix="ems-update-"))
            target=folder/"eMS.exe"; target.write_bytes(payload)
            self.ready.emit(target)
        except Exception as e: self.failed.emit(str(e))
def install(path):
    exe=Path(sys.executable)
    if not getattr(sys,"frozen",False): raise RuntimeError("Install the packaged eMS.exe first.")
    script=path.parent/"install.ps1"
    script.write_text("""param($old,$new,$parentId)
$ErrorActionPreference = 'Stop'
Wait-Process -Id $parentId -Timeout 60 -ErrorAction SilentlyContinue
$backup = $old + '.bak'
try {
 Copy-Item -LiteralPath $old -Destination $backup -Force
 Copy-Item -LiteralPath $new -Destination $old -Force
 Start-Process -FilePath $old
} catch {
 if (Test-Path -LiteralPath $backup) { Copy-Item -LiteralPath $backup -Destination $old -Force }
 Start-Process -FilePath $old
 throw
}
""",encoding="utf-8")
    subprocess.Popen(["powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-File",str(script),str(exe),str(path),str(os.getpid())],creationflags=subprocess.CREATE_NEW_CONSOLE)
def check(window, silent=False):
    if any(worker is not None and worker.isRunning() for worker in (getattr(window,"update_worker",None),getattr(window,"download_worker",None))): return
    def failure(msg):
        if not silent: QMessageBox.warning(window,tr("System update"),tr(msg))
    def found(release):
        try:
            if release is None:
                if not silent: QMessageBox.information(window,tr("System update"),tr("No stable release has been published yet."))
                return
            if release.get("draft") or release.get("prerelease"): return
            tag=release["tag_name"]
            if version(tag)<=version(VERSION):
                if not silent: QMessageBox.information(window,tr("System update"),tr("You are up to date: {version}",version=VERSION))
                return
            if not getattr(sys,"frozen",False):
                QMessageBox.information(window,tr("System update"),tr("New release {tag} available. Download eMS.exe from GitHub Releases to enable in-app updates.",tag=tag)); return
            if QMessageBox.question(window,tr("System update"),tr("Current: {version}\nLatest: {tag}\nDownload and install?",version=VERSION,tag=tag))!=QMessageBox.StandardButton.Yes: return
            worker=UpdateWorker(release); window.download_worker=worker
            def downloaded(path):
                try: install(path); window.close()
                except Exception as e: QMessageBox.warning(window,tr("System update"),tr(str(e)))
            worker.ready.connect(downloaded); worker.failed.connect(lambda msg: QMessageBox.warning(window,tr("Download failed"),tr(msg))); worker.start()
        except Exception as e: failure(str(e))
    worker=UpdateWorker(); window.update_worker=worker
    worker.ready.connect(found); worker.failed.connect(failure); worker.start()
