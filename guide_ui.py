"""Native help centre: readable chapter articles and an optional embedded PDF.
No browser, external PDF reader, or Internet connection is needed.
"""
from pathlib import Path
import html
import re
from PySide6.QtCore import Qt,QPointF,QSignalBlocker,QSize
from PySide6.QtGui import QKeySequence,QShortcut
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QButtonGroup,
    QLineEdit,QSpinBox,QAbstractSpinBox,QFileDialog,QMessageBox,QFrame,QWidget,QScrollArea,QListWidget,
    QListWidgetItem,QStackedWidget,QSizePolicy,QProgressBar)
from PySide6.QtPdf import QPdfDocument,QPdfBookmarkModel,QPdfSearchModel
from PySide6.QtPdfWidgets import QPdfView
from plant_layout_ui import PanPdfView
from guide_core import bundled_guide,read_manuals,matching_chapters
from i18n import tr

GUIDE_STYLE = """
QDialog#helpCenter {background:#F2F3F4;}
QWidget {font-family:'Segoe UI';font-size:13px;color:#272E34;background:transparent;}
QLabel {background:transparent;border:0;}
QFrame#guideHeader {background:#252A30;border:0;}
QLabel#guideBrand {background:#EB872B;border-radius:9px;color:#20272E;font-size:18px;font-weight:800;padding:7px;}
QLabel#guideHeadTitle {color:#FFFFFF;font-size:19px;font-weight:700;}
QLabel#guideHeadSub {color:#B6C0C8;font-size:12px;}
QLabel#guideHeaderDivider {background:#4B535A;}
QPushButton {background:#FFFFFF;border:1px solid #D7DBDF;border-radius:7px;padding:8px 12px;color:#36414A;font-weight:600;}
QPushButton:hover {background:#F6F7F8;border-color:#B9C1C8;}
QPushButton:pressed {background:#E9ECEF;}
QPushButton:focus {border:1px solid #E67E22;}
QPushButton:disabled {background:#F3F4F5;color:#929BA3;border-color:#E4E6E8;}
QPushButton#headerButton {background:#373E45;color:#FFFFFF;border:1px solid #505A63;padding:9px 13px;}
QPushButton#headerButton:hover {background:#48525A;border-color:#74818C;}
QPushButton#downloadButton {background:#E67E22;color:#20272E;border:1px solid #E67E22;padding:9px 13px;font-weight:700;}
QPushButton#downloadButton:hover {background:#F49A4A;}
QPushButton#docToggle {background:#393F45;color:#D3D9DF;border:1px solid #505962;border-radius:6px;padding:8px 14px;min-width:48px;}
QPushButton#docToggle:checked {background:#FFFFFF;color:#21292F;border-color:#FFFFFF;font-weight:750;}
QPushButton#docToggle:hover:!checked {background:#515960;}
QFrame#sidebar {background:#FFFFFF;border:0;border-right:1px solid #DFE3E6;}
QLabel#sideTitle {font-size:15px;font-weight:750;color:#25313B;}
QLabel#sideHint {font-size:11px;color:#6B7882;}
QLineEdit#guideSearch {background:#F4F6F7;color:#29343E;border:1px solid #D9DEE2;border-radius:8px;padding:10px 12px;font-size:13px;selection-background-color:#F7DABF;}
QLineEdit#guideSearch:focus {border:1px solid #E67E22;background:white;}
QListWidget#chapterList {background:#FFFFFF;border:0;outline:0;selection-background-color:transparent;padding:0;}
QListWidget#chapterList::item {border:0;padding:0;background:transparent;}
QListWidget#chapterList::item:selected {background:transparent;}
QFrame#chapterRow {background:transparent;border:1px solid transparent;border-radius:8px;}
QFrame#chapterRow:hover {background:#F3F5F6;}
QFrame#chapterRow[current="true"] {background:#FEF0E3;border:1px solid #F2D0AA;}
QLabel#chapterNumber {background:#EDF0F2;border-radius:6px;color:#596670;font-size:11px;font-weight:700;}
QFrame#chapterRow[current="true"] QLabel#chapterNumber {background:#E67E22;color:#25303A;}
QLabel#chapterName {color:#3B4852;font-size:12px;font-weight:600;}
QFrame#chapterRow[current="true"] QLabel#chapterName {color:#95420B;font-weight:750;}
QFrame#sideFoot {background:#F5F7F8;border:1px solid #E3E7E9;border-radius:8px;}
QProgressBar#chapterProgress {background:#E4E8EB;border:0;border-radius:3px;min-height:5px;max-height:5px;}
QProgressBar#chapterProgress::chunk {background:#E67E22;border-radius:3px;}
QFrame#workspaceBar {background:#FFFFFF;border:0;border-bottom:1px solid #DDE2E5;}
QLabel#breadcrumb {font-size:12px;color:#65737D;font-weight:600;}
QLabel#chapterMeta {font-size:12px;color:#68757E;}
QPushButton#viewToggle {border:1px solid transparent;background:#F1F3F5;border-radius:6px;padding:7px 13px;}
QPushButton#viewToggle:checked {background:#FFFFFF;color:#A3480A;border-color:#D6DBDF;font-weight:750;}
QPushButton#viewToggle:hover:!checked {background:#E7EAED;}
QScrollArea#articleScroll {background:#F2F3F4;border:0;}
QWidget#articleCanvas {background:#F2F3F4;}
QFrame#articleCard {background:#FFFFFF;border:1px solid #DDE2E5;border-radius:12px;}
QLabel#articleKicker {font-size:12px;font-weight:750;letter-spacing:1px;color:#B9500D;}
QLabel#articleTitle {font-size:30px;font-weight:750;color:#253039;}
QLabel#articleIntro {font-size:15px;color:#65727D;}
QLabel#articleRule {background:#E2E6E9;}
QLabel#sectionTitle {font-size:18px;font-weight:750;color:#29353F;}
QLabel#stepNumber {background:#FFF0E2;border:1px solid #F8D7B9;border-radius:10px;color:#A8490C;font-size:12px;font-weight:750;}
QLabel#stepText {font-size:14px;color:#35434E;}
QFrame#noteCard {background:#F2F6F8;border:1px solid #DCE5EA;border-left:3px solid #D57723;border-radius:8px;}
QLabel#noteTitle {font-size:13px;font-weight:750;color:#A3480A;}
QLabel#noteText {font-size:13px;color:#485965;}
QFrame#navigationBar {background:#FFFFFF;border:0;border-top:1px solid #DDE2E5;}
QPushButton#nextChapter {background:#E67E22;color:#252C32;border:1px solid #E67E22;font-weight:750;}
QPushButton#nextChapter:hover {background:#F59741;}
QPushButton#nextChapter:disabled {background:#F1F2F3;border-color:#E3E6E9;color:#929BA3;}
QFrame#pdfTools {background:white;border:0;border-bottom:1px solid #DDE2E5;}
QSpinBox {background:white;border:1px solid #D7DBDF;border-radius:6px;padding:7px 9px;}
QScrollBar:vertical {background:transparent;width:9px;margin:0;}
QScrollBar:horizontal {background:transparent;height:9px;margin:0;}
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {background:#BCC5CC;border-radius:4px;min-width:22px;min-height:22px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical,QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0;height:0;}
"""

