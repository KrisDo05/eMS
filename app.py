import sys, os, json, re
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QTimer
from updater import check
from project_core import VERSION, CONFIG, TREE, FIELDS, SUBFOLDERS, safe, create_project
from site_ui import SiteManagementDialog
from standards_ui import FolderStandardsPage

STYLE = """
QWidget {font-family: 'Segoe UI'; font-size: 14px; color:#172b45; background:#f4f7fb;}
QLabel#title {font-size:28px;font-weight:700;}
QLabel#muted {color:#64748b;}
QFrame#sidebar {background:#101e35;}
QFrame#sidebar QLabel {background:transparent;color:white;}
QFrame#card {background:white;border:1px solid #dce4ef;border-radius:12px;}
QFrame#card QLabel {background:transparent;}
QPushButton {background:white;border:1px solid #cbd5e1;border-radius:7px;padding:10px 16px;font-weight:600;}
QPushButton:hover {background:#e6efff;}
QPushButton#primary {background:#2563eb;color:white;border:0;}
QPushButton#primary:hover {background:#1d4ed8;}
QFrame#sidebar QPushButton {background:transparent;color:#cbd5e1;border:0;text-align:left;padding:14px;}
QFrame#sidebar QPushButton:hover {background:#263b59;color:white;}
QFrame#sidebar QPushButton:checked {background:#244b73;color:white;border-radius:7px;}
QLineEdit {background:white;border:1px solid #cbd5e1;border-radius:7px;padding:10px;}
QLineEdit:focus {border:2px solid #2563eb;}
QTableWidget,QTreeWidget {background:white;border:1px solid #dce4ef;border-radius:8px;gridline-color:#e8edf4;alternate-background-color:#f8fafc;}
QHeaderView::section {background:#eaf0f8;border:0;padding:12px;font-weight:600;}
"""
def label(text, name=None):
    x=QLabel(text)
    if name: x.setObjectName(name)
    x.setWordWrap(True)
    x.setTextFormat(Qt.TextFormat.PlainText)
    return x
def button(text, fn, primary=False):
    b=QPushButton(text)
    if primary: b.setObjectName("primary")
    b.clicked.connect(fn)
    return b
def tree_widget():
    t=QTreeWidget(); t.setHeaderLabels(["Standard folder structure"])
    for parent, children in TREE.items():
        p=QTreeWidgetItem(t,[parent])
        for i,c in enumerate(children):
            child=QTreeWidgetItem(p,[f"{parent[:2]}.{i:02d}. {c}"])
            for subfolder in SUBFOLDERS.get((parent,c),()):
                QTreeWidgetItem(child,[subfolder])
    t.topLevelItem(0).setExpanded(True)
    return t

