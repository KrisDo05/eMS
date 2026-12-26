from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox
from guide_core import materialize_guide
from i18n import tr

def launch_pdf(path):
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))

def open_guide(parent):
    try:
        path=materialize_guide()
        if not launch_pdf(path):
            QMessageBox.warning(parent,tr("User Guide"),tr("Windows could not open the PDF. Open this saved file manually:\n{path}",path=str(path)))
        return path
    except (OSError,ValueError) as exc:
        QMessageBox.warning(parent,tr("User Guide"),tr(str(exc)))
        return None
