"""Plant-level layout manager; PDF preview is native and read-only."""
from pathlib import Path
from PySide6.QtCore import Qt,QEvent,QPointF,QUrl,QMargins,QBuffer,QIODevice
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QFormLayout,QLabel,QPushButton,
    QLineEdit,QFileDialog,QMessageBox,QFrame,QSplitter,QTableWidget,QTableWidgetItem,
    QHeaderView,QAbstractItemView,QStackedWidget,QSpinBox,QWidget,QSizePolicy)
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from plant_layout import PlantLayouts,resolve_reference
from i18n import tr

MAX_PREVIEW_BYTES=256*1024*1024
FILE_FILTER="PDF (*.pdf);;CAD (*.dxf *.dwg);;Layouts (*.pdf *.dxf *.dwg)"

def label(text="",name="",wrap=True):
    value=QLabel(tr(text));value.setTextFormat(Qt.TextFormat.PlainText);value.setWordWrap(wrap)
    if name:value.setObjectName(name)
    return value

def button(text,fn,primary=False):
    b=QPushButton(tr(text));b.clicked.connect(fn)
    if primary:b.setObjectName("primary")
    return b

class LayoutLinkDialog(QDialog):
    def __init__(self,parent,root,record=None):
        super().__init__(parent);self.root=root;self.record=record;self.chosen_path=None
        self.setWindowTitle(tr("Edit / relink layout" if record else "Add layout"));self.resize(660,270)
        layout=QVBoxLayout(self);layout.setContentsMargins(22,18,22,18);layout.setSpacing(12)
        layout.addWidget(label("Edit / relink layout" if record else "Add layout","title"))
        form=QFormLayout();self.name=QLineEdit(record["name"] if record else "");self.name.setMaxLength(250)
        self.revision=QLineEdit(record["revision"] if record else "");self.revision.setMaxLength(80);self.revision.setPlaceholderText("R00 / R01 / As built")
        form.addRow(tr("Layout name"),self.name);form.addRow(tr("Revision"),self.revision)
        row=QHBoxLayout();self.path=QLineEdit();self.path.setReadOnly(True);self.path.setPlaceholderText(tr("Select the original layout file"))
        old=resolve_reference(record,root) if record else None
        if record:self.path.setText(str(old or record["path"]))
        self.path.setToolTip(self.path.text());row.addWidget(self.path,1);row.addWidget(button("Browse file",self.browse))
        form.addRow(tr("Layout file"),row);layout.addLayout(form)
        layout.addWidget(label("The original file stays in its existing folder. eMS saves only its link.","muted"))
        layout.addStretch();bottom=QHBoxLayout();bottom.addStretch()
        bottom.addWidget(button("Cancel",self.reject));bottom.addWidget(button("Save",self.confirm,True));layout.addLayout(bottom)

    def browse(self):
        old=Path(self.path.text()) if self.path.text() else None
        try:start=str(old.parent if old and old.parent.is_dir() else self.root or Path.home())
        except OSError:start=str(Path.home())
        file,_=QFileDialog.getOpenFileName(self,tr("Select layout file"),start,FILE_FILTER)
        if file:
            self.chosen_path=file;self.path.setText(file);self.path.setToolTip(file)
            if not self.name.text().strip():self.name.setText(Path(file).stem)

    def confirm(self):
        if not self.name.text().strip() or (self.record is None and not self.chosen_path):
            QMessageBox.warning(self,"eMS",tr("Enter a layout name and select a file."));return
        self.accept()

