"""Small site management dialog; no separate reports are required per engineer."""
import os
from pathlib import Path

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QScrollArea, QWidget,
    QLabel, QLineEdit, QPlainTextEdit, QDateEdit, QPushButton, QMessageBox,
)

from project_core import ensure_site_management, project_profile, GUIDE_PROFILE, SITE_FEEDBACK
from site_feedback import ensure_feedback_register
from i18n import tr
from site_reports import REPORT_FIELDS, project_metadata, report_path, load_report, save_report, fingerprint


class DailyReportDialog(QDialog):
    def __init__(self, parent, project, report_date):
        super().__init__(parent)
        self.project, self.report_date = project, report_date
        self.setWindowTitle(tr("eMS | Daily Site Report"))
        self.resize(850, 750)
        self.path = report_path(project, report_date)
        self.original_hash = fingerprint(self.path)
        existing = load_report(project, report_date)
        layout = QVBoxLayout(self)
        heading = QLabel(tr("Daily site report  |  {date}",date=report_date))
        heading.setStyleSheet("font-size:24px;font-weight:700")
        layout.addWidget(heading)
        metadata = project_metadata(project)
        summary = QLabel(f"{metadata.get('Project Code', '')} · {metadata.get('Project Name', '')}\n"
                         f"{metadata.get('Factory', '')} / {metadata.get('Plant', '')} / {metadata.get('Line', '')}")
        summary.setWordWrap(True)
        layout.addWidget(summary)
        layout.addWidget(QLabel(tr("One consolidated report per day. Leave inactive stages blank.")))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        form = QFormLayout(page)
        self.entries = {}
        for key, caption in REPORT_FIELDS:
            if key == "Site Manager":
                entry = QLineEdit(existing.get(key, ""))
            else:
                entry = QPlainTextEdit(existing.get(key, ""))
                entry.setMinimumHeight(80)
                entry.setPlaceholderText(tr("Enter actual progress or leave blank if not applicable"))
            self.entries[key] = entry
            form.addRow(tr(caption), entry)
        scroll.setWidget(page)
        layout.addWidget(scroll, 1)
        row = QHBoxLayout()
        cancel = QPushButton(tr("Cancel"))
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        row.addStretch()
        save = QPushButton(tr("Save Excel report"))
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        row.addWidget(save)
        layout.addLayout(row)

    def save(self):
        values = {k: (w.text() if isinstance(w, QLineEdit) else w.toPlainText()).strip()
                  for k, w in self.entries.items()}
        try:
            # Detect a report changed while the dialog was open.
            path = save_report(self.project, self.report_date, values, expected_hash=self.original_hash)
        except Exception as exc:
            QMessageBox.warning(self, tr("Daily report"), tr(str(exc)))
            return
        QMessageBox.information(self, tr("Report saved"), str(path))
        self.accept()


class SiteManagementDialog(QDialog):
    def __init__(self, parent, project):
        super().__init__(parent)
        self.project = Path(project)
        self.management = ensure_site_management(self.project)
        metadata = project_metadata(self.project)
        self.setWindowTitle(tr("eMS | Site Management"))
        self.resize(680, 370)
        layout = QVBoxLayout(self)
        title = QLabel(tr("Site Management"))
        title.setStyleSheet("font-size:26px;font-weight:700")
        layout.addWidget(title)
        summary = QLabel(f"{metadata.get('Project Code', '')} · {metadata.get('Project Name', '')}")
        summary.setWordWrap(True)
        layout.addWidget(summary)
        for caption, folder in (("Site Planning", "Site Planning"), ("Punch List", "Punch List"),
                                ("Open daily reports folder", "Daily Report")):
            btn = QPushButton(tr(caption))
            btn.clicked.connect(lambda _=False, f=folder: self.open_folder(f))
            layout.addWidget(btn)
        if project_profile(self.project) == GUIDE_PROFILE:
            self.resize(680, 470)
            feedback = QPushButton(tr("Site Feedback & Technical Study"))
            feedback.clicked.connect(lambda: self.open_folder(SITE_FEEDBACK))
            layout.addWidget(feedback)
            register = QPushButton(tr("Create / open feedback register"))
            register.clicked.connect(self.open_feedback)
            layout.addWidget(register)
            note = QLabel(tr("One shared register for onsite observations, cross-team study and verified lessons learned."))
            note.setWordWrap(True)
            layout.addWidget(note)
        layout.addSpacing(12)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("Report date")))
        self.date = QDateEdit(QDate.currentDate())
        self.date.setDisplayFormat("yyyy-MM-dd")
        self.date.setCalendarPopup(True)
        row.addWidget(self.date, 1)
        report = QPushButton(tr("Create / edit daily report"))
        report.setObjectName("primary")
        report.clicked.connect(self.report)
        row.addWidget(report)
        layout.addLayout(row)
        layout.addStretch()
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.accept)
        layout.addWidget(close)

    def open_folder(self, folder):
        try:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.management / folder))):
                raise OSError("Could not open folder")
        except (OSError, AttributeError) as exc:
            QMessageBox.warning(self, tr("Site Management"), tr(str(exc)))

    def open_feedback(self):
        try:
            path = ensure_feedback_register(self.project)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                raise OSError("Could not open feedback register")
        except Exception as exc:
            QMessageBox.warning(self, tr("Site Feedback & Technical Study"), tr(str(exc)))

    def report(self):
        try:
            dialog = DailyReportDialog(self, self.project, self.date.date().toString("yyyy-MM-dd"))
            dialog.exec()
        except Exception as exc:
            QMessageBox.warning(self, tr("Daily report"), tr(str(exc)))

