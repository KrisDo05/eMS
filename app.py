import sys, os, json, re
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileSystemModel
from updater import check
from project_core import VERSION, CONFIG, TREE, FIELDS, safe, create_project, profile_tree, project_code, validate_destination, scan_projects, save_settings, GUIDE_PROFILE, LEGACY_PROFILE, GUIDE_INFO, LEGACY_INFO, GUIDE_SITE, LEGACY_SITE
from site_ui import SiteManagementDialog, DailyReportDialog
from i18n import tr, language, set_language
from project_core import load_language, save_language
from simulation_core import Environment
from simulation_ui import SimulationDialog
from cad_core import CADEnvironment, CURRENT_ROOTS as CAD_ROOTS
from cad_ui import CADDialog
from software_ui import SoftwareLibraryPage, SoftwareDialog
from software_core import INFO as SOFTWARE_INFO
from folder_standard import release_subfolders, FLUID_SYSTEMS, fluid_subfolders
from customer_ui import CustomerDialog, MasterPicker
from customer_core import CustomerDatabase
from customer_master import MasterDB
from guide_ui import open_guide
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
QPlainTextEdit {background:white;border:1px solid #cbd5e1;border-radius:8px;padding:8px;font-family:Consolas;}
QTableWidget,QTreeWidget {background:white;border:1px solid #dce4ef;border-radius:8px;gridline-color:#e8edf4;alternate-background-color:#f8fafc;}
QHeaderView::section {background:#eaf0f8;border:0;padding:12px;font-weight:600;}
"""
def label(text, name=None):
    x=QLabel(tr(text))
    if name: x.setObjectName(name)
    x.setWordWrap(True)
    x.setTextFormat(Qt.TextFormat.PlainText)
    return x
def button(text, fn, primary=False):
    b=QPushButton(tr(text))
    if primary: b.setObjectName("primary")
    b.clicked.connect(fn)
    return b
def tree_widget(profile=GUIDE_PROFILE):
    t=QTreeWidget()
    fill_tree(t,profile)
    return t

def fill_tree(t, profile, simulations=(), cad_environments=(), fluid_systems=(), software_environments=()):
    t.clear()
    t.setHeaderLabels([tr("Standard folder structure")])
    for parent, children in profile_tree(profile).items():
        p=QTreeWidgetItem(t,[parent])
        for c in children:
            child=QTreeWidgetItem(p,[c])
            for stage in release_subfolders(profile,parent,c):QTreeWidgetItem(child,[stage])
            fluid=fluid_subfolders(profile,parent,c,fluid_systems)
            for system in fluid:QTreeWidgetItem(child,[system])
            if fluid:child.setExpanded(True);p.setExpanded(True)
            if profile==GUIDE_PROFILE and parent=="07_MEC" and c in CAD_ROOTS.values():
                scope=next(scope for scope,folder in CAD_ROOTS.items() if folder==c)
                for env in cad_environments:
                    if scope in env.scopes:
                        item=QTreeWidgetItem(child,[env.folder]);QTreeWidgetItem(item,["CAD_Info.json"])
                if cad_environments:child.setExpanded(True);p.setExpanded(True)
            if c == "10.06. Site Management":
                for sub in ("Site Planning","Daily Report","Punch List"):
                    QTreeWidgetItem(child,[sub])
        if parent == "05_SIM":
            groups={}
            for env in simulations:
                if env.folder not in groups: groups[env.folder]=QTreeWidgetItem(p,[env.folder])
                version=QTreeWidgetItem(groups[env.folder],[env.version_folder])
                for sub in env.sections: QTreeWidgetItem(version,[sub])
            if not simulations and not any(s.template.target=="SIM" for s in software_environments): QTreeWidgetItem(p,[tr("05.01_<selected software>")])
            p.sortChildren(0,Qt.SortOrder.AscendingOrder)
            p.setExpanded(True)
        if parent == "11_SITE":
            child=QTreeWidgetItem(p,[Path(GUIDE_SITE).name+tr(" (optional extension)")])
            for sub in ("Site Planning","Daily Report","Punch List"):
                QTreeWidgetItem(child,[sub])
    if profile==GUIDE_PROFILE:
        for selection in software_environments:
            parts=selection.template.relative.parts
            node=None
            for i,name in enumerate(parts):
                parent=node
                items=([t.topLevelItem(j) for j in range(t.topLevelItemCount())] if parent is None else [parent.child(j) for j in range(parent.childCount())])
                node=next((item for item in items if item.text(0)==name),None)
                if node is None:node=QTreeWidgetItem(t if parent is None else parent,[name])
                node.setExpanded(True)
            QTreeWidgetItem(node,[SOFTWARE_INFO])
            nodes={():node}
            for path in selection.template.folders:
                segs=tuple(path.split("/"))
                for i,name in enumerate(segs,1):
                    if segs[:i] not in nodes:nodes[segs[:i]]=QTreeWidgetItem(nodes[segs[:i-1]],[name])
            for item in nodes.values():item.setExpanded(True)
        for i in range(t.topLevelItemCount()):
            root=t.topLevelItem(i)
            if root.text(0)=="05_SIM":root.sortChildren(0,Qt.SortOrder.AscendingOrder)
    t.topLevelItem(0).setExpanded(True)

def open_path(path):
    if not Path(path).exists():
        raise OSError("Path no longer exists. Relink the project storage or select another folder.")
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve()))):
        raise OSError("Windows could not open this path.")

class LocalizedFileSystemModel(QFileSystemModel):
    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation==Qt.Orientation.Horizontal and role==Qt.ItemDataRole.DisplayRole and 0<=section<4:
            return tr(("Name","Size","Type","Date Modified")[section])
        return super().headerData(section,orientation,role)

class ProjectExplorer(QDialog):
    def __init__(self,parent,path):
        super().__init__(parent)
        self.setWindowTitle(tr("eMS | Project folders"))
        self.resize(950,640)
        layout=QVBoxLayout(self)
        layout.addWidget(label(str(path)))
        self.model=LocalizedFileSystemModel(self)
        self.model.setReadOnly(True)
        tree=QTreeView()
        tree.setModel(self.model)
        tree.setRootIndex(self.model.setRootPath(str(path)))
        tree.setSortingEnabled(True)
        tree.setColumnWidth(0,440)
        layout.addWidget(tree,1)
        def launch(index):
            try: open_path(self.model.filePath(index) if index.isValid() else path)
            except OSError as exc: QMessageBox.warning(self,tr("Project folders"),tr(str(exc)))
        tree.doubleClicked.connect(launch)
        row=QHBoxLayout()
        row.addWidget(button("Open selected file / folder",lambda:launch(tree.currentIndex())))
        row.addWidget(button("Open project root",lambda:launch(self.model.index(str(path)))))
        row.addStretch()
        row.addWidget(button("Close",self.accept))
        layout.addLayout(row)

class Wizard(QDialog):
    groups=[("Customer information",["Customer Code","Customer Name","Factory","Plant"]),
            ("Project information",["Project Release Code","Project Name","Line","Project Manager","Location"]),
            ("Storage & folders",[]),("Review & confirm",[])]
    def __init__(self, parent, root):
        super().__init__(parent); self.root=root; self.result_path=None; self.step=0; self.entries={}
        self.profile=GUIDE_PROFILE
        self.simulations=[]
        self.cad_environments=[]
        self.software_environments=[]
        self.master_selection={}
        self.setWindowTitle(tr("eMS | Create new project")); self.resize(1080,720)
        outer=QVBoxLayout(self); outer.setContentsMargins(28,24,28,24); outer.setSpacing(18)
        title_row=QHBoxLayout(); title_row.addWidget(label("Create new project","title")); title_row.addStretch()
        self.guide_button=button("User Guide",lambda:open_guide(self)); title_row.addWidget(self.guide_button); outer.addLayout(title_row)
        self.progress=label(""); outer.addWidget(self.progress)
        self.stack=QStackedWidget(); outer.addWidget(self.stack,1)
        for title, fields in self.groups[:2]:
            page=QWidget(); layout=QVBoxLayout(page); layout.addWidget(label(title,"title"))
            layout.addWidget(label("Complete all fields before continuing.","muted"))
            if title=="Customer information":
                layout.addWidget(button("Select from Customer Database",self.choose_customer))
                self.master_ref=label("","muted"); self.master_ref.setWordWrap(True); layout.addWidget(self.master_ref)
            form=QFormLayout(); form.setSpacing(14)
            for k in fields:
                e=QLineEdit(); e.setPlaceholderText(tr("Enter {field}",field=tr(k).lower())); self.entries[k]=e; form.addRow(tr(k)+" *",e)
            layout.addLayout(form); layout.addStretch(); self.stack.addWidget(page)
        page=QWidget(); layout=QVBoxLayout(page); layout.addWidget(label("Storage & folder standard","title"))
        self.path=label(""); layout.addWidget(self.path)
        layout.addWidget(button("Change storage location",self.choose))
        self.profile_choice=QComboBox()
        self.profile_choice.addItem(tr("eMS Standard 17/12/2026 (new projects)"),GUIDE_PROFILE)
        self.profile_choice.addItem(tr("Legacy v1.3 (unchanged)"),LEGACY_PROFILE)
        layout.addWidget(self.profile_choice)
        self.templates=QCheckBox(tr("Include blank Master Templates (Excel / Word)"))
        self.templates.setChecked(True); layout.addWidget(self.templates)
        environments=QHBoxLayout()
        self.software_button=button("Select project software",self.choose_software,True)
        environments.addWidget(self.software_button,1)
        self.library_button=button("Software Library",self.open_software_library)
        environments.addWidget(self.library_button)
        layout.addLayout(environments)
        self.software_summary=label(tr("No software templates selected"),"muted")
        layout.addWidget(self.software_summary)
        fluid_row=QHBoxLayout()
        fluid_title=label("Fluid power systems (optional)","muted");fluid_row.addWidget(fluid_title)
        self.fluid_checks={}
        for system in FLUID_SYSTEMS:
            check=QCheckBox(tr(system));check.setAccessibleName(tr(system));check.toggled.connect(self.update_fluid_preview)
            self.fluid_checks[system]=check;fluid_row.addWidget(check)
        fluid_row.addStretch();layout.addLayout(fluid_row)
        self.preview=tree_widget(self.profile)
        layout.addWidget(self.preview,1); self.stack.addWidget(page)
        self.profile_choice.currentIndexChanged.connect(self.change_profile)
        page=QWidget(); layout=QVBoxLayout(page); layout.addWidget(label("Review your project","title"))
        layout.addWidget(label("Verify every detail before creating folders and the Excel workbook.","muted"))
        self.destination=label(""); layout.addWidget(self.destination)
        split=QSplitter(); self.summary=QTableWidget(0,2); self.summary.setHorizontalHeaderLabels([tr("Field"),tr("Value")])
        self.summary.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.summary.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.summary.setWordWrap(True); split.addWidget(self.summary); self.review_tree=tree_widget(self.profile); split.addWidget(self.review_tree); split.setSizes([560,420]); layout.addWidget(split,1)
        self.stack.addWidget(page)
        nav=QHBoxLayout(); nav.addWidget(button("Cancel",self.reject)); nav.addStretch()
        self.back=button("Back",self.previous); nav.addWidget(self.back)
        self.next=button("Next",self.advance,True); nav.addWidget(self.next); outer.addLayout(nav)
        for k in ("Customer Name","Factory","Plant","Line"): self.entries[k].textChanged.connect(self.refresh_master_reference)
        self.show_step()
    def refresh_master_reference(self,*_):
        ref=self.data().get("Location Reference","")
        self.master_ref.setText(tr("Location Reference")+": "+ref if ref else "")
    def apply_customer(self,record):
        self.master_selection=dict(record)
        for k in ("Customer Code","Customer Name","Factory","Plant","Line","Location"):
            self.entries[k].setText(record.get(k,""))
        self.refresh_master_reference()
    def choose_customer(self):
        try:
            chooser=MasterPicker(self,self.root)
            if chooser.exec() and chooser.selected_record: self.apply_customer(chooser.selected_record)
        except (OSError,ValueError) as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))
    def change_profile(self):
        self.profile=self.profile_choice.currentData()
        self.software_button.setEnabled(self.profile==GUIDE_PROFILE)
        self.library_button.setEnabled(self.profile==GUIDE_PROFILE)
        for check in self.fluid_checks.values():check.setEnabled(self.profile==GUIDE_PROFILE)
        self.update_sim_preview()
    def active_simulations(self):
        return self.simulations if self.profile==GUIDE_PROFILE else []
    def active_cad(self):
        return self.cad_environments if self.profile==GUIDE_PROFILE else []
    def active_software(self):
        return self.software_environments if self.profile==GUIDE_PROFILE else []
    def choose_software(self):
        try:
            dialog=SoftwareDialog(self,self.software_environments)
            if dialog.exec():
                self.software_environments=dialog.entries;self.update_sim_preview()
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))
    def open_software_library(self):
        dialog=QDialog(self);dialog.setWindowTitle(tr("Software Library"));dialog.resize(1180,760)
        layout=QVBoxLayout(dialog);layout.addWidget(SoftwareLibraryPage(dialog),1)
        layout.addWidget(button("Close",dialog.accept));dialog.exec()
    def active_fluid(self):
        return tuple(name for name,check in self.fluid_checks.items() if check.isChecked()) if self.profile==GUIDE_PROFILE else ()
    def update_fluid_preview(self,*_):
        if hasattr(self,"review_tree"):self.update_sim_preview()
    def update_sim_preview(self):
        entries=self.active_simulations();cad=self.active_cad();software=self.active_software()
        self.software_summary.setText(tr("{count} software templates selected",count=len(software)))
        fill_tree(self.preview,self.profile,entries,cad,self.active_fluid(),software)
        fill_tree(self.review_tree,self.profile,entries,cad,self.active_fluid(),software)
    def data(self):
        data={k:self.entries[k].text().strip() for k in FIELDS}
        if self.master_selection and all(data[k]==self.master_selection[k] for k in ("Customer Name","Factory","Plant","Line") if k in self.master_selection):
            data.update({k:v for k,v in self.master_selection.items() if k not in FIELDS})
        return data
    def code(self):
        d=self.data(); return d["Customer Code"].upper()+"."+d["Project Release Code"]
    def choose(self):
        p=QFileDialog.getExistingDirectory(self,tr("Select project storage"),str(self.root))
        if p: self.root=Path(p); self.show_step()
    def previous(self):
        self.step=max(0,self.step-1); self.show_step()
    def show_step(self):
        self.stack.setCurrentIndex(self.step)
        self.progress.setText("     /     ".join(("● " if i==self.step else "✓ " if i<self.step else "○ ")+f"{i+1:02d} {tr(g[0])}" for i,g in enumerate(self.groups)))
        self.back.setEnabled(self.step>0); self.next.setText(tr("Create project" if self.step==3 else "Next"))
        self.path.setText(str(self.root))
        if self.step==3:
            d=self.data(); release=d["Project Release Code"]
            rows={"Project Code":self.code(),**d,"Project Year":"20"+release[:2],"Release Number":release[2:],"Folder Standard":self.profile,"Master Templates":"Yes" if self.templates.isChecked() else "No","Software templates":str(len(self.active_software())),"Fluid power systems":", ".join(tr(x) for x in self.active_fluid()) or tr("None selected")}
            self.summary.setRowCount(len(rows))
            for i,(k,v) in enumerate(rows.items()):
                self.summary.setItem(i,0,QTableWidgetItem(tr(k))); self.summary.setItem(i,1,QTableWidgetItem(tr(v) if k=="Master Templates" else v))
            self.summary.resizeRowsToContents()
            self.destination.setText(tr("Destination: {path}",path=str(self.root / (self.code()+" - "+d["Project Name"])))+"\nExcel: "+(GUIDE_INFO if self.profile==GUIDE_PROFILE else LEGACY_INFO)+" / "+self.code()+"_Project_Info.xlsx")
    def advance(self):
        d=self.data()
        try:
            if self.step<2:
                if not all(d[k] for k in self.groups[self.step][1]): raise ValueError("Complete every required field.")
                if self.step==0 and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",d["Customer Code"]): raise ValueError("Use letters, numbers, dash, underscore or dot.")
                if self.step==1:
                    if not re.fullmatch(r"[0-9]{4}",d["Project Release Code"]): raise ValueError("Enter a four-digit release code, e.g. 2649.")
                    project_code(d); safe(self.code()+" - "+d["Project Name"])
            if self.step>=2:
                validate_destination(self.root,d)
            if self.step==3:
                self.result_path=create_project(self.root,d,self.profile,self.templates.isChecked(),self.active_simulations(),self.active_cad(),self.active_fluid(),self.active_software()); self.accept(); return
            self.step+=1; self.show_step()
        except Exception as e: QMessageBox.warning(self,"eMS",tr(str(e)))

class App(QMainWindow):
    def __init__(self,check_updates=True):
        super().__init__(); self.resize(1320,800)
        set_language(load_language())
        self.root=None
        try: self.root=Path(json.loads(CONFIG.read_text(encoding="utf-8"))["root"])
        except (OSError,ValueError,KeyError): pass
        self.build_ui()
        if check_updates: QTimer.singleShot(1500,lambda:check(self,True))

    def build_ui(self):
        self.setWindowTitle(tr("eMS | Engineering Master System {version}",version=VERSION))
        base=QWidget(); self.setCentralWidget(base); row=QHBoxLayout(base); row.setContentsMargins(0,0,0,0)
        side=QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(230); nav=QVBoxLayout(side); nav.setContentsMargins(18,24,18,24)
        brand=label("eMS"); brand.setStyleSheet("font-size:36px;font-weight:800;"); nav.addWidget(brand)
        nav.addWidget(label("ENGINEERING MASTER SYSTEM")); nav.addSpacing(32)
        self.projects_nav=button("Overview / Projects",lambda:self.pages.setCurrentIndex(0)); self.projects_nav.setCheckable(True); nav.addWidget(self.projects_nav)
        nav.addWidget(button("Customer Database",self.open_customers))
        self.guide_button=button("User Guide",lambda:open_guide(self)); nav.addWidget(self.guide_button)
        self.standards_nav=button("Folder Standards",lambda:self.pages.setCurrentIndex(1)); self.standards_nav.setCheckable(True); nav.addWidget(self.standards_nav)
        self.software_nav=button("Software Library",lambda:self.pages.setCurrentIndex(2));self.software_nav.setCheckable(True);nav.addWidget(self.software_nav)
        group=QButtonGroup(side); group.setExclusive(True); group.addButton(self.projects_nav); group.addButton(self.standards_nav); group.addButton(self.software_nav); self.projects_nav.setChecked(True)
        nav.addWidget(button("System Update",lambda:check(self))); nav.addWidget(button("Storage Settings",self.storage))
        nav.addStretch()
        nav.addWidget(label("Language"))
        self.language_choice=QComboBox()
        self.language_choice.addItem("English (EN)","en")
        self.language_choice.addItem("Tiếng Việt (VI)","vi")
        self.language_choice.setCurrentIndex(self.language_choice.findData(language()))
        self.language_choice.currentIndexChanged.connect(self.change_language)
        nav.addWidget(self.language_choice)
        nav.addWidget(label(tr("VERSION {version}",version=VERSION))); row.addWidget(side)
        self.pages=QStackedWidget(); row.addWidget(self.pages,1)
        self.pages.currentChanged.connect(lambda index: (self.projects_nav,self.standards_nav,self.software_nav)[index].setChecked(True))
        page=QWidget(); main=QVBoxLayout(page); main.setContentsMargins(32,28,32,28); main.setSpacing(18)
        top=QHBoxLayout(); top.addWidget(label("Project workspace","title")); top.addStretch(); top.addWidget(button("+ Create project",self.new,True)); main.addLayout(top)
        main.addWidget(label("Manage engineering projects, standards and project information in one workspace.","muted"))
        cards=QHBoxLayout(); self.metrics=[]
        for title in ["TOTAL PROJECTS","CUSTOMERS","FOLDER STANDARD"]:
            card=QFrame(); card.setObjectName("card"); lay=QVBoxLayout(card); lay.setContentsMargins(20,16,20,16); lay.addWidget(label(title,"muted"))
            value=label("0","title"); lay.addWidget(value); self.metrics.append(value); cards.addWidget(card)
        main.addLayout(cards)
        tools=QHBoxLayout(); tools.addWidget(label("All projects","title")); tools.addStretch()
        self.search=QLineEdit(); self.search.setPlaceholderText(tr("Search projects...")); self.search.textChanged.connect(self.refresh); tools.addWidget(self.search); main.addLayout(tools)
        actions=QHBoxLayout()
        actions.addWidget(button("Open folder",self.open_project)); actions.addWidget(button("Browse project",self.browse_project)); actions.addWidget(button("Site Management",self.open_site)); actions.addWidget(button("Project Software",self.open_software)); legacy=QPushButton(tr("Legacy tools")); menu=QMenu(legacy);menu.addAction(tr("Simulation"),self.open_simulation);menu.addAction(tr("CAD"),self.open_cad);legacy.setMenu(menu);actions.addWidget(legacy); actions.addWidget(button("Refresh",self.refresh)); actions.addStretch(); main.addLayout(actions)
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels([tr(x) for x in ["Project code","Project name","Customer","Factory","Plant"]])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True); self.table.verticalHeader().hide(); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.cellDoubleClicked.connect(lambda *_:self.open_project()); main.addWidget(self.table,1)
        self.status=label("","muted"); main.addWidget(self.status); self.pages.addWidget(page)
        standards=FolderStandardsPage(); self.standard_picker=standards.profile_picker; self.pages.addWidget(standards)
        self.software_page=SoftwareLibraryPage();self.pages.addWidget(self.software_page)
        self.pages.currentChanged.connect(lambda index:self.software_page.reload() if index==2 else None)
        self.refresh()

    def change_language(self):
        selected=self.language_choice.currentData()
        if selected==language(): return
        try:
            save_language(selected)
        except (OSError,ValueError) as exc:
            self.language_choice.blockSignals(True)
            self.language_choice.setCurrentIndex(self.language_choice.findData(language()))
            self.language_choice.blockSignals(False)
            QMessageBox.warning(self,tr("Language"),tr(str(exc)))
            return
        # Rebuild only the UI; keep the live window, storage and selected project.
        page=self.pages.currentIndex()
        search=self.search.text()
        project=self.table.item(self.table.currentRow(),0) if self.table.currentRow()>=0 else None
        selected_path=project.data(Qt.ItemDataRole.UserRole) if project else None
        profile=self.standard_picker.currentData()
        set_language(selected)
        self.build_ui()
        self.pages.setCurrentIndex(page)
        self.search.setText(search)
        self.standard_picker.setCurrentIndex(self.standard_picker.findData(profile))
        for i in range(self.table.rowCount()):
            if self.table.item(i,0).data(Qt.ItemDataRole.UserRole)==selected_path:
                self.table.selectRow(i)
                break

    def storage(self):
        p=QFileDialog.getExistingDirectory(self,tr("Select local or OneDrive storage"),str(self.root or Path.home()))
        if p:
            try:
                save_settings(p); self.root=Path(p); self.refresh()
            except (OSError,ValueError) as exc: QMessageBox.warning(self,tr("Storage settings"),tr(str(exc)))
    def refresh(self):
        if not hasattr(self,"table"): return
        projects=[]; warnings=[]
        if self.root and self.root.is_dir():
            try: projects,warnings=scan_projects(self.root)
            except OSError as exc: warnings=[str(exc)]
        self.metrics[0].setText(str(len(projects))); self.metrics[1].setText(str(len({d.get("Customer Code","") for _,d in projects}))); self.metrics[2].setText(tr("{count} sections",count=len(profile_tree(GUIDE_PROFILE))))
        self.table.setRowCount(0)
        for p,d in projects:
            vals=[str(d.get(k,"")) for k in ("Project Code","Project Name","Customer Name","Factory","Plant")]
            if self.search.text().lower() not in " ".join(vals).lower(): continue
            i=self.table.rowCount(); self.table.insertRow(i)
            for j,v in enumerate(vals):
                item=QTableWidgetItem(v); item.setData(Qt.ItemDataRole.UserRole,str(p)); self.table.setItem(i,j,item)
        self.status.setText(tr("Storage: {path}   |   {count} visible projects",path=str(self.root or tr("Not configured")),count=self.table.rowCount())+(" | "+ "; ".join(warnings) if warnings else ""))
    def open_project(self):
        i=self.table.currentRow()
        if i>=0:
            try: open_path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
            except OSError as e: QMessageBox.warning(self,"eMS",tr(str(e)))
    def browse_project(self):
        i=self.table.currentRow()
        if i<0:
            QMessageBox.information(self,tr("Project folders"),tr("Select a project first.")); return
        path=Path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
        if not path.is_dir():
            QMessageBox.warning(self,tr("Project folders"),tr("Folder missing. Select storage again.")); return
        ProjectExplorer(self,path).exec()
    def open_customers(self):
        CustomerDialog(self,self.root).exec()
    def open_software(self):
        i=self.table.currentRow()
        if i<0:
            QMessageBox.information(self,"eMS",tr("Select a project first."));return
        try:
            path=Path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
            SoftwareDialog(self,project=path).exec()
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))
    def open_simulation(self):
        i=self.table.currentRow()
        if i<0:
            QMessageBox.information(self,"eMS",tr("Select a project first.")); return
        try:
            path=Path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
            SimulationDialog(self,project=path).exec()
        except (OSError,ValueError) as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))
    def open_cad(self):
        i=self.table.currentRow()
        if i<0:
            QMessageBox.information(self,"eMS",tr("Select a project first."));return
        try:
            CADDialog(self,project=Path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))).exec()
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))
    def open_site(self):
        i=self.table.currentRow()
        if i<0:
            QMessageBox.information(self,tr("Site Management"),tr("Select a project first."))
            return
        try:
            project=Path(self.table.item(i,0).data(Qt.ItemDataRole.UserRole))
            SiteManagementDialog(self,project).exec()
        except Exception as e: QMessageBox.warning(self,tr("Site Management"),tr(str(e)))
    def new(self):
        if not self.root or not self.root.is_dir(): self.storage()
        if not self.root or not self.root.is_dir(): return
        root = self.root.parent if any((self.root / i / "project.json").is_file() for i in (LEGACY_INFO,GUIDE_INFO)) else self.root
        w=Wizard(self,root)
        if w.exec():
            self.root=w.root
            try: save_settings(self.root)
            except (OSError,ValueError) as exc: QMessageBox.warning(self,tr("Storage settings"),tr(str(exc)))
            self.refresh()
            QMessageBox.information(self,tr("Project created"),str(w.result_path))
def smoke_test():
    """Exercise language switching and dialogs on the packaged Windows app.
    Operates exclusively in temporary storage, not the user's preferences or projects.
    """
    import tempfile
    import project_core
    global CONFIG
    old_config, old_core_config, old_language=CONFIG,project_core.CONFIG,language()
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        try:
            CONFIG=project_core.CONFIG=root/"settings.json"
            save_settings(root)
            data={"Customer Code":"TEST","Project Release Code":"2601","Project Name":"Sample","Customer Name":"Demo","Factory":"Factory","Plant":"Plant","Line":"Line","Project Manager":"PM","Location":"Demo"}
            project=create_project(root,data,GUIDE_PROFILE,False)
            before={str(p.relative_to(project)):p.read_bytes() for p in project.rglob("*") if p.is_file()}
            window=App(check_updates=False)
            window.show()
            assert window.table.rowCount()==1
            window.search.setText("Sample")
            window.table.selectRow(0)
            window.pages.setCurrentIndex(1)
            window.standard_picker.setCurrentIndex(1)
            window.language_choice.setCurrentIndex(window.language_choice.findData("vi"))
            assert language()=="vi" and load_language()=="vi"
            assert window.table.horizontalHeaderItem(0).text()=="Mã dự án"
            assert window.table.item(0,1).text()=="Sample"
            assert window.table.currentRow()==0 and window.search.text()=="Sample"
            assert window.pages.currentIndex()==1 and window.standard_picker.currentData()==LEGACY_PROFILE
            assert window.root==root
            dialog=Wizard(window,root)
            assert dialog.windowTitle()=="eMS | Tạo dự án mới"
            for key,item in dialog.entries.items(): item.setText(data[key])
            db=CustomerDatabase()
            db.add_many([data])
            master=MasterDB()
            assert len(master.nodes())==4
            customers=MasterPicker(dialog,root,database=master)
            assert customers.windowTitle()=="Cơ sở dữ liệu khách hàng"
            for combo in customers.choices[:4]: combo.setCurrentIndex(1)
            customers.choose(); dialog.apply_customer(customers.selected_record)
            assert dialog.data()["Location Reference"]=="TEST/FACTORY/PLANT/LINE"
            manager_tree=CustomerDialog(dialog,root,database=master)
            assert manager_tree.tree.topLevelItemCount()==1
            from unittest.mock import patch
            from guide_core import bundled_guide,materialize_guide
            with patch("guide_ui.launch_pdf",return_value=True) as launch:
                for surface in (window,dialog,customers,manager_tree):
                    assert surface.guide_button.text()=="Hướng dẫn"
                    surface.guide_button.click()
                assert launch.call_count==4
                assert materialize_guide().read_bytes()==bundled_guide().read_bytes()
            from factory_ui import FactoryWorkspace
            factory=next(n for n in master.nodes() if n["level"]==1)
            workspace=FactoryWorkspace(manager_tree,master,factory["id"])
            assert workspace.windowTitle()==tr("Factory Workspace")
            assert workspace.table.rowCount()==2
            workspace.table.setCurrentCell(1,0)
            workspace.paste_text("P2\tNew Plant")
            assert workspace.table.rowCount()==3 and workspace.dirty()
            with patch("factory_ui.QMessageBox.information") as info:
                workspace.save()
                assert info.call_count==1
            assert any(n["code"]=="P2" and n["parent"]==factory["id"] for n in master.nodes())
            assert not workspace.dirty()
            workspace.close()
            # Explicit hierarchy codes, context cues, and safe conversion on the real GUI.
            from customer_ui import ReclassifyDialog
            from hierarchy_core import reclassify_factories
            customer=next(n for n in master.nodes() if n["level"]==0)
            wrong=master.add(customer["id"],1,"BAD","Wrongly entered plant")
            manager_tree.refresh()
            assert manager_tree.tree.headerItem().text(2)==tr("Customer Code")
            assert manager_tree.items[wrong].text(2)==customer["code"]
            move=ReclassifyDialog(manager_tree,master.nodes(),customer,wrong)
            move.destination.setCurrentIndex(move.destination.findData(factory["id"]))
            assert move.apply_button.isEnabled() and "BAD" in move.preview.text()
            t,sources=move.selection(); count,backup=reclassify_factories(master,master.nodes(),t,sources)
            assert count==1 and backup.is_file()
            move.close(); manager_tree.refresh()
            assert manager_tree.items[wrong].text(4)=="BAD"
            assert manager_tree.items[wrong].text(3)==factory["code"]
            assert dialog.master_ref.text().endswith("TEST/FACTORY/PLANT/LINE")
            manager_tree.close()
            assert dialog.entries["Customer Code"].text()=="TEST" and dialog.entries["Line"].text()=="Line"
            dialog.profile_choice.setCurrentIndex(1)
            dialog.profile_choice.setCurrentIndex(0)
            sim=SimulationDialog(dialog)
            sim.software.setCurrentIndex(sim.software.findData("ABB RobotStudio"))
            sim.version.setEditText("2025.3")
            sim.add_current()
            assert sim.entries==[Environment("ABB RobotStudio","2025.3")]
            assert sim.windowTitle()=="Quản lý môi trường mô phỏng"
            old_simulations=sim.entries; sim.close()
            assert old_simulations==[Environment("ABB RobotStudio","2025.3")]
            cad=CADDialog(dialog,[CADEnvironment("Autodesk Inventor","2025",("3D","2D")),CADEnvironment("AutoCAD","2026",("2D",))])
            assert len(cad.selection())==2 and cad.apply_button.isEnabled()
            old_cad=cad.selection();cad.close()
            from software_core import Template, Selection, load_library, save_library, add_environments as add_software
            from software_ui import TemplateEditor
            library=window.software_page
            assert library.load_ok and len(library.templates)>=80
            editor=TemplateEditor(dialog,Template("Demo CAD","MEC / 3D","DemoCAD",("Models","Models/Parts")))
            assert editor.save_button.isEnabled()
            selection=Selection(editor.template(),"2025")
            editor.close()
            save_library(load_library()+[selection.template])
            library.reload();assert any(t.software=="Demo CAD" for t in library.templates)
            software=SoftwareDialog(dialog,[selection])
            assert software.apply_button.isEnabled() and software.selection()==[selection]
            dialog.software_environments=software.selection();dialog.update_sim_preview();software.close()
            assert dialog.preview.findItems("DemoCAD",Qt.MatchFlag.MatchExactly|Qt.MatchFlag.MatchRecursive)
            assert dialog.preview.findItems("Parts",Qt.MatchFlag.MatchExactly|Qt.MatchFlag.MatchRecursive)
            dialog.fluid_checks["Pneumatic"].setChecked(True)
            dialog.fluid_checks["Hydraulic"].setChecked(True)
            assert dialog.active_fluid()==("Pneumatic","Hydraulic")
            assert dialog.preview.findItems("Pneumatic",Qt.MatchFlag.MatchExactly|Qt.MatchFlag.MatchRecursive)
            assert not dialog.preview.findItems("Vacuum",Qt.MatchFlag.MatchExactly|Qt.MatchFlag.MatchRecursive)
            dialog.profile_choice.setCurrentIndex(1)
            assert not dialog.software_button.isEnabled() and not dialog.active_software()
            assert not dialog.fluid_checks["Pneumatic"].isEnabled() and not dialog.active_fluid()
            dialog.profile_choice.setCurrentIndex(0)
            assert dialog.software_button.isEnabled() and len(dialog.active_software())==1
            assert dialog.active_fluid()==("Pneumatic","Hydraulic")
            dialog.step=3; dialog.show_step()
            assert dialog.summary.item(1,0).text()=="Mã khách hàng"
            assert dialog.next.text()=="Tạo dự án"
            dialog.close()
            site=SiteManagementDialog(window,project)
            assert site.windowTitle()=="eMS | Quản lý hiện trường"
            site.close()
            daily=DailyReportDialog(window,project,"2026-12-26")
            assert daily.windowTitle()=="eMS | Báo cáo ngày hiện trường"
            assert "Site Manager" in daily.entries
            daily.close()
            assert before=={str(p.relative_to(project)):p.read_bytes() for p in project.rglob("*") if p.is_file()}
            from simulation_core import add_environments,list_environments
            add_environments(project,old_simulations)
            manager=SimulationDialog(window,project=project)
            assert manager.plans.topLevelItemCount()==1
            assert manager.selected_path()==list_environments(project)[0][1]
            manager.close()
            from cad_core import add_environments as add_cad,list_environments as list_cad
            add_cad(project,old_cad)
            cad_manager=CADDialog(window,project=project)
            assert cad_manager.existing.topLevelItemCount()==3
            assert (project/"07_MEC/07.03_3D/Inventor/CAD_Info.json").is_file()
            assert len(list_cad(project))==3
            cad_manager.close()
            add_software(project,[selection])
            assert (project/"07_MEC/07.03_3D/DemoCAD/Models/Parts").is_dir()
            manager=SoftwareDialog(window,project=project)
            assert manager.existing.topLevelItemCount()==1
            manager.close()
            window.close()
            second=App(check_updates=False)
            assert language()=="vi" and second.language_choice.currentData()=="vi"
            second.language_choice.setCurrentIndex(second.language_choice.findData("en"))
            assert second.table.horizontalHeaderItem(0).text()=="Project code"
            assert load_language()=="en"
            second.close()
        finally:
            CONFIG,project_core.CONFIG=old_config,old_core_config
            set_language(old_language)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--update-restart-test":
        from updater import install
        from pathlib import Path
        install(Path(sys.argv[2]).resolve(),smoke_test=True)
        sys.exit(0)
    if "--smoke-test" in sys.argv:
        os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
        app=QApplication([sys.argv[0]])
        smoke_test()
        sys.exit(0)
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(STYLE)
    window=App(); window.show(); sys.exit(app.exec())

