"""Native Qt workspace for a browser-based eMD connection and verified BOM archive."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QDesktopServices,QColor,QBrush
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QFrame,QLabel,QPushButton,
    QLineEdit,QComboBox,QTabWidget,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QFileDialog,
    QMessageBox,QApplication,QSizePolicy,QScrollArea)
from i18n import tr
from theme import SUCCESS,DANGER,ACCENT
import emd_core as core
from guide_ui import open_guide

PREVIEW_LIMIT=500

def label(value="",name="",wrap=True):
    w=QLabel(tr(value));w.setTextFormat(Qt.TextFormat.PlainText);w.setWordWrap(wrap)
    if name:w.setObjectName(name)
    return w

def button(value,fn,primary=False):
    b=QPushButton(tr(value));b.clicked.connect(fn)
    if primary:b.setObjectName("primary")
    return b

def card():
    w=QFrame();w.setObjectName("card");l=QVBoxLayout(w);l.setContentsMargins(14,10,14,10);l.setSpacing(6)
    return w,l

def table(headers,widths):
    t=QTableWidget(0,len(headers));t.setHorizontalHeaderLabels([tr(h) for h in headers]);t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(36);t.setAlternatingRowColors(True);t.setShowGrid(False)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    for i,w in enumerate(widths):
        t.horizontalHeader().setSectionResizeMode(i,QHeaderView.ResizeMode.Stretch if w==0 else QHeaderView.ResizeMode.Interactive)
        if w:t.setColumnWidth(i,w)
    return t

def qty(value):
    return format(value,"f").rstrip("0").rstrip(".") if "." in format(value,"f") else format(value,"f")

def amount(value):
    if value is None:return "—"
    # eMD's current workbook exports prices in VND. Reference prices are not quotations.
    return f"{Decimal(value):,.0f}"

def plain_item(value,right=False):
    t=QTableWidgetItem(str(value));t.setToolTip(str(value))
    if right:t.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
    return t


class EmdPage(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);self.projects=[];self.preview=None;self.records=[];self.current_url=core.load_url();self.root=None
        outer=QVBoxLayout(self);outer.setContentsMargins(24,16,24,16);outer.setSpacing(10)
        header=QHBoxLayout();title=QVBoxLayout();title.setSpacing(2)
        title.addWidget(label("eMD | Electrical Master Database","title"))
        title.addWidget(label("Electrical catalog online · verified BOM handoff to eMS projects","muted"))
        header.addLayout(title,1)
        self.connection_status=label("","statusPill",False);header.addWidget(self.connection_status)
        self.guide_button=button("eMD Guide",lambda:open_guide(self,"emd"));header.addWidget(self.guide_button)
        self.settings_btn=button("Connection settings",self.toggle_connection);header.addWidget(self.settings_btn)
        self.open_emd_btn=button("Open eMD",self.open_emd,True);header.addWidget(self.open_emd_btn)
        outer.addLayout(header)

        connect,conn=card()
        urlrow=QHBoxLayout();urlrow.addWidget(label("eMD web address","section",False))
        self.url=QLineEdit(self.current_url);self.url.setPlaceholderText("https://…");self.url.setMaxLength(2048);self.url.setClearButtonEnabled(True)
        self.url.textChanged.connect(self.connection_state);urlrow.addWidget(self.url,1)
        self.save_btn=button("Save connection",self.save_connection);urlrow.addWidget(self.save_btn);conn.addLayout(urlrow)
        conn.addWidget(label("Uses your default browser and existing sign-in. No catalog copy or browser engine is installed.","muted"))
        self.connection_panel=connect;outer.addWidget(connect);connect.setVisible(not bool(self.current_url))

        project,project_l=card()
        row=QHBoxLayout();row.addWidget(label("Destination project","section",False))
        self.project_choice=QComboBox();self.project_choice.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.project_choice.currentIndexChanged.connect(self.project_changed);row.addWidget(self.project_choice,1)
        self.copy_btn=button("Copy project code",self.copy_code);row.addWidget(self.copy_btn)
        self.folder_btn=button("Open BOM folder",self.open_bom_folder);row.addWidget(self.folder_btn)
        project_l.addLayout(row);self.destination=label("","muted");self.destination.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);project_l.addWidget(self.destination)
        outer.addWidget(project)

        self.tabs=QTabWidget();outer.addWidget(self.tabs,1)
        imp=QWidget();layout=QVBoxLayout(imp);layout.setContentsMargins(14,10,14,10);layout.setSpacing(8)
        file_row=QHBoxLayout();file_row.addWidget(button("Choose eMD BOM (.xlsx)",self.choose_bom,True));self.source=label("No BOM selected","muted",False)
        self.source.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);file_row.addWidget(self.source,1)
        self.clear_btn=button("Clear BOM",self.clear_preview);file_row.addWidget(self.clear_btn);layout.addLayout(file_row)
        self.metrics={}
        metrics=QHBoxLayout();metrics.setSpacing(8)
        for key,title_text in (("lines","Material lines"),("groups","Material groups"),("unpriced","Unpriced lines"),("subtotal","Reference subtotal (VND)")):
            w,l=card();l.addWidget(label(title_text,"metricLabel",False));v=label("—","metricValue",False);v.setStyleSheet("font-size:22px;");l.addWidget(v);self.metrics[key]=v;metrics.addWidget(w,1)
        layout.addLayout(metrics)
        self.check_label=label("Export a BOM from eMD, then choose the Excel file here.","muted");layout.addWidget(self.check_label)
        self.preview_table=table(("BOM item","Material","Part number","Manufacturer","Qty","Unit","Unit price","Amount"),(75,0,165,125,65,65,115,120))
        layout.addWidget(self.preview_table,1)
        bottom=QHBoxLayout();self.row_note=label("","muted");bottom.addWidget(self.row_note,1)
        bottom.addWidget(label("Revision","",False));self.revision=QLineEdit("R00");self.revision.setMaxLength(24);self.revision.setFixedWidth(100)
        self.revision.textChanged.connect(self.validate_preview);bottom.addWidget(self.revision)
        self.import_btn=button("Archive BOM to project",self.archive,True);bottom.addWidget(self.import_btn);layout.addLayout(bottom)
        self.tabs.addTab(imp,tr("BOM Bridge"))

        hist=QWidget();h=QVBoxLayout(hist);h.setContentsMargins(14,10,14,10);h.setSpacing(8)
        hr=QHBoxLayout();self.history_note=label("","muted");hr.addWidget(self.history_note,1)
        self.refresh_btn=button("Refresh",self.reload_history);hr.addWidget(self.refresh_btn)
        self.open_archive_btn=button("Open workbook",self.open_archive,True);hr.addWidget(self.open_archive_btn);h.addLayout(hr)
        self.history_table=table(("Revision","Imported","Workbook","Material lines","Unpriced lines","Reference subtotal (VND)","Archive status"),(92,155,0,105,105,175,125))
        self.history_table.itemSelectionChanged.connect(self.history_selection);self.history_table.cellDoubleClicked.connect(lambda *_:self.open_archive());h.addWidget(self.history_table,1)
        h.addWidget(label("Archived workbooks are exact copies of the eMD export. The file checksum is checked before opening.","muted"))
        self.tabs.addTab(hist,tr("BOM archive"))
        self.tabs.currentChanged.connect(lambda index:self.reload_history() if index==1 else None)
        self.connection_state();self.set_projects([]);self.clear_preview()

    def warn(self,exc):QMessageBox.warning(self,"eMS • eMD",tr(str(exc)))

    def connection_state(self,*_):
        saved=bool(self.current_url)
        same=self.url.text().strip()==self.current_url
        self.connection_status.setText(tr("Connection configured" if saved and same else "Connection not saved" if not same else "Connection not configured"))
        self.open_emd_btn.setEnabled(saved and same)
        self.save_btn.setEnabled(not same)
        self.connection_status.setToolTip(tr("This shows local configuration, not a live health check."))

    def toggle_connection(self):
        self.connection_panel.setVisible(self.connection_panel.isHidden())

    def save_connection(self):
        try:
            self.current_url=core.save_url(self.url.text());self.url.setText(self.current_url);self.connection_state()
            self.connection_panel.setVisible(not bool(self.current_url))
        except (OSError,ValueError) as exc:self.warn(exc)

    def open_emd(self):
        try:
            if not self.current_url or self.url.text().strip()!=self.current_url:
                raise ValueError("Save the eMD web address first.")
            if not QDesktopServices.openUrl(QUrl(core.normalize_url(self.current_url))):
                raise ValueError("Windows could not open the default browser.")
        except (OSError,ValueError) as exc:self.warn(exc)

    def set_projects(self,entries,preferred=None):
        current=preferred or self.project_choice.currentData()
        self.projects=[(str(p),d) for p,d,_ in entries]
        self.project_choice.blockSignals(True);self.project_choice.clear()
        self.project_choice.addItem(tr("Select a project"),None)
        for p,d in self.projects:
            self.project_choice.addItem(f"{d.get('Project Code','')}  —  {d.get('Project Name','')}",p)
        i=self.project_choice.findData(str(current)) if current else -1
        self.project_choice.setCurrentIndex(max(0,i));self.project_choice.blockSignals(False);self.project_changed()

    def selected(self):
        p=self.project_choice.currentData()
        return next(((Path(path),data) for path,data in self.projects if p==path),None)

    def project_changed(self,*_):
        item=self.selected();self.copy_btn.setEnabled(bool(item));self.folder_btn.setEnabled(False)
        if not item:self.destination.setText(tr("Select an eMS project to route the exported BOM."))
        else:
            try:
                dest=core.bom_path(item[0]);self.destination.setText(str(dest/"eMD"));self.destination.setToolTip(str(dest/"eMD"));self.folder_btn.setEnabled(True)
            except (OSError,ValueError) as exc:self.destination.setText(tr(str(exc)))
        self.validate_preview();self.reload_history()
        if self.preview is None:self.suggest_revision()

    def suggest_revision(self):
        import re
        numbers=[int(m.group(1)) for r in self.records if (m:=re.fullmatch(r"R([0-9]{1,8})",r["revision"]))]
        self.revision.setText("R"+str(max(numbers,default=-1)+1).zfill(2))

    def copy_code(self):
        item=self.selected()
        if item:QApplication.clipboard().setText(str(item[1].get("Project Code","")))

    def open_bom_folder(self):
        item=self.selected()
        if not item:return
        try:
            dest=core.bom_path(item[0])
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(dest.resolve()))):raise OSError("Windows could not open the BOM folder.")
        except (OSError,ValueError) as exc:self.warn(exc)

    def choose_bom(self):
        path,_=QFileDialog.getOpenFileName(self,tr("Choose eMD BOM (.xlsx)"),str(Path.home()/"Downloads"),"Excel (*.xlsx)")
        if path:self.load_bom(path)

    def load_bom(self,path):
        self.clear_preview()
        try:
            self.preview=core.preview_file(path)
            self.source.setText(Path(path).name);self.source.setToolTip(str(path))
            self.render_preview()
        except (OSError,ValueError) as exc:self.warn(exc)

    def clear_preview(self):
        self.preview=None;self.source.setText(tr("No BOM selected"));self.source.setToolTip("")
        self.preview_table.setRowCount(0)
        for v in self.metrics.values():v.setText("—")
        self.row_note.clear();self.validate_preview()

    def render_preview(self):
        p=self.preview
        self.metrics["lines"].setText(str(len(p.lines)));self.metrics["groups"].setText(str(p.groups))
        self.metrics["unpriced"].setText(str(len(p.lines)-p.priced));self.metrics["subtotal"].setText(amount(p.subtotal) if p.priced else "—")
        self.preview_table.setRowCount(min(len(p.lines),PREVIEW_LIMIT))
        for i,line in enumerate(p.lines[:PREVIEW_LIMIT]):
            values=(line.item,line.name,line.code,line.brand,qty(line.qty),line.unit,amount(line.price),amount(line.amount))
            for j,value in enumerate(values):
                item=plain_item(value,j in (4,6,7));self.preview_table.setItem(i,j,item)
                if j==1:item.setToolTip(line.group+" / "+line.name)
        self.row_note.setText(tr("{shown} of {count} material lines shown",shown=min(len(p.lines),PREVIEW_LIMIT),count=len(p.lines))+
          ("  ·  "+tr("{count} missing part codes",count=p.missing_codes) if p.missing_codes else ""))
        self.validate_preview()

    def validate_preview(self,*_):
        self.import_btn.setEnabled(False);self.clear_btn.setEnabled(self.preview is not None)
        if not self.preview:
            self.check_label.setText(tr("Export a BOM from eMD, then choose the Excel file here."));self.check_label.setStyleSheet("color:#666B70;");return
        item=self.selected()
        try:
            if not item:raise ValueError("Select a destination project.")
            core.check_project(item[0],self.preview);core.bom_path(item[0]);core.valid_revision(self.revision.text())
        except (OSError,ValueError) as exc:
            self.check_label.setText(self.preview.project_code+"  ·  "+tr(str(exc)));self.check_label.setStyleSheet(f"color:{DANGER};font-weight:600;");return
        self.check_label.setText(self.preview.project_code+"  ·  "+tr("Project code verified. Original workbook format will be preserved.")+
            ("  "+tr("Subtotal excludes unpriced lines.") if self.preview.priced<len(self.preview.lines) else ""))
        self.check_label.setStyleSheet(f"color:{SUCCESS};font-weight:600;");self.import_btn.setEnabled(True)

    def archive(self):
        item=self.selected()
        if not item or not self.preview:return
        try:
            record=core.import_bom(item[0],self.preview,self.revision.text())
            self.clear_preview();self.tabs.setCurrentIndex(1);self.reload_history();self.suggest_revision()
            self.history_note.setText(tr("BOM archived successfully.")+"  ·  "+record["path"].name)
        except (OSError,ValueError) as exc:self.warn(exc)

    def reload_history(self):
        self.records=[];self.history_table.setRowCount(0);self.open_archive_btn.setEnabled(False)
        item=self.selected()
        if not item:self.history_note.setText(tr("Select a destination project."));return
        try:
            records,warnings=core.history(item[0]);self.records=records;self.history_table.setRowCount(len(records))
            for i,r in enumerate(records):
                when=datetime.fromisoformat(r["imported_at"]).astimezone().strftime("%d/%m/%Y %H:%M")
                values=(r["revision"],when,r["path"].name,r["lines"],r["lines"]-r["priced"],amount(r["subtotal"]) if r["priced"] else "—",tr("Available" if r["available"] else "Missing"))
                for j,val in enumerate(values):
                    cell=plain_item(val,j in (3,4,5));self.history_table.setItem(i,j,cell)
                    if j==6:cell.setForeground(QBrush(QColor(SUCCESS if r["available"] else DANGER)))
            self.history_note.setText(tr("{count} archived BOM revisions",count=len(records))+(f"  ·  {warnings} "+tr("invalid archive receipts") if warnings else ""))
            if records:self.history_table.selectRow(0)
        except (OSError,ValueError) as exc:self.history_note.setText(tr(str(exc)))
        self.history_selection()

    def history_selection(self,*_):
        row=self.history_table.currentRow()
        self.open_archive_btn.setEnabled(0<=row<len(self.records) and bool(self.history_table.selectedItems()) and self.records[row]["available"])

    def open_archive(self):
        row=self.history_table.currentRow()
        if not (0<=row<len(self.records)):return
        try:
            p=core.verify_archived(self.records[row])
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(p.resolve()))):raise OSError("Windows could not open the workbook.")
        except (OSError,ValueError) as exc:self.warn(exc)
