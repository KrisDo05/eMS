import sys, os, json, re
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QTimer, QUrl, QSize
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileSystemModel
from updater import check, UpdateController
from notification_ui import NotificationPage
from project_core import VERSION, CONFIG, TREE, FIELDS, safe, create_project, profile_tree, project_code, validate_destination, scan_projects, save_settings, GUIDE_PROFILE, LEGACY_PROFILE, GUIDE_INFO, LEGACY_INFO, GUIDE_SITE, LEGACY_SITE
from site_ui import SiteManagementDialog, DailyReportDialog
from site_collaboration_ui import SiteCollaborationDialog
from project_core import project_profile
from project_core import site_subfolders, SITE_FEEDBACK, FEEDBACK_SUBFOLDERS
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
from emd_ui import EmdPage

from theme import STYLE,apply_theme,nav_icon,brand_icon,ACCENT,SUCCESS,WARNING,DANGER,MUTED
from dashboard_ui import Dashboard,TrackingDialog
from tracking_core import Tracking,read_tracking,STATUSES
from datetime import date
from PySide6.QtGui import QColor,QBrush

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
                for sub in site_subfolders(profile):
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
            for sub in site_subfolders(profile):
                item=QTreeWidgetItem(child,[sub])
                if sub==SITE_FEEDBACK:
                    for nested in FEEDBACK_SUBFOLDERS:
                        QTreeWidgetItem(item,[nested])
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
        step_row=QHBoxLayout();step_row.setSpacing(7);self.step_labels=[]
        for i,(step_title,_) in enumerate(self.groups):
            step=label(str(i+1)+". "+tr(step_title),"stepPending")
            step.setAlignment(Qt.AlignmentFlag.AlignCenter);step.setMinimumHeight(48)
            step_row.addWidget(step,1);self.step_labels.append(step)
        outer.addLayout(step_row)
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
        for i,step in enumerate(self.step_labels):
            step.setObjectName("stepCurrent" if i==self.step else "stepDone" if i<self.step else "stepPending")
            step.style().unpolish(step);step.style().polish(step);step.update()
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
        super().__init__(); self.resize(1440,850); self.setMinimumSize(1020,680)
        set_language(load_language())
        self.root=None
        try: self.root=Path(json.loads(CONFIG.read_text(encoding="utf-8"))["root"])
        except (OSError,ValueError,KeyError): pass
        self._auto_updates=check_updates
        self.updates=UpdateController(self)
        self.build_ui()
        self.updates.changed.connect(self.render_update_ui)
        if check_updates:
            QTimer.singleShot(1500,self.updates.request_check)
            self.release_timer=QTimer(self);self.release_timer.setInterval(60*60*1000)
            self.release_timer.timeout.connect(self.updates.request_check);self.release_timer.start()

    def build_ui(self):
        self.setWindowTitle(tr("eMS | Engineering Master System {version}",version=VERSION))
        base=QWidget();self.setCentralWidget(base)
        shell=QVBoxLayout(base);shell.setContentsMargins(0,0,0,0);shell.setSpacing(0)
        header=QFrame();header.setObjectName("appHeader")
        header_row=QHBoxLayout(header);header_row.setContentsMargins(22,10,22,10);header_row.setSpacing(12)
        emblem=QLabel();emblem.setPixmap(brand_icon().pixmap(42,42));emblem.setFixedSize(42,42)
        emblem.setAccessibleName("eMS");header_row.addWidget(emblem)
        brand_text=QVBoxLayout();brand_text.setSpacing(1)
        brand_text.addWidget(label("Engineering","brandName"))
        brand_text.addWidget(label("MASTER SYSTEM","headerCaption"))
        header_row.addLayout(brand_text);header_row.addSpacing(20)
        header_row.addWidget(label("v"+VERSION,"headerVersion"))
        header_row.addStretch()
        self.notification_button=button("Notifications",lambda:self.open_notifications())
        self.notification_button.setObjectName("notificationButton")
        self.notification_button.setIcon(nav_icon("notification",True));self.notification_button.setIconSize(QSize(18,18))
        self.notification_button.setCheckable(True);header_row.addWidget(self.notification_button)
        header_row.addSpacing(10);header_row.addWidget(label("Language","headerCaption"))
        self.language_choice=QComboBox();self.language_choice.addItem("English (EN)","en");self.language_choice.addItem("Tiếng Việt (VI)","vi")
        self.language_choice.setCurrentIndex(self.language_choice.findData(language()))
        self.language_choice.currentIndexChanged.connect(self.change_language);header_row.addWidget(self.language_choice)
        shell.addWidget(header)

        # Top module rail mirrors eMD's data-led workspace while retaining eMS's
        # own orange identity. Horizontal scroll keeps all translated labels reachable.
        module_scroll=QScrollArea();module_scroll.setWidgetResizable(True);module_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        module_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        rail=QFrame();rail.setObjectName("moduleBar");rail.setMinimumHeight(41)
        nav=QHBoxLayout(rail);nav.setContentsMargins(16,4,16,4);nav.setSpacing(4)
        self.pages=QStackedWidget();group=QButtonGroup(rail);group.setExclusive(True);group.addButton(self.notification_button,7)
        def nav_button(title,icon,fn,page=None):
            b=button(title,fn);b.setText(tr(title).replace("&","&&"));b.setIcon(nav_icon(icon));b.setIconSize(QSize(17,17))
            b.setMinimumHeight(39);b.setSizePolicy(QSizePolicy.Policy.Minimum,QSizePolicy.Policy.Fixed)
            b.setToolTip(tr(title))
            if page is not None:b.setCheckable(True);group.addButton(b,page)
            nav.addWidget(b);return b
        self.overview_nav=nav_button("Overview","overview",lambda:self.pages.setCurrentIndex(3),3)
        self.projects_nav=nav_button("Projects","projects",lambda:self.pages.setCurrentIndex(0),0)
        self.customers_nav=nav_button("Customers","customers",self.open_customers,5)
        self.standards_nav=nav_button("Folder Standards","standards",lambda:self.pages.setCurrentIndex(1),1)
        self.software_nav=nav_button("Software Library","library",lambda:self.pages.setCurrentIndex(2),2)
        self.emd_nav=nav_button("eMD","database",self.open_emd_page,6)
        self.settings_nav=nav_button("Storage & updates","settings",lambda:self.pages.setCurrentIndex(4),4)
        self.guide_button=nav_button("User Guide","guide",lambda:open_guide(self))
        nav.addStretch();module_scroll.setWidget(rail)
        module_scroll.setFixedHeight(55)
        shell.addWidget(module_scroll)
        topbar=QFrame();topbar.setObjectName("workspaceBar");bar=QHBoxLayout(topbar);bar.setContentsMargins(20,6,20,6);bar.setSpacing(10)
        bar.addWidget(label("Project storage","section"))
        self.global_storage=label("","muted");self.global_storage.setWordWrap(False)
        self.global_storage.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        bar.addWidget(self.global_storage,1);bar.addWidget(button("Change storage location",self.storage))
        shell.addWidget(topbar)
        self.update_banner=QFrame();self.update_banner.setObjectName("updateBanner")
        banner_layout=QHBoxLayout(self.update_banner);banner_layout.setContentsMargins(20,8,20,8);banner_layout.setSpacing(10)
        self.banner_text=label("","updateBannerText");banner_layout.addWidget(self.banner_text,1)
        banner_layout.addWidget(button("View what's new",self.open_notifications,True))
        banner_layout.addWidget(button("Remind me tomorrow",self.updates.remind_later))
        shell.addWidget(self.update_banner);self.update_banner.hide()
        shell.addWidget(self.pages,1)
        self.pages.currentChanged.connect(lambda index:group.button(index).setChecked(True) if group.button(index) else None)
        page=QWidget();main=QVBoxLayout(page);main.setContentsMargins(24,22,24,18);main.setSpacing(14)
        top=QHBoxLayout();heading=QVBoxLayout();heading.setSpacing(3);heading.addWidget(label("Projects","title"))
        self.project_count=label("","muted");heading.addWidget(self.project_count)
        top.addLayout(heading,1);top.addWidget(button("Refresh",self.refresh));top.addWidget(button("+ Create project",self.new,True));main.addLayout(top)
        tools=QHBoxLayout();self.search=QLineEdit();self.search.setClearButtonEnabled(True);self.search.setPlaceholderText(tr("Search projects..."));self.search.textChanged.connect(self.render_projects);tools.addWidget(self.search,1)
        self.status_filter=QComboBox();self.status_filter.addItem(tr("All statuses"),None);self.status_filter.addItem(tr("Not configured"),"")
        for status in STATUSES:self.status_filter.addItem(tr(status),status)
        self.status_filter.currentIndexChanged.connect(self.render_projects);tools.addWidget(self.status_filter)
        main.addLayout(tools)
        self.table=QTableWidget(0,6);self.table.setObjectName("projectTable")
        self.table.setHorizontalHeaderLabels([tr(x) for x in ["Project code","Project name","Customer","Stage","Project status","Deadline"]])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);self.table.setAlternatingRowColors(True);self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(36);self.table.setShowGrid(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Interactive);self.table.setColumnWidth(0,125)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        for col,width in ((2,155),(3,133),(4,145),(5,120)):
            self.table.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeMode.Interactive);self.table.setColumnWidth(col,width)
        self.table.cellDoubleClicked.connect(lambda *_:self.open_project())
        project_split=QSplitter(Qt.Orientation.Horizontal);project_split.setHandleWidth(6);project_split.setChildrenCollapsible(False)
        self.table.setMinimumWidth(440);project_split.addWidget(self.table)
        detail=QFrame();detail.setObjectName("projectInspector");detail.setMinimumWidth(270)
        d=QVBoxLayout(detail);d.setContentsMargins(14,14,14,12);d.setSpacing(8)
        d.addWidget(label("Selected project","eyebrow"))
        self.project_code_label=label("","projectCode");d.addWidget(self.project_code_label)
        self.project_detail=label("Select a project first.","projectName");d.addWidget(self.project_detail)
        self.project_meta=label("","muted");d.addWidget(self.project_meta)
        self.project_location=label("","muted");self.project_location.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.project_location.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);d.addWidget(self.project_location)
        separator=QFrame();separator.setFrameShape(QFrame.Shape.HLine);d.addWidget(separator)
        self.project_actions=[]
        for title,fn,primary in (("Open folder",self.open_project,True),("Browse project",self.browse_project,False),("Site Management",self.open_site,False),("Project Dashboard",self.open_project_dashboard,False),("Project Software",self.open_software,False),("eMD BOM",self.open_emd_page,False)):
            b=button(title,fn,primary);d.addWidget(b);self.project_actions.append(b)
        self.tracking_button=button("Edit tracking",self.edit_tracking);d.addWidget(self.tracking_button)
        legacy=QPushButton(tr("Legacy tools"));menu=QMenu(legacy);menu.addAction(tr("Simulation"),self.open_simulation);menu.addAction(tr("CAD"),self.open_cad);legacy.setMenu(menu);d.addWidget(legacy);self.project_actions.append(legacy)
        d.addStretch();inspector_scroll=QScrollArea();inspector_scroll.setWidgetResizable(True);inspector_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inspector_scroll.setMinimumWidth(280);inspector_scroll.setWidget(detail);project_split.addWidget(inspector_scroll)
        project_split.setStretchFactor(0,3);project_split.setStretchFactor(1,1);project_split.setSizes([790,310]);main.addWidget(project_split,1)
        self.status=label("","muted");main.addWidget(self.status);self.pages.addWidget(page)
        self.table.itemSelectionChanged.connect(self.show_project_detail)
        standards=FolderStandardsPage();self.standard_picker=standards.profile_picker;self.pages.addWidget(standards)
        self.software_page=SoftwareLibraryPage();self.pages.addWidget(self.software_page)
        self.dashboard=Dashboard(self.new,self.refresh,lambda:self.pages.setCurrentIndex(0),self.reveal_project);self.pages.addWidget(self.dashboard)
        settings=QWidget();settings_layout=QVBoxLayout(settings);settings_layout.setContentsMargins(28,24,28,24);settings_layout.setSpacing(16)
        settings_layout.addWidget(label("Storage & updates","title"))
        settings_layout.addWidget(label("Manage project storage and application updates.","muted"))
        for title,description,btn,fn in (
            ("Project storage","Choose a local folder or OneDrive folder containing eMS projects.","Change storage location",self.storage),
            ("System Update","Review release notes and choose whether to install a stable release.","Check for updates",lambda:self.open_notifications(refresh=True)),
        ):
            shell=QFrame();shell.setObjectName("card");box=QVBoxLayout(shell);box.setContentsMargins(20,18,20,18)
            box.addWidget(label(title,"section"));box.addWidget(label(description,"muted"))
            if title=="Project storage":
                self.storage_path=label("","muted");self.storage_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);box.addWidget(self.storage_path)
            else:box.addWidget(label(tr("VERSION {version}",version=VERSION),"muted"))
            line=QHBoxLayout();line.addWidget(button(btn,fn,True));line.addStretch();box.addLayout(line);settings_layout.addWidget(shell)
        settings_layout.addStretch();self.pages.addWidget(settings)
        self.customer_page=CustomerDialog(self,self.root,embedded=True,autoload=False);self.pages.addWidget(self.customer_page)
        self.emd_page=EmdPage(self);self.pages.addWidget(self.emd_page)
        self.notification_page=NotificationPage(self.updates,self);self.pages.addWidget(self.notification_page)
        self.pages.currentChanged.connect(lambda index:self.updates.mark_read() if index==7 else None)
        self.pages.currentChanged.connect(lambda index:self.software_page.reload() if index==2 else self.refresh() if index==3 else self.refresh_customers() if index==5 else self.emd_page.set_projects(self.project_rows) if index==6 else None)
        self.project_rows=[];self.project_warnings=[];self.refresh();self.pages.setCurrentIndex(3);self.render_update_ui()

    def open_notifications(self,refresh=False):
        self.pages.setCurrentIndex(7)
        self.updates.mark_read()
        if refresh or (self._auto_updates and self.updates.phase=="idle"):self.updates.request_check()

    def render_update_ui(self):
        if not hasattr(self,"notification_page"):return
        if self.pages.currentIndex()==7 and self.updates.unread:self.updates.mark_read(emit=False)
        unread=self.updates.unread
        self.notification_button.setText(tr("Notifications")+("  •  1" if unread else ""))
        self.notification_button.setProperty("unread",unread)
        self.notification_button.style().unpolish(self.notification_button);self.notification_button.style().polish(self.notification_button)
        self.update_banner.setVisible(unread)
        if unread:self.banner_text.setText(tr("eMS {tag} is available. Review the changes before updating.",tag=self.updates.notice.tag))
        self.notification_page.render()

    def closeEvent(self,event):
        if hasattr(self,"updates"):
            if self.updates.busy:
                QMessageBox.information(self,tr("System update"),tr("An update check or download is running. Please wait for it to finish before closing eMS."))
                event.ignore();return
            self.updates.discard_download(emit=False)
        super().closeEvent(event)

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
        status_filter=self.status_filter.currentData()
        project=self.table.item(self.table.currentRow(),0) if self.table.currentRow()>=0 else None
        selected_path=project.data(Qt.ItemDataRole.UserRole) if project else None
        profile=self.standard_picker.currentData()
        dashboard_state=(self.dashboard.views.currentIndex(),self.dashboard.analytics.choice.currentData(),self.dashboard.analytics.tabs.currentIndex(),self.dashboard.portfolio.customer_filter.currentData())
        emd=self.emd_page
        emd_state=(emd.project_choice.currentData(),emd.url.text(),emd.preview,emd.source.toolTip(),emd.revision.text(),emd.tabs.currentIndex(),not emd.connection_panel.isHidden())
        set_language(selected)
        self.build_ui()
        self.pages.setCurrentIndex(page)
        self.search.setText(search)
        self.status_filter.setCurrentIndex(self.status_filter.findData(status_filter))
        self.standard_picker.setCurrentIndex(self.standard_picker.findData(profile))
        self.dashboard.analytics.set_projects(self.project_rows,dashboard_state[1])
        self.dashboard.views.setCurrentIndex(dashboard_state[0]);self.dashboard.analytics.tabs.setCurrentIndex(dashboard_state[2])
        idx=self.dashboard.portfolio.customer_filter.findData(dashboard_state[3])
        self.dashboard.portfolio.customer_filter.setCurrentIndex(max(0,idx))
        self.emd_page.set_projects(self.project_rows,emd_state[0])
        self.emd_page.url.setText(emd_state[1]);self.emd_page.revision.setText(emd_state[4])
        if emd_state[2] is not None:
            self.emd_page.preview=emd_state[2];self.emd_page.source.setText(emd_state[2].filename)
            self.emd_page.source.setToolTip(emd_state[3]);self.emd_page.render_preview()
        self.emd_page.tabs.setCurrentIndex(emd_state[5]);self.emd_page.connection_panel.setVisible(emd_state[6])
        for i in range(self.table.rowCount()):
            if self.table.item(i,0).data(Qt.ItemDataRole.UserRole)==selected_path:
                self.table.selectRow(i)
                break

    def storage(self):
        p=QFileDialog.getExistingDirectory(self,tr("Select local or OneDrive storage"),str(self.root or Path.home()))
        if p:
            try:
                save_settings(p); self.root=Path(p); self.refresh()
                if self.pages.currentIndex()==5:self.refresh_customers()
            except (OSError,ValueError) as exc: QMessageBox.warning(self,tr("Storage settings"),tr(str(exc)))
    def refresh(self):
        if not hasattr(self,"table"):return
        projects=[];warnings=[]
        if self.root and self.root.is_dir():
            try:projects,warnings=scan_projects(self.root)
            except OSError as exc:warnings=[str(exc)]
        self.project_rows=[]
        for path,data in projects:
            try:tracking,_=read_tracking(path)
            except (OSError,ValueError) as exc:
                tracking=Tracking();warnings.append(f"{path.name}: {tr(str(exc))}")
            self.project_rows.append((path,data,tracking))
        self.project_warnings=warnings
        self.dashboard.refresh(self.project_rows,self.root,warnings)
        self.storage_path.setText(str(self.root or tr("Not configured")))
        storage_text=str(self.root or tr("Not configured"))
        self.global_storage.setText(storage_text);self.global_storage.setToolTip(storage_text)
        self.render_projects()
        if self.pages.currentIndex()==6:self.emd_page.set_projects(self.project_rows)

    def open_emd_page(self):
        preferred=self.current_project() if self.pages.currentIndex()==0 else None
        self.emd_page.set_projects(self.project_rows,preferred)
        self.pages.setCurrentIndex(6)

    def current_project(self):
        i=self.table.currentRow()
        if i<0 or not self.table.selectedItems():return None
        item=self.table.item(i,0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def render_projects(self,*_):
        if not hasattr(self,"project_rows") or not hasattr(self,"table"):return
        selected=self.current_project();query=self.search.text().strip().casefold();status_filter=self.status_filter.currentData()
        self.table.blockSignals(True);self.table.setRowCount(0)
        selected_row=-1
        for path,data,tracking in self.project_rows:
            raw=[str(data.get(k,"")) for k in ("Project Code","Project Name","Customer Name","Factory","Plant","Line","Customer Code")]
            if status_filter is not None and tracking.status!=status_filter:continue
            vals=[*raw[:3],tr(tracking.stage) if tracking.stage else "—",
                  tr(tracking.status) if tracking.status else tr("Not configured"),
                  tracking.deadline.strftime("%d/%m/%Y") if tracking.deadline else "—"]
            if query not in " ".join(raw+vals).casefold():continue
            i=self.table.rowCount();self.table.insertRow(i)
            for j,v in enumerate(vals):
                item=QTableWidgetItem(v);item.setData(Qt.ItemDataRole.UserRole,str(path));item.setToolTip(v)
                if j==0:
                    f=item.font();f.setBold(True);item.setFont(f);item.setForeground(QBrush(QColor(ACCENT)))
                elif j==4:
                    color={"In progress":SUCCESS,"On hold":WARNING,"Waiting handover":ACCENT,"Completed":SUCCESS}.get(tracking.status,MUTED)
                    item.setForeground(QBrush(QColor(color)))
                elif j==5 and tracking.deadline and tracking.status and tracking.status!="Completed":
                    if tracking.deadline<date.today():item.setForeground(QBrush(QColor(DANGER)))
                self.table.setItem(i,j,item)
            if str(path)==selected:selected_row=i
        if selected_row>=0:self.table.selectRow(selected_row)
        elif self.table.rowCount():self.table.selectRow(0)
        self.table.blockSignals(False)
        self.project_count.setText(tr("{count} projects in selected storage",count=len(self.project_rows)))
        self.status.setText(tr("Storage: {path}   |   {count} visible projects",path=str(self.root or tr("Not configured")),count=self.table.rowCount())+(" | "+"; ".join(self.project_warnings) if self.project_warnings else ""))
        self.show_project_detail()

    def show_project_detail(self,*_):
        selected=self.current_project()
        entry=next((x for x in self.project_rows if str(x[0])==selected),None)
        for b in (*self.project_actions,self.tracking_button):b.setEnabled(entry is not None)
        if not entry:
            self.project_detail.setText(tr("Select a project first."));self.project_code_label.clear();self.project_meta.clear();self.project_location.clear();return
        path,data,tracking=entry
        self.project_code_label.setText(str(data.get("Project Code","")))
        self.project_detail.setText(str(data.get("Project Name","")))
        values=[str(data.get(k,"")) for k in ("Customer Name","Factory","Plant","Line") if data.get(k)]
        status=tr(tracking.status) if tracking.status else tr("Not configured")
        stage=tr(tracking.stage) if tracking.stage else "—"
        due=tracking.deadline.strftime("%d/%m/%Y") if tracking.deadline else "—"
        self.project_meta.setText("  /  ".join(values)+"\n\n"+tr("Stage")+": "+stage+"\n"+tr("Project status")+": "+status+"\n"+tr("Deadline")+": "+due)
        self.project_location.setText(str(path));self.project_location.setToolTip(str(path))

    def reveal_project(self,path):
        self.search.clear();self.status_filter.setCurrentIndex(0);self.pages.setCurrentIndex(0)
        for i in range(self.table.rowCount()):
            if self.table.item(i,0).data(Qt.ItemDataRole.UserRole)==str(path):
                self.table.selectRow(i);self.table.scrollToItem(self.table.item(i,0));break

    def open_project_dashboard(self):
        selected=self.current_project()
        if selected:
            self.pages.setCurrentIndex(3)
            self.dashboard.open_project_dashboard(selected)

    def edit_tracking(self):
        selected=self.current_project()
        entry=next((x for x in self.project_rows if str(x[0])==selected),None)
        if entry:
            try:
                if TrackingDialog(self,entry[0],entry[1]).exec():self.refresh()
            except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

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
    def refresh_customers(self):
        self.customer_page.root=self.root;self.customer_page.refresh()
    def open_customers(self):
        if self.pages.currentIndex()==5:self.refresh_customers()
        else:self.pages.setCurrentIndex(5)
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
            (SiteCollaborationDialog(self,project) if project_profile(project)==GUIDE_PROFILE else SiteManagementDialog(self,project)).exec()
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
            self.refresh();self.reveal_project(w.result_path)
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
            assert window.global_storage.text()==str(root)
            assert not window.windowIcon().isNull()
            window.pages.setCurrentIndex(0)
            assert window.project_code_label.text()=="TEST.2601"
            assert window.project_detail.text()=="Sample"
            assert "Sample" in window.project_location.text()
            assert all(b.isEnabled() for b in window.project_actions)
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
            assert len(dialog.step_labels)==4 and dialog.step_labels[0].objectName()=="stepCurrent"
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
            with patch("guide_ui.GuideDialog.exec",return_value=0) as launch:
                for surface in (window,dialog,customers,manager_tree):
                    assert surface.guide_button.text()=="Hướng dẫn"
                    surface.guide_button.click()
                window.emd_page.guide_button.click()
                assert launch.call_count==5
                assert materialize_guide().read_bytes()==bundled_guide().read_bytes()
            from guide_ui import GuideDialog
            from PySide6.QtPdf import QPdfDocument
            from PySide6.QtCore import QSize
            reader=GuideDialog(window);reader.show();QApplication.processEvents()
            assert reader.document.status()==QPdfDocument.Status.Ready and reader.document.pageCount()==10
            assert reader.bookmarks.rowCount()==10
            from PySide6.QtTest import QTest
            assert reader.stack.currentIndex()==0 and reader.toc.count()==10
            reader.jump(1);assert reader.current_page()==1 and reader.scroll.widget().findChild(QLabel,"articleTitle").text().startswith("Customer Master")
            reader.search.setText("khach hang")
            assert 1 in reader.matches and reader.matches
            reader.find_result(1);assert reader.current_page()==reader.matches[0]
            reader.search.setText("not-a-real-chapter-xyz");assert not reader.matches and not reader.next_result.isEnabled()
            reader.search.clear()
            reader.select_bookmark(reader.bookmarks.index(2,0));assert reader.current_page()==2
            reader.set_pdf_mode(True);QApplication.processEvents()
            assert reader.stack.currentIndex()==1 and reader.current_page()==2
            reader.search.setText("BOM")
            for _ in range(50):
                if reader.search_model.count():break
                QTest.qWait(100)
            assert reader.search_model.count()>0
            reader.find_result(1);assert reader.result_index==0
            reader.search.clear()
            reader.set_manual("emd");QApplication.processEvents()
            assert reader.document.pageCount()==8 and reader.bookmarks.rowCount()==8
            reader.set_pdf_mode(False);reader.jump(4);assert reader.current_page()==4 and reader.stack.currentIndex()==0
            assert "Project BOM" in reader.scroll.widget().findChild(QLabel,"articleTitle").text()
            assert not reader.document.render(0,QSize(100,140)).isNull()
            reader.close()
            # Notification center must not download or install during a release check.
            import hashlib
            from update_core import VerifiedDownload
            tag="v99.0.0"
            def mock_release(tag):
                return {"tag_name":tag,"draft":False,"prerelease":False,"published_at":"2027-01-01T00:00:00Z",
                        "body":"<!-- ems:vi -->\n## Tính năng mới\n- Thông báo\n<!-- ems:en -->\n## New features\n- Notifications",
                        "assets":[{"name":n,"browser_download_url":f"https://github.com/KrisDo05/eMS/releases/download/{tag}/{n}","size":100}
                                  for n in ("eMS.exe","eMS.exe.sha256","eMS-portable.zip","eMS-portable.zip.sha256")]}
            def wait_worker():
                for _ in range(100):
                    QTest.qWait(25)
                    if window.updates.worker is None:break
                assert window.updates.worker is None
            old_mode=window.updates.mode;window.updates.mode="exe"
            with patch("updater.latest_release",return_value=mock_release(tag)),patch("updater.download_verified_release") as download:
                window.updates.request_check();wait_worker()
                assert window.updates.newer and window.updates.unread
                assert window.update_banner.isVisible() and "1" in window.notification_button.text()
                assert not download.called and window.updates.receipt is None
            window.notification_button.click();QApplication.processEvents()
            assert window.pages.currentIndex()==7 and window.notification_button.isChecked()
            assert not window.update_banner.isVisible() and not window.updates.unread
            assert window.notification_page.action_button.isEnabled()
            window.notification_page.later_button.click()
            assert window.updates.policy.mode(tag)=="snoozed"
            window.notification_page.skip_button.click()
            assert window.updates.policy.mode(tag)=="skipped"
            assert json.loads(CONFIG.read_text(encoding="utf-8"))["update_notice"]["skipped"]==tag
            window.standards_nav.click()
            window.updates.accept_release(mock_release("v99.0.1"))
            assert window.update_banner.isVisible() and window.updates.unread
            window.notification_button.click()
            staged=root/"ems-update-smoke";staged.mkdir();path=staged/"eMS.exe";path.write_bytes(b"simulated staged package")
            receipt=VerifiedDownload(path,hashlib.sha256(path.read_bytes()).hexdigest())
            with patch("updater.download_verified_release",return_value=receipt) as download,patch("updater.install") as do_install:
                window.notification_page.action_button.click();wait_worker()
                assert download.call_count==1 and window.updates.receipt==receipt and not do_install.called
                with patch("updater.QMessageBox.question",return_value=QMessageBox.StandardButton.No):
                    window.notification_page.action_button.click()
                assert not do_install.called and window.isVisible()
            window.updates.discard_download();assert not staged.exists() and window.updates.receipt is None
            window.updates.mode=old_mode
            window.pages.setCurrentIndex(1)
            # Exercise actual native PDF rendering in the source and both Windows packages.
            from plant_layout import PlantLayouts
            from plant_layout_ui import PlantLayoutDialog
            from PySide6.QtPdf import QPdfDocument
            from PySide6.QtCore import QSize
            plant=next(n for n in master.nodes() if n["level"]==2)
            PlantLayouts(master).add(plant["id"],"Smoke layout","R01",bundled_guide(),root)
            manager_tree.select_node(plant["id"])
            assert not manager_tree.layout_button.isHidden()
            layout=PlantLayoutDialog(manager_tree,master,plant,"TEST/FACTORY/PLANT",root)
            layout.show()
            QApplication.processEvents()
            assert layout.document.status()==QPdfDocument.Status.Ready and layout.document.pageCount()>0
            assert layout.stack.currentWidget() is layout.pdf
            assert not layout.document.render(0,QSize(160,160)).isNull()
            layout.pdf.zoom_by(1.25)
            if layout.document.pageCount()>1:
                layout.page.setValue(2)
                assert layout.pdf.pageNavigator().currentPage()==1
            layout.close()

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
            collaboration=SiteCollaborationDialog(window,project)
            assert collaboration.tabs.count()==3
            assert collaboration.metric_values["PL","total"].text()=="0"
            assert collaboration.tabs.tabText(2)==tr("Site Feedback")
            collaboration.close()
            daily=DailyReportDialog(window,project,"2026-12-26")
            assert daily.windowTitle()=="eMS | Báo cáo ngày hiện trường"
            assert "Site Manager" in daily.entries
            daily.close()
            assert before=={str(p.relative_to(project)):p.read_bytes() for p in project.rglob("*") if p.is_file()}
            # Native Project Intelligence: real baseline, observation, chart and language drill-down.
            from analytics_core import Task,Schedule,save_schedule,record_progress,read_schedule
            from datetime import date,timedelta
            d=date.today();start=(d-timedelta(days=4)).isoformat();finish=(d+timedelta(days=4)).isoformat()
            plan=Schedule((Task("design","Design","Electrical","Cell 1","Engineer",start,finish,40),
                           Task("io","I/O","I/O Check","Cell 1","Engineer",start,finish,60)))
            rev=save_schedule(project,plan,None)
            observed=record_progress(plan,d.isoformat(),{"design":50,"io":100})
            save_schedule(project,observed,rev)
            window.refresh();window.pages.setCurrentIndex(0);window.table.selectRow(0);window.open_project_dashboard()
            analytics=window.dashboard.analytics
            assert window.pages.currentIndex()==3 and window.dashboard.views.currentIndex()==1
            assert analytics.choice.currentData()==str(project) and analytics.metrics["actual"].text()=="80.0%"
            assert analytics.tasks.rowCount()==2 and analytics.matrix.rowCount()==1
            analytics.tabs.setCurrentIndex(1);QApplication.processEvents();assert not window.grab().isNull()
            analytics.tabs.setCurrentIndex(2);QApplication.processEvents();assert not window.grab().isNull()
            window.language_choice.setCurrentIndex(window.language_choice.findData("en"));QApplication.processEvents()
            assert window.dashboard.views.currentIndex()==1 and window.dashboard.analytics.choice.currentData()==str(project)
            assert window.dashboard.analytics.tabs.currentIndex()==2
            assert window.dashboard.analytics.metrics["actual"].text()=="80.0%"
            window.language_choice.setCurrentIndex(window.language_choice.findData("vi"));QApplication.processEvents()
            assert read_schedule(project)[0]==observed
            # Verify the native eMD bridge without contacting any website.
            from openpyxl import Workbook
            from emd_core import HEADERS,history,verify_archived
            source=root/"smoke_emd.xlsx"
            wb=Workbook();ws=wb.active;ws.title="DMVT";wb.create_sheet("Data")
            ws["C3"]="TEST.2601 - Sample"
            for i,val in enumerate(HEADERS,1):ws.cell(6,i,val)
            ws.append(["1","Group"]);ws.append(["1.1","Test part","","PART-001","","EA",2,"","","Test vendor","",100,"=L8*G8"])
            ws.append(["Tổng"]);wb.save(source);wb.close()
            window.pages.setCurrentIndex(0);window.table.selectRow(0);window.emd_nav.click()
            emd=window.emd_page;assert window.pages.currentIndex()==6 and emd.selected()[0]==project
            emd.url.setText("https://example.invalid/emd");emd.save_connection()
            with patch("emd_ui.QDesktopServices.openUrl",return_value=True) as launch:
                emd.open_emd();assert launch.call_count==1
            emd.load_bom(source);assert emd.import_btn.isEnabled() and emd.preview.subtotal==200
            emd.archive();records,errors=history(project)
            assert not errors and len(records)==1 and verify_archived(records[0]).read_bytes()==source.read_bytes()
            window.pages.setCurrentIndex(0)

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
        app=QApplication([sys.argv[0]]);apply_theme(app)
        smoke_test()
        sys.exit(0)
    app=QApplication(sys.argv);apply_theme(app)
    window=App(); window.show(); sys.exit(app.exec())


