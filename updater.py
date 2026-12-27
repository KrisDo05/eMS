import sys, json, hashlib, tempfile, subprocess, os, re
from urllib.error import HTTPError
from pathlib import Path
from urllib.request import Request, urlopen
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QMessageBox
from project_core import VERSION
from i18n import tr

from update_core import latest_release, download_release, version, INSTALL_SCRIPT, installer_environment

class UpdateWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    def __init__(self, release=None):
        super().__init__(); self.release=release
    def run(self):
        try:
            self.ready.emit(latest_release() if self.release is None else download_release(self.release,VERSION))
        except Exception as e:
            self.failed.emit(str(e))

def install(path, smoke_test=False):
    exe=Path(sys.executable)
    if not getattr(sys,"frozen",False): raise RuntimeError("Install the packaged eMS.exe first.")
    script=path.parent/"install.ps1"
    script.write_text(INSTALL_SCRIPT,encoding="utf-8")
    checksum=hashlib.sha256(path.read_bytes()).hexdigest()
    powershell=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    args=[str(powershell),"-NoProfile","-ExecutionPolicy","Bypass","-File",str(script),str(exe),str(path),str(os.getpid()),checksum]
    if smoke_test: args.append("-smokeTest")
    # PyInstaller changes DLL search directory; external system tools must not inherit it.
    import ctypes
    kernel=ctypes.windll.kernel32
    if not kernel.SetDllDirectoryW(None):
        raise ctypes.WinError()
    try:
        subprocess.Popen(args,creationflags=subprocess.CREATE_NEW_CONSOLE,env=installer_environment())
    finally:
        kernel.SetDllDirectoryW(str(sys._MEIPASS))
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
            if getattr(sys,"frozen",False) and Path(getattr(sys,"_MEIPASS","")).resolve().parent==Path(sys.executable).resolve().parent:
                if not silent: QMessageBox.information(window,tr("System update"),tr("Portable edition: download the new portable ZIP from GitHub Releases and extract to a new folder."))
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