class Wizard(QDialog):
    groups=[("Customer information",["Customer Code","Customer Name","Factory","Plant"]),
            ("Project information",["Project Release Code","Project Name","Line","Project Manager","Location"]),
            ("Storage & folders",[]),("Review & confirm",[])]
    def __init__(self, parent, root):
        super().__init__(parent); self.root=root; self.result_path=None; self.step=0; self.entries={}
        self.setWindowTitle("eMS | Create new project"); self.resize(1080,720)
        outer=QVBoxLayout(self); outer.setContentsMargins(28,24,28,24); outer.setSpacing(18)
        outer.addWidget(label("Create new project","title"))
        self.progress=label(""); outer.addWidget(self.progress)
        self.stack=QStackedWidget(); outer.addWidget(self.stack,1)
        for title, fields in self.groups[:2]:
            page=QWidget(); layout=QVBoxLayout(page); layout.addWidget(label(title,"title"))
            layout.addWidget(label("Complete all fields before continuing.","muted"))
            form=QFormLayout(); form.setSpacing(14)
            for k in fields:
                e=QLineEdit(); e.setPlaceholderText("Enter "+k.lower()); self.entries[k]=e; form.addRow(k+" *",e)
            layout.addLayout(form); layout.addStretch(); self.stack.addWidget(page)
        page=QWidget(); layout=QVBoxLayout(page); layout.addWidget(label("Storage & folder standard","title"))
        self.path=label(""); layout.addWidget(self.path)
        layout.addWidget(button("Change storage location",self.choose))
        layout.addWidget(tree_widget(),1); self.stack.addWidget(page)
        page=QWidget(); layout=QVBoxLayout(page); layout.addWidget(label("Review your project","title"))
        layout.addWidget(label("Verify every detail before creating folders and the Excel workbook.","muted"))
        self.destination=label(""); layout.addWidget(self.destination)
        split=QSplitter(); self.summary=QTableWidget(0,2); self.summary.setHorizontalHeaderLabels(["Field","Value"])
        self.summary.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.summary.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.summary.setWordWrap(True); split.addWidget(self.summary); split.addWidget(tree_widget()); split.setSizes([560,420]); layout.addWidget(split,1)
        self.stack.addWidget(page)
        nav=QHBoxLayout(); nav.addWidget(button("Cancel",self.reject)); nav.addStretch()
        self.back=button("Back",self.previous); nav.addWidget(self.back)
        self.next=button("Next",self.advance,True); nav.addWidget(self.next); outer.addLayout(nav)
        self.show_step()
    def data(self): return {k:self.entries[k].text().strip() for k in FIELDS}
    def code(self):
        d=self.data(); return d["Customer Code"].upper()+"."+d["Project Release Code"]
    def choose(self):
        p=QFileDialog.getExistingDirectory(self,"Select project storage",str(self.root))
        if p: self.root=Path(p); self.show_step()
    def previous(self):
        self.step=max(0,self.step-1); self.show_step()
    def show_step(self):
        self.stack.setCurrentIndex(self.step)
        self.progress.setText("     /     ".join(("● " if i==self.step else "✓ " if i<self.step else "○ ")+f"{i+1:02d} {g[0]}" for i,g in enumerate(self.groups)))
        self.back.setEnabled(self.step>0); self.next.setText("Create project" if self.step==3 else "Next")
        self.path.setText(str(self.root))
        if self.step==3:
            d=self.data(); release=d["Project Release Code"]
            rows={"Project Code":self.code(),**d,"Project Year":"20"+release[:2],"Release Number":release[2:]}
            self.summary.setRowCount(len(rows))
            for i,(k,v) in enumerate(rows.items()):
                self.summary.setItem(i,0,QTableWidgetItem(k)); self.summary.setItem(i,1,QTableWidgetItem(v))
            self.summary.resizeRowsToContents()
            self.destination.setText("Destination: "+str(self.root / (self.code()+" - "+d["Project Name"]))+"\nExcel: 00. COM / 00.00. Project Info / "+self.code()+"_Project_Info.xlsx")
    def advance(self):
        d=self.data()
        try:
            if self.step<2:
                if not all(d[k] for k in self.groups[self.step][1]): raise ValueError("Complete every required field.")
                if self.step==0 and not re.fullmatch(r"[A-Za-z0-9]+",d["Customer Code"]): raise ValueError("Customer code must contain letters and numbers only.")
                if self.step==1:
                    if not re.fullmatch(r"[0-9]{4}",d["Project Release Code"]): raise ValueError("Enter a four-digit release code, e.g. 2649.")
                    safe(self.code()+" - "+d["Project Name"])
            if self.step>=2:
                if not self.root.is_dir(): raise ValueError("Select an existing storage folder.")
                if any(self.root.glob(self.code()+" - *")): raise ValueError("Project code already exists.")
            if self.step==3:
                self.result_path=create_project(self.root,d); self.accept(); return
            self.step+=1; self.show_step()
        except Exception as e: QMessageBox.warning(self,"eMS",str(e))

