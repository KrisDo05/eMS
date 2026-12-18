import sys, json, hashlib, tempfile, subprocess, os
from pathlib import Path
from urllib.request import Request, urlopen
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QMessageBox
from project_core import VERSION

API = "https://api.github.com/repos/KrisDo05/eMS/releases/latest"
def read(url):
    with urlopen(Request(url,headers={"User-Agent":"eMS-Updater"}),timeout=30) as r:
        return r.read()
def version(s):
    return tuple(map(int,s.lstrip("v").split(".")))
class UpdateWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    def __init__(self, release=None):
        super().__init__(); self.release=release
    def run(self):
        try:
            if self.release is None:
                self.ready.emit(json.loads(read(API))); return
            assets={a["name"]:a["browser_download_url"] for a in self.release["assets"]}
            payload=read(assets["eMS.exe"])
            expected=read(assets["eMS.exe.sha256"]).decode().split()[0].lower()
            if hashlib.sha256(payload).hexdigest()!=expected: raise ValueError("Checksum mismatch")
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
    if getattr(window,"update_worker",None) and window.update_worker.isRunning(): return
    def failure(msg):
        if not silent: QMessageBox.warning(window,"System update",msg)
    def found(release):
        try:
            tag=release["tag_name"]
            if version(tag)<=version(VERSION):
                if not silent: QMessageBox.information(window,"System update","You are up to date: "+VERSION)
                return
            if not getattr(sys,"frozen",False):
                QMessageBox.information(window,"System update","New release "+tag+" available. Download eMS.exe from GitHub Releases to enable in-app updates."); return
            if QMessageBox.question(window,"System update","Current: "+VERSION+"\\nLatest: "+tag+"\\nDownload and install?")!=QMessageBox.StandardButton.Yes: return
            worker=UpdateWorker(release); window.download_worker=worker
            def downloaded(path):
                try: install(path); window.close()
                except Exception as e: QMessageBox.warning(window,"System update",str(e))
            worker.ready.connect(downloaded); worker.failed.connect(lambda msg: QMessageBox.warning(window,"Download failed",msg)); worker.start()
        except Exception as e: failure(str(e))
    worker=UpdateWorker(); window.update_worker=worker
    worker.ready.connect(found); worker.failed.connect(failure); worker.start()
