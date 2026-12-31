"""Read the bundled guides entirely inside native Qt; no browser or PDF association."""
from pathlib import Path
from PySide6.QtCore import Qt,QPointF,QSignalBlocker
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QComboBox,QTreeView,QLineEdit,QSpinBox,QSplitter,QFileDialog,QMessageBox,
    QWidget,QApplication)
from PySide6.QtPdf import QPdfDocument,QPdfBookmarkModel,QPdfSearchModel
from PySide6.QtPdfWidgets import QPdfView
from plant_layout_ui import PanPdfView
from guide_core import bundled_guide
from i18n import tr

def button(text,fn,parent=None):
    b=QPushButton(tr(text),parent);b.clicked.connect(fn);return b

class GuideDialog(QDialog):
    def __init__(self,parent=None,manual="ems"):
        super().__init__(parent);self.setWindowTitle(tr("User Guide")+" | eMS / eMD")
        self.resize(1160,790);self.setMinimumSize(850,540)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
        outer=QVBoxLayout(self);outer.setContentsMargins(18,14,18,14);outer.setSpacing(10)
        header=QHBoxLayout();title=QLabel(tr("User Guide"));title.setObjectName("title");header.addWidget(title)
        self.manual_choice=QComboBox();self.manual_choice.addItem("eMS · R05","ems");self.manual_choice.addItem("eMD · R01","emd");header.addWidget(self.manual_choice)
        header.addStretch();header.addWidget(button("Save PDF copy",self.save_copy));header.addWidget(button("Close",self.accept));outer.addLayout(header)
        toolbar=QHBoxLayout()
        self.prev=button("‹",lambda:self.jump(self.current_page()-1));self.next=button("›",lambda:self.jump(self.current_page()+1))
        self.prev.setToolTip(tr("Previous page"));self.next.setToolTip(tr("Next page"))
        toolbar.addWidget(self.prev);self.page=QSpinBox();self.page.setKeyboardTracking(False);self.page.setMinimum(1);self.page.setPrefix(tr("Page")+" ");toolbar.addWidget(self.page);self.total=QLabel();toolbar.addWidget(self.total);toolbar.addWidget(self.next)
        toolbar.addWidget(button("Fit page",lambda:self.view.setZoomMode(QPdfView.ZoomMode.FitInView)))
        toolbar.addWidget(button("Fit width",lambda:self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)))
        toolbar.addWidget(button("−",lambda:self.view.zoom_by(.8)));toolbar.addWidget(button("+",lambda:self.view.zoom_by(1.25)))
        toolbar.addStretch();outer.addLayout(toolbar)
        splitter=QSplitter(Qt.Orientation.Horizontal);splitter.setChildrenCollapsible(False);outer.addWidget(splitter,1)
        side=QWidget();sl=QVBoxLayout(side);sl.setContentsMargins(0,0,8,0);sl.setSpacing(8)
        heading=QLabel(tr("Table of contents"));heading.setObjectName("section");sl.addWidget(heading)
        self.search=QLineEdit();self.search.setPlaceholderText(tr("Search in guide…"));self.search.setClearButtonEnabled(True);sl.addWidget(self.search)
        found=QHBoxLayout();self.result_label=QLabel();found.addWidget(self.result_label,1)
        self.prev_result=button("‹",lambda:self.find_result(-1));self.next_result=button("›",lambda:self.find_result(1))
        self.prev_result.setToolTip(tr("Previous match"));self.next_result.setToolTip(tr("Next match"))
        found.addWidget(self.prev_result);found.addWidget(self.next_result);sl.addLayout(found)
        self.toc=QTreeView();self.toc.setHeaderHidden(True);self.toc.setRootIsDecorated(False);self.toc.setWordWrap(True);self.toc.setTextElideMode(Qt.TextElideMode.ElideNone);sl.addWidget(self.toc,1)
        splitter.addWidget(side);self.view=PanPdfView(self);splitter.addWidget(self.view);splitter.setSizes([310,820]);splitter.setStretchFactor(1,1)
        self.document=QPdfDocument(self);self.bookmarks=QPdfBookmarkModel(self);self.bookmarks.setDocument(self.document)
        self.toc.setModel(self.bookmarks);self.search_model=QPdfSearchModel(self);self.search_model.setDocument(self.document)
        self.view.setDocument(self.document);self.view.setSearchModel(self.search_model)
        self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        self.search_model.countChanged.connect(self.update_matches)
        self.search.textChanged.connect(self.start_search);self.search.returnPressed.connect(lambda:self.find_result(1))
        self.toc.clicked.connect(self.select_bookmark);self.page.valueChanged.connect(lambda n:self.jump(n-1))
        self.view.pageNavigator().currentPageChanged.connect(self.on_page)
        self.manual_choice.setCurrentIndex(max(0,self.manual_choice.findData(manual)));self.manual_choice.currentIndexChanged.connect(self.load_manual)
        self.result_index=-1;self.load_manual()

    def load_manual(self,*_):
        self.search.clear();self.search_model.setSearchString("");self.result_index=-1
        self.document.close()
        self.path=bundled_guide(self.manual_choice.currentData())
        error=self.document.load(str(self.path))
        if error!=QPdfDocument.Error.None_ or self.document.status()!=QPdfDocument.Status.Ready:
            raise ValueError(tr("Could not load the bundled guide."))
        self.page.setMaximum(self.document.pageCount());self.total.setText("/ "+str(self.document.pageCount()))
        self.toc.expandAll();self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth);self.jump(0);self.on_page(0);self.update_matches()

    def current_page(self):
        return max(0,self.view.pageNavigator().currentPage())

    def jump(self,page,location=None):
        if self.document.pageCount():
            page=max(0,min(page,self.document.pageCount()-1))
            self.view.pageNavigator().jump(page,location if location is not None else QPointF(0,0))
            self.on_page(page)

    def on_page(self,page):
        with QSignalBlocker(self.page):self.page.setValue(max(1,page+1))
        self.prev.setEnabled(page>0);self.next.setEnabled(page+1<self.document.pageCount())
        for row in range(self.bookmarks.rowCount()):
            idx=self.bookmarks.index(row,0)
            if idx.data(QPdfBookmarkModel.Role.Page)==page:
                self.toc.setCurrentIndex(idx);break

    def select_bookmark(self,index):
        p=index.data(QPdfBookmarkModel.Role.Page)
        if p is not None:self.jump(int(p))

    def start_search(self,value):
        self.result_index=-1;self.search_model.setSearchString(value.strip());self.update_matches()

    def update_matches(self,*_):
        n=self.search_model.count();self.prev_result.setEnabled(n>0);self.next_result.setEnabled(n>0)
        self.result_label.setText((f"{self.result_index+1}/{n}" if self.result_index>=0 else tr("{count} matches",count=n)) if self.search.text().strip() else "")

    def find_result(self,direction):
        n=self.search_model.count()
        if not n:return
        self.result_index=(self.result_index+direction)%n if self.result_index>=0 else (0 if direction>0 else n-1)
        hit=self.search_model.resultAtIndex(self.result_index)
        self.jump(hit.page());self.view.setCurrentSearchResultIndex(self.result_index);self.update_matches()

    def save_copy(self):
        dest,_=QFileDialog.getSaveFileName(self,tr("Save PDF copy"),self.path.name,"PDF (*.pdf)")
        if not dest:return
        try:
            # The bundled guide itself is immutable; explicit Save As only.
            target=Path(dest)
            if target.resolve()==self.path.resolve():return
            target.write_bytes(self.path.read_bytes())
        except OSError as exc:QMessageBox.warning(self,tr("User Guide"),str(exc))

def open_guide(parent,manual="ems"):
    try:
        reader=GuideDialog(parent,manual)
        reader.exec()
        return reader.path
    except (OSError,ValueError) as exc:
        QMessageBox.warning(parent,tr("User Guide"),str(exc))
        return None