class App(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("eMS | Engineering Master System "+VERSION); self.resize(1320,800)
        self.root=None
        try: self.root=Path(json.loads(CONFIG.read_text(encoding="utf-8"))["root"])
        except (OSError,ValueError,KeyError): pass
        base=QWidget(); self.setCentralWidget(base); row=QHBoxLayout(base); row.setContentsMargins(0,0,0,0)
        side=QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(230); nav=QVBoxLayout(side); nav.setContentsMargins(18,24,18,24)
        brand=label("eMS"); brand.setStyleSheet("font-size:36px;font-weight:800;"); nav.addWidget(brand)
        nav.addWidget(label("ENGINEERING MASTER SYSTEM")); nav.addSpacing(32)
        self.nav_buttons = [button("Overview / Projects",lambda:self.pages.setCurrentIndex(0)),
                            button("Folder Standards",lambda:self.pages.setCurrentIndex(1))]
        nav_group = QButtonGroup(self); nav_group.setExclusive(True)
        for i, nav_button in enumerate(self.nav_buttons):
            nav_button.setCheckable(True); nav_group.addButton(nav_button,i); nav.addWidget(nav_button)
        self.nav_buttons[0].setChecked(True)
        nav.addWidget(button("System Update",lambda:check(self))); nav.addWidget(button("Storage Settings",self.storage)); nav.addStretch(); nav.addWidget(label("VERSION "+VERSION)); row.addWidget(side)
        self.pages=QStackedWidget(); row.addWidget(self.pages,1)
        self.pages.currentChanged.connect(lambda index: self.nav_buttons[index].setChecked(True) if 0 <= index < len(self.nav_buttons) else None)
        page=QWidget(); main=QVBoxLayout(page); main.setContentsMargins(32,28,32,28); main.setSpacing(18)
        top=QHBoxLayout(); top.addWidget(label("Project workspace","title")); top.addStretch(); top.addWidget(button("+ Create project",self.new,True)); main.addLayout(top)
        main.addWidget(label("Manage engineering projects, standards and project information in one workspace.","muted"))
        cards=QHBoxLayout(); self.metrics=[]
        for title in ["TOTAL PROJECTS","CUSTOMERS","FOLDER STANDARD"]:
            card=QFrame(); card.setObjectName("card"); lay=QVBoxLayout(card); lay.setContentsMargins(20,16,20,16); lay.addWidget(label(title,"muted"))
            value=label("0","title"); lay.addWidget(value); self.metrics.append(value); cards.addWidget(card)
        main.addLayout(cards)
        tools=QHBoxLayout(); tools.addWidget(label("All projects","title")); tools.addStretch()
        self.search=QLineEdit(); self.search.setPlaceholderText("Search projects..."); self.search.textChanged.connect(self.refresh); tools.addWidget(self.search)
        tools.addWidget(button("Open folder",self.open_project)); tools.addWidget(button("Site Management",self.open_site)); tools.addWidget(button("Refresh",self.refresh)); main.addLayout(tools)
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["Project code","Project name","Customer","Factory","Plant"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True); self.table.verticalHeader().hide(); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.cellDoubleClicked.connect(lambda *_:self.open_project()); main.addWidget(self.table,1)
        self.status=label("","muted"); main.addWidget(self.status); self.pages.addWidget(page)
        self.pages.addWidget(FolderStandardsPage())
        self.refresh()
        QTimer.singleShot(1500,lambda:check(self,True))
    def storage(self):
        p=QFileDialog.getExistingDirectory(self,"Select local or OneDrive storage",str(self.root or Path.home()))
        if p:
            self.root=Path(p); CONFIG.write_text(json.dumps({"root":p}),encoding="utf-8"); self.refresh()
    def refresh(self):
        if not hasattr(self,"table"): return
        projects=[]
        if self.root and self.root.is_dir():
            for p in sorted(self.root.glob("*/00. COM/00.00. Project Info/project.json")):
                try: projects.append((p.parents[2],json.loads(p.read_text(encoding="utf-8"))))
                except (OSError,ValueError): continue
        self.metrics[0].setText(str(len(projects))); self.metrics[1].setText(str(len({d.get("Customer Code","") for _,d in projects}))); self.metrics[2].setText(str(len(TREE))+" sections")
        self.table.setRowCount(0)
        for p,d in projects:
            vals=[str(d.get(k,"")) for k in ("Project Code","Project Name","Customer Name","Factory","Plant")]
            if self.search.text().lower() not in " ".join(vals).lower(): continue
            i=self.table.rowCount(); self.table.insertRow(i)
            for j,v in enumerate(vals):
                item=QTableWidgetItem(v); item.setData(Qt.ItemDataRole.UserRole,str(p)); self.table.setItem(i,j,item)
        self.status.setText("Storage: "+str(self.root or "Not configured")+"   |   "+str(self.table.rowCount())+" visible projects")
    def open_project(self):
        i=self.table.currentRow()
        if i>=0:
            try: os.startfile(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
            except OSError as e: QMessageBox.warning(self,"eMS",str(e))
    def open_site(self):
        i=self.table.currentRow()
        if i<0:
            QMessageBox.information(self,"Site Management","Select a project first.")
            return
        try:
            project=Path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
            SiteManagementDialog(self,project).exec()
        except Exception as e: QMessageBox.warning(self,"Site Management",str(e))
    def new(self):
        if not self.root or not self.root.is_dir(): self.storage()
        if not self.root or not self.root.is_dir(): return
        w=Wizard(self,self.root)
        if w.exec():
            self.root=w.root; CONFIG.write_text(json.dumps({"root":str(self.root)}),encoding="utf-8"); self.refresh()
            QMessageBox.information(self,"Project created",str(w.result_path))
if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(STYLE)
    window=App(); window.show(); sys.exit(app.exec())


