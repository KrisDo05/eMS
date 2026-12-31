"""Bilingual graphite/teal Site Management workspace."""
from theme import themed_style, themed_color

from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QBrush, QColor, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFileDialog, QFormLayout,
    QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,
    QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from i18n import tr
from project_core import ensure_site_management, project_metadata, SITE_FEEDBACK
from site_feedback import TEAMS
from site_collaboration import (
    STATUSES, PRIORITIES, read_collaboration, save_record, draft_from_punch,
    matching_records, counts, export_excel, attachment_path,
)
from theme import ACCENT, SUCCESS, WARNING, DANGER, MUTED


def label(s, name=None):
    w = QLabel(s)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setWordWrap(True)
    if name:
        w.setObjectName(name)
    return w


def button(text, callback, primary=False):
    b = QPushButton(tr(text))
    if primary:
        b.setObjectName("primary")
    b.clicked.connect(callback)
    return b


def combo(options, current="", empty=None):
    w = QComboBox()
    if empty is not None:
        w.addItem(tr(empty), "")
    for value in options:
        w.addItem(tr(value), value)
    idx = w.findData(current)
    if idx >= 0:
        w.setCurrentIndex(idx)
    return w


class RecordDialog(QDialog):
    def __init__(self, parent, project, kind, data, fingerprint, existing=None, initial=None):
        super().__init__(parent)
        self.project, self.kind, self.fingerprint = project, kind, fingerprint
        self.record_id = existing["id"] if existing else None
        self.record = None
        self.files = []
        values = existing or initial or {}
        self.setWindowTitle(tr("Edit site record") if existing else tr("New site record"))
        self.resize(790, 760)
        outer = QVBoxLayout(self)
        title = (self.record_id or tr("New record")) + " · " + tr("Punch List" if kind == "PL" else "Site Feedback")
        outer.addWidget(label(title, "title"))
        outer.addWidget(label(tr("Record the actual condition, assign the action, then verify before closing."), "muted"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        body = QVBoxLayout(content)
        self.fields = {}

        def section(heading):
            body.addWidget(label(tr(heading), "section"))
            f = QFormLayout()
            f.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            body.addLayout(f)
            return f

        def line(form, key, caption, default="", placeholder=""):
            w = QLineEdit(str(values.get(key, default)))
            if placeholder:
                w.setPlaceholderText(placeholder)
            self.fields[key] = w
            form.addRow(tr(caption), w)

        def multiline(form, key, caption):
            w = QPlainTextEdit(str(values.get(key, "")))
            w.setMinimumHeight(75)
            w.setTabChangesFocus(True)
            self.fields[key] = w
            form.addRow(tr(caption), w)

        def choice(form, key, caption, options, default="", empty=None):
            w = combo(options, values.get(key, default), empty)
            self.fields[key] = w
            form.addRow(tr(caption), w)
            return w

        f = section("Observation")
        line(f, "date", "Date", date.today().isoformat(), "YYYY-MM-DD")
        line(f, "reporter", "Reporter")
        line(f, "station", "Station / Location")
        line(f, "title", "Issue title")
        multiline(f, "description", "Issue Description")
        line(f, "reference", "Reference / existing file path")
        if kind == "SF":
            punch = QComboBox()
            punch.addItem(tr("No linked punch"), "")
            for r in data["records"]:
                if r["kind"] == "PL":
                    punch.addItem(r["id"] + " · " + r["title"], r["id"])
            index = punch.findData(values.get("punch_id", ""))
            punch.setCurrentIndex(max(0, index))
            self.fields["punch_id"] = punch
            f.addRow(tr("Linked punch"), punch)
        f = section("Assignment & status")
        choice(f, "team", "Responsible Team", TEAMS, empty="Unassigned")
        line(f, "owner", "Owner")
        line(f, "deadline", "Due Date", placeholder="YYYY-MM-DD")
        choice(f, "priority", "Priority", PRIORITIES, "Normal")
        choice(f, "status", "Status", STATUSES[kind], "Open")
        f = section("Technical resolution")
        if kind == "SF":
            multiline(f, "root_cause", "Root Cause")
        multiline(f, "action", "Corrective Action")
        multiline(f, "verification", "Verification Result")
        line(f, "verifier", "Verified By")
        if kind == "SF":
            multiline(f, "prevention", "Preventive action / standard update")
            multiline(f, "lesson", "Lesson learned")
        body.addWidget(label(tr("Evidence & attachments"), "section"))
        self.attachments = QListWidget()
        self.attachments.setMinimumHeight(100)
        self.attachments.setMaximumHeight(150)
        self.saved_attachments = list(existing["attachments"]) if existing else []
        for a in self.saved_attachments:
            self.attachments.addItem(a)
        body.addWidget(self.attachments)
        actions = QHBoxLayout()
        actions.addWidget(button("Attach files", self.attach))
        actions.addWidget(button("Open selected attachment", self.open_attachment))
        actions.addWidget(button("Remove pending attachment", self.remove_pending))
        body.addLayout(actions)
        if kind == "SF":
            body.addWidget(label(tr("Linked punch evidence remains in its original record. Feedback closure does not close the punch."), "muted"))
        body.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        row = QHBoxLayout()
        row.addWidget(button("Cancel", self.reject))
        row.addStretch()
        row.addWidget(button("Save record", self.save, True))
        outer.addLayout(row)

    def attach(self):
        files, _ = QFileDialog.getOpenFileNames(self, tr("Attach files"))
        for file in files:
            if file not in self.files:
                self.files.append(file)
                self.attachments.addItem(tr("Pending") + " · " + file)

    def remove_pending(self):
        row = self.attachments.currentRow()
        if len(self.saved_attachments) <= row < len(self.saved_attachments) + len(self.files):
            self.files.pop(row - len(self.saved_attachments))
            self.attachments.takeItem(row)

    def open_attachment(self):
        row = self.attachments.currentRow()
        if 0 <= row < len(self.saved_attachments):
            try:
                path = attachment_path(self.project, self.saved_attachments[row])
                if not path.is_file() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                    raise OSError("Attachment unavailable.")
            except (ValueError, OSError) as exc:
                QMessageBox.warning(self, "eMS", tr(str(exc)))

    def save(self):
        values = {}
        for key, widget in self.fields.items():
            if isinstance(widget, QComboBox):
                values[key] = widget.currentData()
            elif isinstance(widget, QPlainTextEdit):
                values[key] = widget.toPlainText()
            else:
                values[key] = widget.text()
        try:
            self.record = save_record(self.project, self.kind, values, self.fingerprint, self.record_id, self.files)
        except Exception as exc:
            QMessageBox.warning(self, "eMS", tr(str(exc)))
            return
        self.accept()


class SiteCollaborationDialog(QDialog):
    def __init__(self, parent, project):
        super().__init__(parent)
        self.project = Path(project)
        self.management = ensure_site_management(self.project)
        self.data, self.fingerprint = read_collaboration(self.project)
        self.setWindowTitle(tr("eMS | Site Management"))
        self.resize(1240, 780)
        self.setMinimumSize(910, 600)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        top = QHBoxLayout()
        head = QVBoxLayout()
        head.addWidget(label(tr("Site Management"), "title"))
        meta = project_metadata(project)
        head.addWidget(label(f"{meta['Project Code']} · {meta.get('Project Name','')} · {meta.get('Plant','')}", "muted"))
        top.addLayout(head, 1)
        top.addWidget(button("Reload", self.reload))
        top.addWidget(button("Export Excel", self.export))
        root.addLayout(top)
        root.addWidget(label(tr("One project register. Punch closure and feedback closure are independent. Reload before editing on shared storage."), "muted"))
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self.overview = QWidget()
        self.overview_layout = QVBoxLayout(self.overview)
        self.overview_layout.setContentsMargins(16, 16, 16, 16)
        self.metric_values = {}
        for kind in ("PL", "SF"):
            self.overview_layout.addWidget(label(tr("Punch List" if kind == "PL" else "Site Feedback"), "section"))
            metrics = QHBoxLayout()
            for key, caption, color in (("total","Total",ACCENT), ("open","Active",WARNING),
                                        ("overdue","Overdue",DANGER), ("closed","Closed",SUCCESS)):
                frame = QFrame()
                frame.setObjectName("card")
                v = QVBoxLayout(frame)
                v.addWidget(label(tr(caption),"metricLabel"))
                value = label("0","metricValue")
                value.setStyleSheet(themed_style("color:"+color+";"))
                v.addWidget(value)
                self.metric_values[kind,key] = value
                metrics.addWidget(frame,1)
            self.overview_layout.addLayout(metrics)
        self.overview_layout.addWidget(label(tr("Project files & daily reporting"), "section"))
        files = QHBoxLayout()
        for caption, cb in (
            ("Site Planning", lambda: self.open_folder("Site Planning")),
            ("Daily Report", self.daily),
            ("Punch List folder", lambda: self.open_folder("Punch List")),
            ("Site Feedback folder", lambda: self.open_folder(SITE_FEEDBACK)),
        ):
            files.addWidget(button(caption, cb))
        self.overview_layout.addLayout(files)
        self.overview_layout.addWidget(label(tr("Previous Excel registers are preserved in their folders; they are not automatically imported or overwritten."), "muted"))
        self.overview_layout.addStretch()
        self.tabs.addTab(self.overview, tr("Overview"))
        self.pages = {}
        for kind, tab_title in (("PL","Punch List"), ("SF","Site Feedback")):
            pane = QWidget()
            v = QVBoxLayout(pane)
            bar = QHBoxLayout()
            search = QLineEdit()
            search.setPlaceholderText(tr("Search ID, title, station, owner..."))
            bar.addWidget(search, 1)
            team = combo(TEAMS, empty="All teams")
            status = combo(STATUSES[kind], empty="All statuses")
            bar.addWidget(team)
            bar.addWidget(status)
            v.addLayout(bar)
            table = QTableWidget(0, 9)
            table.setHorizontalHeaderLabels([tr(s) for s in ("ID","Issue title","Station","Responsible Team","Owner","Due Date","Priority","Status","Linked records")])
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setAlternatingRowColors(True)
            table.verticalHeader().setVisible(False)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
            table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
            for col, width in enumerate((83,170,115,125,108,104,90,122,120)):
                if col != 1:
                    table.setColumnWidth(col,width)
            table.verticalHeader().setDefaultSectionSize(36)
            v.addWidget(table, 1)
            row = QHBoxLayout()
            add = button("New punch" if kind=="PL" else "New feedback", lambda _=False,k=kind:self.edit(k), True)
            edit = button("Open / edit", lambda _=False,k=kind:self.edit_selected(k))
            row.addWidget(add)
            row.addWidget(edit)
            convert = None
            if kind == "PL":
                convert = button("Create linked feedback", self.convert)
                row.addWidget(convert)
            row.addStretch()
            info = label("", "muted")
            row.addWidget(info)
            v.addLayout(row)
            self.pages[kind] = dict(search=search, team=team, status=status, table=table, edit=edit, convert=convert, info=info)
            search.textChanged.connect(lambda _=None,k=kind:self.fill(k))
            team.currentIndexChanged.connect(lambda _=None,k=kind:self.fill(k))
            status.currentIndexChanged.connect(lambda _=None,k=kind:self.fill(k))
            table.itemSelectionChanged.connect(lambda k=kind:self.selection(k))
            table.cellDoubleClicked.connect(lambda _r,_c,k=kind:self.edit_selected(k))
            self.tabs.addTab(pane, tr(tab_title))
        root.addWidget(button("Close", self.accept))
        self.refresh()

    def selection(self, kind):
        p = self.pages[kind]
        enabled = p["table"].currentRow() >= 0 and p["table"].selectedItems() != []
        p["edit"].setEnabled(enabled)
        if p["convert"]:
            p["convert"].setEnabled(enabled)

    def selected(self, kind):
        table = self.pages[kind]["table"]
        if not table.selectedItems():
            return None
        item = table.item(table.currentRow(),0)
        return next((r for r in self.data["records"] if r["id"] == item.text()), None) if item else None

    def fill(self, kind):
        p = self.pages[kind]
        table = p["table"]
        selected = self.selected(kind)
        rows = matching_records(self.data, kind, p["search"].text(), p["team"].currentData(),p["status"].currentData())
        table.blockSignals(True)
        table.clearContents()
        table.setRowCount(len(rows))
        selected_index = -1
        for i, r in enumerate(rows):
            links = (", ".join(x["id"] for x in self.data["records"] if x["punch_id"]==r["id"]) if kind=="PL" else r["punch_id"])
            values = (r["id"],r["title"],r["station"],tr(r["team"]),r["owner"],r["deadline"],tr(r["priority"]),tr(r["status"]),links)
            for j, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                if j == 7:
                    item.setForeground(QBrush(QColor(themed_color(SUCCESS if r["status"]=="Closed" else WARNING if r["status"]!="Open" else ACCENT))))
                if j == 5 and r["deadline"] and r["deadline"]<date.today().isoformat() and r["status"]!="Closed":
                    item.setForeground(QBrush(QColor(themed_color(DANGER))))
                table.setItem(i,j,item)
            if selected and selected["id"] == r["id"]:
                selected_index = i
        table.clearSelection()
        if selected_index >= 0:
            table.selectRow(selected_index)
        table.blockSignals(False)
        p["info"].setText(tr("{shown} records shown", shown=len(rows)))
        self.selection(kind)

    def refresh(self):
        for kind, stats in counts(self.data).items():
            for key, value in stats.items():
                self.metric_values[kind,key].setText(str(value))
        for kind in self.pages:
            self.fill(kind)

    def reload(self):
        try:
            self.data, self.fingerprint = read_collaboration(self.project)
            self.refresh()
        except Exception as exc:
            QMessageBox.warning(self, "eMS", tr(str(exc)))

    def edit(self, kind, existing=None, initial=None):
        dialog = RecordDialog(self, self.project, kind, self.data, self.fingerprint, existing, initial)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.reload()
            self.tabs.setCurrentIndex(1 if kind=="PL" else 2)
            p = self.pages[kind]
            p["search"].clear()
            p["team"].setCurrentIndex(0)
            p["status"].setCurrentIndex(0)
            for i in range(p["table"].rowCount()):
                if p["table"].item(i,0).text() == dialog.record["id"]:
                    p["table"].selectRow(i)
                    break

    def edit_selected(self, kind):
        record = self.selected(kind)
        if record:
            self.edit(kind, existing=record)

    def convert(self):
        punch = self.selected("PL")
        if punch is None:
            return
        # Existing link remains editable; do not accidentally create a duplicate study.
        existing = next((r for r in self.data["records"] if r["kind"]=="SF" and r["punch_id"]==punch["id"]), None)
        if existing:
            self.edit("SF", existing=existing)
        else:
            self.edit("SF", initial=draft_from_punch(punch))

    def open_folder(self, child):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.management/child))):
            QMessageBox.warning(self,"eMS",tr("Could not open folder"))

    def daily(self):
        from site_ui import SiteManagementDialog
        SiteManagementDialog(self, self.project).exec()

    def export(self):
        suggested = self.management / ("Site_Collaboration_" + date.today().isoformat() + ".xlsx")
        file, _ = QFileDialog.getSaveFileName(self, tr("Export Excel"), str(suggested), "Excel (*.xlsx)")
        if not file:
            return
        path = Path(file)
        if path.suffix.lower() != ".xlsx":
            path = path.with_suffix(".xlsx")
        try:
            export_excel(self.project, path)
            QMessageBox.information(self,"eMS",tr("Excel snapshot saved") + "\n" + str(path))
        except Exception as exc:
            QMessageBox.warning(self,"eMS",tr(str(exc)))
