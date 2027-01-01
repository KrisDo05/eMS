import sys, json, hashlib, subprocess, os, shutil
from pathlib import Path
from PySide6.QtCore import QThread, Signal, QObject, QUrl
from PySide6.QtWidgets import QMessageBox
from PySide6.QtGui import QDesktopServices
import project_core
from project_core import VERSION
from i18n import tr

from update_core import latest_release, download_verified_release, version, INSTALL_SCRIPT, installer_environment
from notification_core import parse_release, NoticePolicy, NOTICE_KEY

class UpdateWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    def __init__(self, release=None):
        super().__init__(); self.release=release
    def run(self):
        try:
            self.ready.emit(latest_release() if self.release is None else download_verified_release(self.release,VERSION))
        except Exception as e:
            self.failed.emit(str(e))

def install(path, smoke_test=False, expected_hash=None):
    exe=Path(sys.executable)
    if not getattr(sys,"frozen",False): raise RuntimeError("Install the packaged eMS.exe first.")
    script=path.parent/"install.ps1"
    script.write_text(INSTALL_SCRIPT,encoding="utf-8")
    checksum=hashlib.sha256(path.read_bytes()).hexdigest()
    if expected_hash is not None and checksum!=expected_hash:raise ValueError("Checksum mismatch")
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

def edition():
    if not getattr(sys,"frozen",False):return "source"
    if Path(getattr(sys,"_MEIPASS","")).resolve().parent==Path(sys.executable).resolve().parent:return "portable"
    return "exe"


class UpdateController(QObject):
    """Checks in the background. Only explicit UI actions download or install."""
    changed=Signal()

    def __init__(self,window,*,current=VERSION,mode=None):
        super().__init__(window);self.window=window;self.current=current;self.mode=mode or edition()
        self.phase="idle";self.notice=None;self.release=None;self.receipt=None;self.error="";self.pref_error=""
        self.worker=None;self.installing=False
        try:
            cfg=json.loads(project_core.CONFIG.read_text(encoding="utf-8"))
            self.policy=NoticePolicy.from_dict(cfg.get(NOTICE_KEY) if isinstance(cfg,dict) else None)
        except (OSError,ValueError):self.policy=NoticePolicy()

    @property
    def busy(self):
        return self.worker is not None and self.worker.isRunning()

    @property
    def newer(self):
        return self.notice is not None and version(self.notice.tag)>version(self.current)

    @property
    def unread(self):
        return self.newer and self.policy.unread(self.notice.tag)

    @property
    def package(self):
        return "eMS-portable.zip" if self.mode=="portable" else "eMS.exe"

    @property
    def available(self):
        return self.newer and self.notice.package_ready(self.package) and self.phase not in ("checking","error","downloading") and not self.busy

    def _persist(self):
        try:project_core.save_preferences(**{NOTICE_KEY:self.policy.as_dict()});self.pref_error=""
        except (OSError,ValueError) as exc:self.pref_error=str(exc)

    def mark_read(self,emit=True):
        if self.unread:
            self.policy.mark_read(self.notice.tag);self._persist()
            if emit:self.changed.emit()

    def remind_later(self):
        if self.newer and not self.busy:
            self.discard_download(emit=False)
            self.policy.remind(self.notice.tag);self._persist();self.changed.emit()

    def skip_release(self):
        if self.newer and not self.busy:
            self.discard_download(emit=False)
            self.policy.skip(self.notice.tag);self._persist();self.changed.emit()

    def request_check(self):
        if self.busy or self.receipt is not None or self.installing:return
        self.phase="checking";self.error="";self.changed.emit()
        self._start(UpdateWorker(),self.accept_release)

    def _start(self,worker,ready):
        self.worker=worker
        worker.ready.connect(ready);worker.failed.connect(self._failed)
        worker.finished.connect(self._finished);worker.start()

    def accept_release(self,release):
        try:
            notice=parse_release(release) if release is not None else None
            self.notice=notice;self.release=release if notice is not None else None
            self.phase="ready" if notice else "no_release";self.error=""
        except (ValueError,TypeError,KeyError) as exc:self.phase="error";self.error=str(exc)
        self.changed.emit()

    def _failed(self,message):
        self.phase="error";self.error=message;self.changed.emit()

    def _finished(self):
        self.worker=None;self.changed.emit()

    def open_release(self):
        if self.notice is not None:
            QDesktopServices.openUrl(QUrl(self.notice.url))

    def request_download(self):
        if not self.available or self.receipt is not None:return
        if self.mode!="exe":
            self.open_release();return
        self.phase="downloading";self.error="";self.changed.emit()
        self._start(UpdateWorker(self.release),self._downloaded)

    def _downloaded(self,receipt):
        self.receipt=receipt;self.phase="downloaded";self.error="";self.changed.emit()

    def discard_download(self,emit=True):
        if self.receipt is not None and not self.installing and not self.busy:
            # The only removable folder is the private temp directory made by the updater.
            folder=self.receipt.path.parent
            if folder.name.startswith("ems-update-"):
                shutil.rmtree(folder,ignore_errors=True)
            self.receipt=None;self.phase="ready"
            if emit:self.changed.emit()

    def request_install(self):
        if self.receipt is None or self.busy or self.installing:return
        if QMessageBox.question(self.window,tr("System update"),tr("Install the verified update and restart eMS now? Save your work first."))!=QMessageBox.StandardButton.Yes:return
        try:
            install(self.receipt.path,expected_hash=self.receipt.sha256)
            self.installing=True;self.window.close()
        except Exception as exc:
            self.error=str(exc);self.phase="error";self.changed.emit()

def check(window,silent=False):
    """Compatibility entry point; checks never trigger download or modal update prompts."""
    if not silent and hasattr(window,"open_notifications"):window.open_notifications(refresh=True)
    elif hasattr(window,"updates"):window.updates.request_check()
