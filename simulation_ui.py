"""Bilingual simulation profile selection and existing-project manager."""
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QLineEdit,
    QPushButton,QTreeWidget,QTreeWidgetItem,QSplitter,QMessageBox,QFileDialog,QAbstractItemView)
from PySide6.QtCore import Qt,QUrl,Signal
from PySide6.QtGui import QDesktopServices
from pathlib import Path
from i18n import tr
from simulation_core import CATALOG,CUSTOM,UNSPECIFIED,Environment,versions,normalize,add_environments,list_environments,sim_root

def action(text,slot):
    b=QPushButton(tr(text)); b.clicked.connect(slot); return b

class SimulationDialog(QDialog):
    """Without project: choose plans. With project: also manage existing folders."""
    def __init__(self,parent,selected=(),project=None):
        super().__init__(parent)
        self.project=Path(project) if project is not None else None
        self.entries=list(selected)
        if self.project is not None: sim_root(self.project)
        self.setWindowTitle(tr("Simulation Environment Manager"))
        self.resize(1080,680)
        layout=QVBoxLayout(self)
        heading=QLabel(tr("Simulation Environment Manager")); heading.setObjectName("title"); layout.addWidget(heading)
        help=QLabel(tr("Select a software and version, then add it to the list. Versions are suggestions; you may type any version. Native project files are created in the original software."))
        help.setWordWrap(True); layout.addWidget(help)
        controls=QHBoxLayout()
        self.software=QComboBox()
        for name in CATALOG: self.software.addItem(name,name)
        self.software.addItem(tr(CUSTOM),CUSTOM); controls.addWidget(self.software,2)
        self.custom=QLineEdit(); self.custom.setPlaceholderText(tr("Custom software name")); controls.addWidget(self.custom,2)
        self.version=QComboBox(); self.version.setEditable(True); self.version.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        controls.addWidget(self.version,1)
        controls.addWidget(action("Add environment",self.add_current)); layout.addLayout(controls)
        self.software.currentIndexChanged.connect(lambda _:self.change_software(self.software.currentData()))
        self.change_software(self.software.currentData())
        split=QSplitter()
        self.plans=QTreeWidget(); self.plans.setHeaderLabels([tr("Software"),tr("Version"),tr("Folder")]); self.plans.setColumnWidth(0,220); self.plans.setColumnWidth(1,120)
        self.plans.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.plans.currentItemChanged.connect(lambda *_:self.preview_selected())
        split.addWidget(self.plans)
        self.preview=QTreeWidget(); self.preview.setHeaderLabels([tr("Folder preview")]); split.addWidget(self.preview)
        split.setSizes([570,460]); layout.addWidget(split,1)
        row=QHBoxLayout(); row.addWidget(action("Remove from selection",self.remove_selected)); row.addStretch()
        if self.project is not None:
            row.addWidget(action("Open environment folder",self.open_environment))
            row.addWidget(action("Open simulation file",self.open_file))
            self.apply_button=action("Create selected environments",self.apply_existing)
        else:
            self.apply_button=action("Use selected environments",self.accept)
        row.addWidget(self.apply_button)
        row.addWidget(action("Close" if self.project is not None else "Cancel",self.reject))
        layout.addLayout(row)
        self.refresh()

    def change_software(self,name):
        self.custom.setVisible(name==CUSTOM)
        self.version.clear(); self.version.addItems([tr(v) if v==UNSPECIFIED else v for v in versions(name)])
        self.version.setCurrentIndex(0)

    def current_environment(self):
        software=self.custom.text().strip() if self.software.currentData()==CUSTOM else self.software.currentData()
        version=self.version.currentText().strip()
        if version==tr(UNSPECIFIED): version=UNSPECIFIED
        return Environment(software,version).validate()

    def add_current(self):
        try:
            env=self.current_environment()
            normalize(self.entries+[env])
            if self.project is not None and any(tuple(s.casefold() for s in e.parts)==tuple(s.casefold() for s in env.parts) for e,_ in list_environments(self.project)):
                raise ValueError("Software version already exists; no existing environment was changed.")
            self.entries.append(env); self.refresh()
            self.plans.setCurrentItem(self.plans.topLevelItem(self.plans.topLevelItemCount()-1))
        except (ValueError,OSError) as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))

    def refresh(self):
        self.plans.clear()
        if self.project is not None:
            for env,path in list_environments(self.project):
                self.add_row(env,str(path),True)
        for env in self.entries: self.add_row(env,"",False)
        self.apply_button.setEnabled(bool(self.entries) or self.project is None)
        if self.plans.topLevelItemCount(): self.plans.setCurrentItem(self.plans.topLevelItem(0))
        else: self.preview.clear()

    def add_row(self,env,path,existing):
        item=QTreeWidgetItem(self.plans,[env.software, tr(env.version) if env.version==UNSPECIFIED else env.version,env.folder+"/"+env.version_folder])
        item.setData(0,Qt.ItemDataRole.UserRole,(env,path,existing))
        if existing: item.setToolTip(0,tr("Existing environment — read only in this list"))
        return item

    def preview_selected(self):
        self.preview.clear()
        item=self.plans.currentItem()
        if item is None: return
        env,_,_=item.data(0,Qt.ItemDataRole.UserRole)
        parent=QTreeWidgetItem(self.preview,[env.folder]); parent.setExpanded(True)
        v=QTreeWidgetItem(parent,[env.version_folder]); v.setExpanded(True)
        for section in env.sections: QTreeWidgetItem(v,[section])

    def remove_selected(self):
        for item in self.plans.selectedItems():
            env,_,existing=item.data(0,Qt.ItemDataRole.UserRole)
            if not existing and env in self.entries: self.entries.remove(env)
        self.refresh()

    def selected_path(self):
        item=self.plans.currentItem()
        if item is not None:
            _,path,existing=item.data(0,Qt.ItemDataRole.UserRole)
            if existing and Path(path).is_dir(): return Path(path)
        QMessageBox.information(self,"eMS",tr("Select an existing environment first."))
        return None

    def open_environment(self):
        path=self.selected_path()
        if path is not None: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def open_file(self):
        path=self.selected_path()
        if path is None: return
        filename,_=QFileDialog.getOpenFileName(self,tr("Open simulation file"),str(path))
        if filename:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(filename)):
                QMessageBox.warning(self,"eMS",tr("Windows could not open this path."))

    def apply_existing(self):
        try:
            add_environments(self.project,self.entries)
            self.entries.clear(); self.refresh()
            QMessageBox.information(self,"eMS",tr("Simulation environments created. Existing project folders are unchanged."))
        except (OSError,ValueError) as exc:
            self.refresh()
            QMessageBox.warning(self,"eMS",tr(str(exc)))