def label(text="",name=None,wrap=False,selectable=False):
    w=QLabel(text)
    if name:w.setObjectName(name)
    w.setWordWrap(wrap)
    if selectable:w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return w

def button(text,fn,name=None,tip=None):
    b=QPushButton(tr(text));b.clicked.connect(fn);b.setCursor(Qt.CursorShape.PointingHandCursor)
    if name:b.setObjectName(name)
    if tip:b.setToolTip(tr(tip));b.setAccessibleName(tr(tip))
    return b

def row_layout(parent=None,margins=(0,0,0,0),gap=8):
    l=QHBoxLayout(parent);l.setContentsMargins(*margins);l.setSpacing(gap);return l

def column_layout(parent=None,margins=(0,0,0,0),gap=8):
    l=QVBoxLayout(parent);l.setContentsMargins(*margins);l.setSpacing(gap);return l

def frame(name):
    f=QFrame();f.setObjectName(name);return f

def repaint_property(w,key,value):
    w.setProperty(key,value);w.style().unpolish(w);w.style().polish(w);w.update()

class GuideDialog(QDialog):
    def __init__(self,parent=None,manual="ems"):
        super().__init__(parent)
        self.setObjectName("helpCenter");self.setStyleSheet(GUIDE_STYLE)
        self.setWindowTitle(tr("User Guide")+" | eMS / eMD")
        self.resize(1240,820);self.setMinimumSize(850,560)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
        self.manuals=read_manuals();self.manual_key=manual if manual in self.manuals else "ems"
        self.chapter=0;self.result_index=-1;self.matches=[];self.rows=[];self._loading=False;self._pdf_mode=False
        outer=column_layout(self,gap=0)

        header=frame("guideHeader");h=row_layout(header,(20,13,20,13),12)
        self.brand=label("eMS","guideBrand");self.brand.setFixedSize(47,43);self.brand.setAlignment(Qt.AlignmentFlag.AlignCenter);h.addWidget(self.brand)
        head=column_layout(gap=2);head.addWidget(label(tr("Help Center"),"guideHeadTitle"));head.addWidget(label(tr("Engineering knowledge base"),"guideHeadSub"));h.addLayout(head)
        h.addStretch()
        self.docs_group=QButtonGroup(self);self.docs_group.setExclusive(True);self.doc_buttons={}
        for key,name in (("ems","eMS"),("emd","eMD")):
            b=button(name,lambda _=False,k=key:self.set_manual(k),"docToggle")
            b.setCheckable(True);self.docs_group.addButton(b);self.doc_buttons[key]=b;h.addWidget(b)
        h.addSpacing(8)
        h.addWidget(button("Save PDF copy",self.save_copy,"downloadButton"))
        h.addWidget(button("Close",self.accept,"headerButton"))
        outer.addWidget(header)

        body=QWidget();body_layout=row_layout(body,gap=0);outer.addWidget(body,1)
        side=frame("sidebar");side.setFixedWidth(292)
        sl=column_layout(side,(16,18,16,14),10)
        sl.addWidget(label(tr("Table of contents"),"sideTitle"))
        self.manual_caption=label("","sideHint");sl.addWidget(self.manual_caption)
        self.search=QLineEdit();self.search.setObjectName("guideSearch");self.search.setPlaceholderText(tr("Search in guide…"));self.search.setClearButtonEnabled(True);sl.addWidget(self.search)
        found=row_layout(gap=5);self.result_label=label("","sideHint",True);found.addWidget(self.result_label,1)
        self.prev_result=button("‹",lambda:self.find_result(-1),tip="Previous match");self.next_result=button("›",lambda:self.find_result(1),tip="Next match")
        for b in (self.prev_result,self.next_result):b.setFixedSize(30,29);found.addWidget(b)
        sl.addLayout(found)
        self.toc=QListWidget();self.toc.setObjectName("chapterList");self.toc.setSpacing(2);self.toc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);self.toc.itemActivated.connect(self._select_item)
        self.toc.itemClicked.connect(self._select_item);sl.addWidget(self.toc,1)
        self.side_foot=frame("sideFoot");sf=column_layout(self.side_foot,(12,11,12,11),7)
        self.progress_caption=label("","sideHint");sf.addWidget(self.progress_caption)
        self.progress=QProgressBar();self.progress.setObjectName("chapterProgress");self.progress.setTextVisible(False);sf.addWidget(self.progress)
        sl.addWidget(self.side_foot);body_layout.addWidget(side)

        right=QWidget();rl=column_layout(right,gap=0);body_layout.addWidget(right,1)
        bar=frame("workspaceBar");bl=row_layout(bar,(20,11,20,11),8)
        self.breadcrumb=label("","breadcrumb");bl.addWidget(self.breadcrumb,1)
        self.view_group=QButtonGroup(self);self.view_group.setExclusive(True)
        self.article_toggle=button("Article",lambda:self.set_pdf_mode(False),"viewToggle")
        self.pdf_toggle=button("PDF view",lambda:self.set_pdf_mode(True),"viewToggle")
        for b in (self.article_toggle,self.pdf_toggle):b.setCheckable(True);self.view_group.addButton(b);bl.addWidget(b)
        self.article_toggle.setChecked(True);rl.addWidget(bar)
        self.stack=QStackedWidget();rl.addWidget(self.stack,1)

        self.scroll=QScrollArea();self.scroll.setObjectName("articleScroll");self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter);self.stack.addWidget(self.scroll)

        pdf_panel=QWidget();pv=column_layout(pdf_panel,gap=0);self.stack.addWidget(pdf_panel)
        self.pdf_tools=frame("pdfTools");pt=row_layout(self.pdf_tools,(18,8,18,8),6)
        self.pdf_prev=button("‹",lambda:self.jump(self.current_page()-1),tip="Previous page");pt.addWidget(self.pdf_prev)
        self.page=QSpinBox();self.page.setKeyboardTracking(False);self.page.setMinimum(1);self.page.setPrefix(tr("Page")+" ");self.page.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons);self.page.setFixedWidth(90);pt.addWidget(self.page)
        self.total=label("","chapterMeta");pt.addWidget(self.total);self.pdf_next=button("›",lambda:self.jump(self.current_page()+1),tip="Next page");pt.addWidget(self.pdf_next);pt.addSpacing(8)
        pt.addWidget(button("Fit page",lambda:self.view.setZoomMode(QPdfView.ZoomMode.FitInView)))
        pt.addWidget(button("Fit width",lambda:self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)))
        pt.addWidget(button("−",lambda:self.view.zoom_by(.8),tip="Zoom out"));pt.addWidget(button("+",lambda:self.view.zoom_by(1.25),tip="Zoom in"))
        pt.addStretch();pv.addWidget(self.pdf_tools)
        self.view=PanPdfView(self);self.view.setStyleSheet("QPdfView {background:#E2E6E9;border:0;}");pv.addWidget(self.view,1)
        self.document=QPdfDocument(self);self.bookmarks=QPdfBookmarkModel(self);self.bookmarks.setDocument(self.document)
        self.search_model=QPdfSearchModel(self);self.search_model.setDocument(self.document)
        self.view.setDocument(self.document);self.view.setSearchModel(self.search_model)
        self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        self.search_model.countChanged.connect(self.update_matches)
        self.view.pageNavigator().currentPageChanged.connect(self._pdf_page_changed)
        self.page.valueChanged.connect(lambda n:self.jump(n-1))

        footer=frame("navigationBar");fl=row_layout(footer,(20,12,20,12),10)
        self.prev=button("Previous chapter",lambda:self.jump(self.chapter-1));fl.addWidget(self.prev)
        fl.addStretch();self.chapter_meta=label("","chapterMeta");fl.addWidget(self.chapter_meta);fl.addStretch()
        self.next=button("Next chapter",lambda:self.jump(self.chapter+1),"nextChapter");fl.addWidget(self.next);rl.addWidget(footer)
        self.search.textChanged.connect(self.start_search);self.search.returnPressed.connect(lambda:self.find_result(1))
        QShortcut(QKeySequence("Ctrl+F"),self,activated=lambda:(self.search.setFocus(),self.search.selectAll()))
        self.set_manual(self.manual_key,force=True)

    @property
    def manual(self):
        return self.manuals[self.manual_key]

    def set_manual(self,key,force=False):
        if not force and key==self.manual_key:return
        self._loading=True;self.manual_key=key;self.doc_buttons[key].setChecked(True)
        self.brand.setText(self.manual["name"]);self.chapter=0;self.result_index=-1
        with QSignalBlocker(self.search):self.search.clear()
        self.search_model.setSearchString("")
        self.path=bundled_guide(key);self.document.close();error=self.document.load(str(self.path))
        if error!=QPdfDocument.Error.None_ or self.document.status()!=QPdfDocument.Status.Ready:
            self._loading=False;raise ValueError(tr("Could not load the bundled guide."))
        if self.document.pageCount()!=len(self.manual["chapters"]):
            self._loading=False;raise ValueError(tr("Could not load the bundled guide."))
        with QSignalBlocker(self.page):self.page.setMaximum(self.document.pageCount())
        self.total.setText("/ "+str(self.document.pageCount()))
        self.manual_caption.setText(self.manual["name"]+"  ·  "+self.manual["revision"].split(" · ")[0])
        self._rebuild_toc();self._loading=False
        self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth);self.jump(0);self.start_search("")

    def _rebuild_toc(self):
        self.toc.clear();self.rows=[]
        for n,ch in enumerate(self.manual["chapters"]):
            item=QListWidgetItem();item.setData(Qt.ItemDataRole.UserRole,n);item.setSizeHint(QSize(0,46));item.setToolTip(ch["title"])
            self.toc.addItem(item)
            f=frame("chapterRow");f.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            l=row_layout(f,(8,5,8,5),9)
            number=label(f"{n+1:02d}","chapterNumber");number.setFixedSize(28,27);number.setAlignment(Qt.AlignmentFlag.AlignCenter);l.addWidget(number)
            title=label(ch["title"],"chapterName",True);title.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred);l.addWidget(title,1);self.toc.setItemWidget(item,f);self.rows.append(f)
            item.setData(Qt.ItemDataRole.AccessibleTextRole,ch["title"])

    def _select_item(self,item):
        if item is not None:self.jump(int(item.data(Qt.ItemDataRole.UserRole)))

    def _highlight(self,value):
        # Escape all text; optional exact-match emphasis. Search itself is accent-insensitive.
        query=self.search.text().strip()
        if not query:return html.escape(str(value))
        parts=re.split("("+re.escape(query)+")",str(value),flags=re.IGNORECASE)
        return "".join(('<span style="background-color:#FFDDAA;color:#51320B;">'+html.escape(p)+'</span>') if i%2 else html.escape(p) for i,p in enumerate(parts))

    def _text(self,value,name):
        w=label(self._highlight(value),name,True,True);w.setTextFormat(Qt.TextFormat.RichText);w.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred);return w

    def render_article(self):
        old=self.scroll.takeWidget()
        if old:old.deleteLater()
        c=self.manual["chapters"][self.chapter]
        canvas=QWidget();canvas.setObjectName("articleCanvas")
        canvas_layout=row_layout(canvas,(24,24,24,28),0)
        canvas_layout.addStretch()
        card=frame("articleCard");card.setMaximumWidth(900);card.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Maximum)
        l=column_layout(card,(34,30,34,30),12)
        l.addWidget(label(tr("Chapter")+" "+f"{self.chapter+1:02d} / {len(self.manual['chapters']):02d}","articleKicker"))
        l.addWidget(self._text(c["title"],"articleTitle"));l.addWidget(self._text(c["intro"],"articleIntro"))
        line=label("","articleRule");line.setFixedHeight(1);l.addSpacing(4);l.addWidget(line);l.addSpacing(4)
        for section in c["sections"]:
            l.addWidget(self._text(section["title"],"sectionTitle"))
            for i,step in enumerate(section["steps"]):
                entry=QWidget();el=row_layout(entry,gap=12)
                number=label(str(i+1),"stepNumber");number.setAlignment(Qt.AlignmentFlag.AlignCenter);number.setFixedSize(26,26)
                el.addWidget(number,0,Qt.AlignmentFlag.AlignTop);el.addWidget(self._text(step,"stepText"),1)
                l.addWidget(entry)
            l.addSpacing(10)
        if c.get("note"):
            note=frame("noteCard");nl=column_layout(note,(15,12,15,12),5)
            nl.addWidget(label(tr("Important note"),"noteTitle"));nl.addWidget(self._text(c["note"],"noteText"));l.addWidget(note)
        canvas_layout.addWidget(card,100,Qt.AlignmentFlag.AlignTop);canvas_layout.addStretch()
        self.scroll.setWidget(canvas);self.scroll.verticalScrollBar().setValue(0)

    def current_page(self):
        return self.chapter

    def jump(self,page,location=None):
        if self._loading:return
        page=max(0,min(page,len(self.manual["chapters"])-1))
        changed=page!=self.chapter
        self.chapter=page
        if self._pdf_mode:
            if self.view.pageNavigator().currentPage()!=page or location is not None:
                self.view.pageNavigator().jump(page,location if location is not None else QPointF(0,0))
        if changed or self.scroll.widget() is None or not self._pdf_mode:self.render_article()
        self._update_chapter()

    def _pdf_page_changed(self,page):
        if self._loading or not self._pdf_mode or page<0:return
        self.chapter=page;self._update_chapter()

    def _update_chapter(self):
        count=len(self.manual["chapters"]);page=self.chapter
        with QSignalBlocker(self.page):self.page.setValue(page+1)
        for b in (self.prev,self.pdf_prev):b.setEnabled(page>0)
        for b in (self.next,self.pdf_next):b.setEnabled(page<count-1)
        self.chapter_meta.setText(tr("Chapter")+" "+str(page+1)+" / "+str(count))
        self.breadcrumb.setText(self.manual["name"]+"  /  "+tr("User Guide")+"  /  "+f"{page+1:02}")
        self.progress.setMaximum(count);self.progress.setValue(page+1);self.progress_caption.setText(tr("Chapter")+" "+str(page+1)+" / "+str(count))
        for n,w in enumerate(self.rows):repaint_property(w,"current",n==page)
        item=self.toc.item(page)
        if item is not None and not item.isHidden():
            with QSignalBlocker(self.toc):self.toc.setCurrentItem(item)
            self.toc.scrollToItem(item)

    def set_pdf_mode(self,enabled):
        self._pdf_mode=bool(enabled);self.pdf_toggle.setChecked(enabled);self.article_toggle.setChecked(not enabled)
        self.stack.setCurrentIndex(1 if enabled else 0);self.result_index=-1
        if enabled:
            self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
            self.view.pageNavigator().jump(self.chapter,QPointF(0,0))
        else:self.render_article()
        self.start_search(self.search.text());self._update_chapter()

    def select_bookmark(self,index):
        p=index.data(QPdfBookmarkModel.Role.Page)
        if p is not None:self.jump(int(p))

    def start_search(self,value):
        if self._loading:return
        self.result_index=-1;self.matches=matching_chapters(self.manual,value)
        for n in range(self.toc.count()):self.toc.item(n).setHidden(n not in self.matches)
        self.search_model.setSearchString(value.strip())
        if not self._pdf_mode and self.scroll.widget():self.render_article()
        self.update_matches()

    def update_matches(self,*_):
        if self._loading:return
        searching=bool(self.search.text().strip())
        n=self.search_model.count() if self._pdf_mode else len(self.matches)
        self.prev_result.setVisible(searching);self.next_result.setVisible(searching)
        self.prev_result.setEnabled(searching and n>0);self.next_result.setEnabled(searching and n>0)
        if not searching:self.result_label.setText(tr("{count} chapters",count=len(self.manual["chapters"])))
        elif self._pdf_mode:self.result_label.setText(f"{self.result_index+1}/{n}" if self.result_index>=0 else tr("{count} matches",count=n))
        else:self.result_label.setText(tr("{count} chapters found",count=n) if n else tr("No matching chapters"))

    def find_result(self,direction):
        if not self.search.text().strip():return
        n=self.search_model.count() if self._pdf_mode else len(self.matches)
        if not n:return
        self.result_index=(self.result_index+direction)%n if self.result_index>=0 else (0 if direction>0 else n-1)
        if self._pdf_mode:
            hit=self.search_model.resultAtIndex(self.result_index);self.jump(hit.page());self.view.setCurrentSearchResultIndex(self.result_index)
        else:self.jump(self.matches[self.result_index])
        self.update_matches()

    def save_copy(self):
        dest,_=QFileDialog.getSaveFileName(self,tr("Save PDF copy"),self.path.name,"PDF (*.pdf)")
        if not dest:return
        try:
            target=Path(dest)
            if target.resolve()==self.path.resolve():return
            target.write_bytes(self.path.read_bytes())
        except OSError as exc:QMessageBox.warning(self,tr("User Guide"),str(exc))

def open_guide(parent,manual="ems"):
    try:
        reader=GuideDialog(parent,manual);reader.exec();return reader.path
    except (OSError,ValueError) as exc:
        QMessageBox.warning(parent,tr("User Guide"),str(exc));return None