class PanPdfView(QPdfView):
    """Drag to pan the drawing, use Ctrl+wheel to zoom."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setPageMode(QPdfView.PageMode.SinglePage)
        self.setDocumentMargins(QMargins(16,16,16,16))
        self.setZoomMode(QPdfView.ZoomMode.FitInView)
        self._drag=None
        self.viewport().installEventFilter(self)
        self.viewport().setCursor(Qt.CursorShape.OpenHandCursor)
        self.setStyleSheet("QPdfView {background:#D7DADD;border:1px solid #C9C5C0;border-radius:4px;}")

    def zoom_by(self,factor):
        # Fit modes may report a zoom factor independent of the viewport. The
        # actual fitted scale is computed from the displayed page dimensions.
        current=self.zoomFactor()
        if self.zoomMode()!=QPdfView.ZoomMode.Custom and self.document() and self.document().pageCount():
            size=self.document().pagePointSize(max(0,self.pageNavigator().currentPage()))
            if size.width()>0 and size.height()>0:
                margin=self.documentMargins()
                sx=max(1,self.viewport().width()-margin.left()-margin.right())/size.width()
                sy=max(1,self.viewport().height()-margin.top()-margin.bottom())/size.height()
                # Qt maps PDF points into screen pixels using 96/72 (logical DPI).
                current=(min(sx,sy) if self.zoomMode()==QPdfView.ZoomMode.FitInView else sx)*72/max(1,self.logicalDpiX())
        self.setZoomMode(QPdfView.ZoomMode.Custom)
        self.setZoomFactor(max(.05,min(12.,current*factor)))

    def eventFilter(self,obj,event):
        if obj is self.viewport():
            kind=event.type()
            if kind==QEvent.Type.Wheel and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.zoom_by(1.25 if event.angleDelta().y()>0 else .8);return True
            if kind==QEvent.Type.MouseButtonPress and event.button() in (Qt.MouseButton.LeftButton,Qt.MouseButton.MiddleButton):
                self._drag=(event.position().toPoint(),self.horizontalScrollBar().value(),self.verticalScrollBar().value())
                self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor);return True
            if kind==QEvent.Type.MouseMove and self._drag:
                origin,h,v=self._drag;delta=event.position().toPoint()-origin
                self.horizontalScrollBar().setValue(h-delta.x());self.verticalScrollBar().setValue(v-delta.y());return True
            if kind in (QEvent.Type.MouseButtonRelease,QEvent.Type.Leave) and self._drag:
                self._drag=None;self.viewport().setCursor(Qt.CursorShape.OpenHandCursor);return True
        return super().eventFilter(obj,event)

class PlantLayoutDialog(QDialog):
    def __init__(self,parent,database,plant,reference,root=None):
        super().__init__(parent);self.store=PlantLayouts(database);self.plant=plant;self.root=root;self.records=[];self.active=None;self.pdf_path=None
        self.setWindowTitle(tr("Plant Layout Viewer")+" | "+plant["name"])
        self.resize(1380,820);self.setMinimumSize(870,570)
        outer=QVBoxLayout(self);outer.setContentsMargins(18,14,18,14);outer.setSpacing(10)
        header=QHBoxLayout();titles=QVBoxLayout();titles.setSpacing(3)
        titles.addWidget(label("Plant Layout Viewer","title"));titles.addWidget(label(reference+"  ·  "+plant["name"],"muted"));header.addLayout(titles,1)
        header.addWidget(button("Close",self.accept));outer.addLayout(header)

        split=QSplitter(Qt.Orientation.Horizontal);split.setChildrenCollapsible(False);split.setHandleWidth(8);outer.addWidget(split,1)
        left=QFrame();left.setObjectName("card");left.setMinimumWidth(290);left.setMaximumWidth(480)
        a=QVBoxLayout(left);a.setContentsMargins(12,12,12,12);a.setSpacing(9)
        a.addWidget(label("Plant layouts / revisions","section"))
        self.table=QTableWidget(0,3);self.table.setHorizontalHeaderLabels([tr("Layout name"),tr("Revision"),tr("Current")])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection);self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(36);self.table.setAlternatingRowColors(True);self.table.setShowGrid(False)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents)
        self.table.setMinimumHeight(160);a.addWidget(self.table,1)
        actions=QGridLayout();actions.setHorizontalSpacing(6);actions.setVerticalSpacing(7)
        self.add_btn=button("+ Add layout",self.add,True);actions.addWidget(self.add_btn,0,0,1,2)
        self.edit_btn=button("Edit / relink",self.edit);actions.addWidget(self.edit_btn,1,0)
        self.current_btn=button("Set current",self.set_current);actions.addWidget(self.current_btn,1,1)
        self.remove_btn=button("Remove link",self.remove);actions.addWidget(self.remove_btn,2,0)
        self.refresh_btn=button("Refresh",lambda:self.refresh(self.active["id"] if self.active else None));actions.addWidget(self.refresh_btn,2,1)
        a.addLayout(actions)
        self.link=label("","muted");self.link.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);self.link.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.link.setMaximumHeight(80);a.addWidget(self.link)
        self.link_status=label("","muted");a.addWidget(self.link_status)
        a.addWidget(label("Links only — original files are not modified.","muted"))
        split.addWidget(left)

        viewer=QFrame();viewer.setObjectName("card");b=QVBoxLayout(viewer);b.setContentsMargins(12,12,12,12);b.setSpacing(8)
        top=QHBoxLayout();self.file_title=label("Layout preview","section");top.addWidget(self.file_title,1)
        self.external_btn=button("Open original",self.open_external,True);top.addWidget(self.external_btn);b.addLayout(top)
        toolbar=QHBoxLayout();self.fit_btn=button("Fit page",self.fit);self.width_btn=button("Fit width",self.fit_width)
        self.minus=button("−",lambda:self.pdf.zoom_by(.8));self.plus=button("+",lambda:self.pdf.zoom_by(1.25))
        self.minus.setAccessibleName(tr("Zoom out"));self.plus.setAccessibleName(tr("Zoom in"))
        for c in (self.fit_btn,self.width_btn,self.minus,self.plus):toolbar.addWidget(c)
        toolbar.addStretch();self.page_caption=label("Page","muted",False);toolbar.addWidget(self.page_caption)
        self.page=QSpinBox();self.page.setMinimum(1);self.page.setMaximum(1);self.page.setFixedWidth(65);self.page.setAccessibleName(tr("Page"));toolbar.addWidget(self.page)
        self.total=label("/ 0","muted",False);toolbar.addWidget(self.total);b.addLayout(toolbar)
        self.stack=QStackedWidget();b.addWidget(self.stack,1)
        empty=QWidget();em=QVBoxLayout(empty);em.addStretch()
        self.empty_title=label("No layout selected","title");self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_body=label("Add a PDF drawing to view it inside eMS.","muted");self.empty_body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        em.addWidget(self.empty_title);em.addWidget(self.empty_body);em.addStretch();self.stack.addWidget(empty)
        self.pdf=PanPdfView();self.pdf_buffer=QBuffer(self);self.document=QPdfDocument(self);self.pdf.setDocument(self.document);self.stack.addWidget(self.pdf)
        self.document.statusChanged.connect(self.document_status)
        self.pdf.pageNavigator().currentPageChanged.connect(self.page_changed)
        self.page.valueChanged.connect(self.goto_page)
        self.pdf_controls=[self.fit_btn,self.width_btn,self.minus,self.plus,self.page]
        self.help=label("Drag to pan  ·  Ctrl + mouse wheel to zoom","muted",False);b.addWidget(self.help)
        split.addWidget(viewer);split.setStretchFactor(0,0);split.setStretchFactor(1,1);split.setSizes([335,1010])
        self.table.itemSelectionChanged.connect(self.select)
        self.refresh()

    def warn(self,exc):QMessageBox.warning(self,"eMS",tr(str(exc)))

    def selected(self):
        row=self.table.currentRow()
        return self.records[row] if 0<=row<len(self.records) and self.table.selectedItems() else None

    def refresh(self,selected_id=None):
        try:self.records=self.store.list(self.plant["id"])
        except Exception as exc:self.warn(exc);return
        self.table.blockSignals(True);self.table.setRowCount(0)
        row_select=0
        for i,record in enumerate(self.records):
            self.table.insertRow(i)
            vals=(record["name"],record["revision"] or "—","✓" if record["is_current"] else "")
            for j,val in enumerate(vals):
                item=QTableWidgetItem(val);item.setToolTip(val);self.table.setItem(i,j,item)
            if record["id"]==selected_id:row_select=i
        if self.records:self.table.selectRow(row_select)
        self.table.blockSignals(False);self.select()

    def path(self):
        if not self.active:return None
        try:return resolve_reference(self.active,self.root)
        except ValueError:return None

    def close_pdf(self):
        self.pdf_path=None
        self.document.close()
        self.pdf_buffer.close()
        self.pdf_buffer.setData(b"")

    def select(self):
        self.active=self.selected()
        self.close_pdf()
        self.stack.setCurrentIndex(0);self.pdf_enabled(False)
        self.edit_btn.setEnabled(bool(self.active));self.remove_btn.setEnabled(bool(self.active))
        self.current_btn.setEnabled(bool(self.active and not self.active["is_current"]))
        self.external_btn.setEnabled(False);self.file_title.setText(tr("Layout preview"));self.link.clear();self.link_status.clear()
        if not self.active:
            self.empty(tr("No layout selected"),tr("Add a PDF drawing to view it inside eMS."));return
        self.file_title.setText(self.active["name"]+("  ·  "+self.active["revision"] if self.active["revision"] else ""))
        path=self.path();shown=str(path or self.active["path"])
        self.link.setText(shown);self.link.setToolTip(shown)
        try:available=bool(path and path.is_file())
        except OSError:available=False
        self.external_btn.setEnabled(available)
        if not available:
            self.link_status.setText(tr("File not available"))
            self.empty(tr("File not available"),tr("Use Edit / relink to select the original file again."));return
        self.link_status.setText(tr("Linked file available"))
        if path.suffix.lower()!=".pdf":
            self.empty(tr("CAD file linked"),tr("Open the DWG or DXF in your installed CAD application. Export a PDF to preview it inside eMS."));return
        # Preview an in-memory, read-only snapshot rather than holding the
        # original file open for the lifetime of the Windows PDF document.
        try:
            with path.open("rb") as source:data=source.read(MAX_PREVIEW_BYTES+1)
            if len(data)>MAX_PREVIEW_BYTES:
                self.empty(tr("PDF exceeds preview limit"),tr("PDF files over 256 MiB can be opened with Open original."));return
            self.pdf_buffer.setData(data)
            del data
            if not self.pdf_buffer.open(QIODevice.OpenModeFlag.ReadOnly):
                raise OSError("Could not open the PDF for preview.")
        except (OSError,MemoryError):
            self.empty(tr("PDF cannot be previewed"),tr("Could not read the PDF. Use Open original or relink the file."));return
        self.pdf_path=path
        self.document.load(self.pdf_buffer)
        if self.document.status()==QPdfDocument.Status.Ready:
            self.document_status(QPdfDocument.Status.Ready)
        elif self.document.status()==QPdfDocument.Status.Error:
            self.empty(tr("PDF cannot be previewed"),tr("The PDF may be damaged or password-protected. Use Open original."))
        else:
            self.empty(tr("Loading PDF…"),tr("Preparing the read-only drawing preview."))

    def empty(self,title,body):
        self.stack.setCurrentIndex(0);self.empty_title.setText(title);self.empty_body.setText(body);self.pdf_enabled(False)

    def pdf_enabled(self,on):
        for widget in self.pdf_controls:widget.setEnabled(on)
        self.help.setVisible(on)
        if not on:
            self.page.blockSignals(True);self.page.setRange(1,1);self.page.setValue(1);self.page.blockSignals(False);self.total.setText("/ 0")

    def document_status(self,status):
        if self.pdf_path is None:return
        if status==QPdfDocument.Status.Ready and self.document.pageCount()>0:
            self.pdf.setZoomMode(QPdfView.ZoomMode.FitInView);self.stack.setCurrentWidget(self.pdf)
            self.page.blockSignals(True);self.page.setRange(1,self.document.pageCount());self.page.setValue(1);self.page.blockSignals(False)
            self.total.setText("/ "+str(self.document.pageCount()));self.pdf_enabled(True)
            self.pdf.pageNavigator().jump(0,QPointF(0,0),self.pdf.zoomFactor())
        elif status==QPdfDocument.Status.Error:
            self.empty(tr("PDF cannot be previewed"),tr("The PDF may be damaged or password-protected. Use Open original."))

    def goto_page(self,value):
        if self.document.status()==QPdfDocument.Status.Ready and 1<=value<=self.document.pageCount():
            self.pdf.pageNavigator().jump(value-1,QPointF(0,0),self.pdf.zoomFactor())

    def page_changed(self,value):
        if self.document.status()==QPdfDocument.Status.Ready:
            self.page.blockSignals(True);self.page.setValue(value+1);self.page.blockSignals(False)

    def fit(self):self.pdf.setZoomMode(QPdfView.ZoomMode.FitInView)
    def fit_width(self):self.pdf.setZoomMode(QPdfView.ZoomMode.FitToWidth)

    def add(self):
        dlg=LayoutLinkDialog(self,self.root)
        if dlg.exec():
            try:ident=self.store.add(self.plant["id"],dlg.name.text(),dlg.revision.text(),dlg.chosen_path,self.root);self.refresh(ident)
            except Exception as exc:self.warn(exc)

    def edit(self):
        record=self.active
        if not record:return
        dlg=LayoutLinkDialog(self,self.root,record)
        if dlg.exec():
            try:self.store.edit(record,dlg.name.text(),dlg.revision.text(),dlg.chosen_path,self.root);self.refresh(record["id"])
            except Exception as exc:self.warn(exc)

    def set_current(self):
        if self.active:
            try:self.store.set_current(self.active);self.refresh(self.active["id"])
            except Exception as exc:self.warn(exc)

    def remove(self):
        if self.active and QMessageBox.question(self,"eMS",tr("Remove only this layout link? The original file will be kept."))==QMessageBox.StandardButton.Yes:
            try:self.store.remove(self.active);self.refresh()
            except Exception as exc:self.warn(exc)

    def open_external(self):
        path=self.path()
        try:
            if not path or not path.is_file():
                raise ValueError("Layout file is not available. Relink the file.")
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve()))):
                raise ValueError("Windows could not open the layout. Check the installed application.")
        except (OSError,ValueError) as exc:self.warn(exc)

    def done(self,result):
        self.close_pdf()
        super().done(result)
