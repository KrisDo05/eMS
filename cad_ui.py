"""Checkbox-based mechanical CAD planning and existing-project manager."""
from pathlib import Path
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTableWidget,
    QTableWidgetItem,QHeaderView,QAbstractItemView,QLineEdit,QTreeWidget,QTreeWidgetItem,
    QSplitter,QMessageBox)
from i18n import tr
from cad_core import CATALOG,SCOPES,CADEnvironment,normalize,list_environments,add_environments,validate_plan,cad_roots,CURRENT_ROOTS

def action(text,slot):
    b=QPushButton(tr(text));b.clicked.connect(slot);return b

CHECKED=Qt.CheckState.Checked
UNCHECKED=Qt.CheckState.Unchecked
ROLE=Qt.ItemDataRole.UserRole

class CADDialog(QDialog):
    def __init__(self,parent,selected=(),project=None):
        super().__init__(parent)
        self.project=Path(project) if project is not None else None
        self.entries=list(normalize(selected))
        self.root_names=({scope:path.name for scope,path in cad_roots(self.project).items()} if self.project is not None else CURRENT_ROOTS)
        self.setWindowTitle(tr("Mechanical Design Environment Manager"))
        self.resize(1060,690)
        outer=QVBoxLayout(self)
        heading=QLabel(tr("Mechanical Design Environment Manager"));heading.setObjectName("title");outer.addWidget(heading)
        help=QLabel(tr("Tick each required CAD software, enter the customer-required version and choose 2D / 3D. Software names only are used for folders; CAD_Info.json records the version. Native CAD references are not moved or converted."))
        help.setWordWrap(True);outer.addWidget(help)
        split=QSplitter();outer.addWidget(split,1)
        left=QTableWidget(0,5)
        self.table=left
        left.setHorizontalHeaderLabels([tr("Use"),tr("Software"),tr("Version"),"3D","2D"])
        left.verticalHeader().hide();left.setAlternatingRowColors(True)
        left.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        left.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        left.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch)
        for col in (0,3,4):left.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeMode.ResizeToContents)
        split.addWidget(left)
        self.preview=QTreeWidget();self.preview.setHeaderLabels([tr("Folder preview")]);split.addWidget(self.preview);split.setSizes([600,420])
        custom_row=QHBoxLayout();self.custom=QLineEdit();self.custom.setPlaceholderText(tr("Custom CAD software name"));custom_row.addWidget(self.custom,1)
        custom_row.addWidget(action("Add custom software",self.add_custom));outer.addLayout(custom_row)
        self.existing=QTreeWidget()
        if self.project is not None:
            outer.addWidget(QLabel(tr("Existing CAD folders — read only")))
            self.existing.setHeaderLabels([tr("Software"),tr("Version"),tr("Scope"),tr("Folder")])
            self.existing.setColumnWidth(0,185);self.existing.setColumnWidth(1,125);self.existing.setColumnWidth(2,65)
            outer.addWidget(self.existing,1)
        row=QHBoxLayout();self.issue=QLabel("");self.issue.setWordWrap(True);row.addWidget(self.issue,1)
        if self.project is not None:
            row.addWidget(action("Open CAD folder",self.open_existing))
            self.apply_button=action("Create selected CAD folders",self.apply)
        else:self.apply_button=action("Use selected CAD software",self.apply)
        row.addWidget(self.apply_button);row.addWidget(action("Close" if self.project is not None else "Cancel",self.reject))
        outer.addLayout(row)
        self.table.blockSignals(True)
        selected_by={e.software:e for e in self.entries}
        for soft,(_,scopes) in CATALOG.items():
            self.add_row(soft,selected_by.get(soft),scopes)
        for env in self.entries:
            if env.software not in CATALOG:self.add_row(env.software,env,env.scopes)
        self.table.blockSignals(False)
        self.table.itemChanged.connect(self.update_preview)
        self.refresh_existing()
        self.update_preview()

    def add_row(self,software,env=None,default=SCOPES):
        row=self.table.rowCount();self.table.insertRow(row)
        for col,checked in ((0,env is not None),(3,"3D" in (env.scopes if env else default)),(4,"2D" in (env.scopes if env else default))):
            item=QTableWidgetItem();item.setFlags(Qt.ItemFlag.ItemIsSelectable|Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(CHECKED if checked else UNCHECKED);self.table.setItem(row,col,item)
        name=QTableWidgetItem(software);name.setFlags(Qt.ItemFlag.ItemIsSelectable|Qt.ItemFlag.ItemIsEnabled);self.table.setItem(row,1,name)
        self.table.setItem(row,2,QTableWidgetItem(env.version if env else ""))

    def add_custom(self):
        name=self.custom.text().strip()
        try:
            CADEnvironment(name,"Unspecified").validate()
            if any(self.table.item(i,1).text().casefold()==name.casefold() for i in range(self.table.rowCount())):
                raise ValueError("Each CAD software can be selected only once per project.")
            self.table.blockSignals(True);self.add_row(name);row=self.table.rowCount()-1;self.table.item(row,0).setCheckState(CHECKED)
            self.table.blockSignals(False);self.table.setCurrentCell(row,2);self.table.editItem(self.table.item(row,2));self.custom.clear()
            self.update_preview()
        except ValueError as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

    def selection(self):
        result=[]
        for row in range(self.table.rowCount()):
            if self.table.item(row,0).checkState()!=CHECKED:continue
            scopes=tuple(scope for col,scope in ((3,"3D"),(4,"2D")) if self.table.item(row,col).checkState()==CHECKED)
            result.append(CADEnvironment(self.table.item(row,1).text(),self.table.item(row,2).text().strip(),scopes))
        return normalize(result)

    def update_preview(self,*_):
        self.preview.clear();self.issue.clear()
        try:
            plans=self.selection()
            if self.project is not None and plans:validate_plan(self.project,plans)
            roots={}
            for env in plans:
                for path in env.paths(self.root_names):
                    group=str(path.parent).replace("\\","/")
                    if group not in roots:
                        roots[group]=QTreeWidgetItem(self.preview,[group]);roots[group].setExpanded(True)
                    node=QTreeWidgetItem(roots[group],[env.folder]);node.setExpanded(True)
                    QTreeWidgetItem(node,["CAD_Info.json — "+env.version])
            self.apply_button.setEnabled(bool(plans) or self.project is None)
        except (ValueError,OSError) as exc:
            self.issue.setText(tr(str(exc)));self.apply_button.setEnabled(False)

    def refresh_existing(self):
        if self.project is None:return
        self.existing.clear()
        for env,path in list_environments(self.project):
            item=QTreeWidgetItem(self.existing,[env.software,env.version,env.scopes[0],str(path.relative_to(self.project))])
            item.setData(0,ROLE,str(path))
        if self.existing.topLevelItemCount():self.existing.setCurrentItem(self.existing.topLevelItem(0))

    def open_existing(self):
        item=self.existing.currentItem()
        if item is None:QMessageBox.information(self,"eMS",tr("Select an existing environment first."));return
        path=Path(item.data(0,ROLE))
        if not path.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self,"eMS",tr("Windows could not open this path."))

    def apply(self):
        try:
            plans=self.selection()
            if self.project is None:
                self.entries=plans;self.accept();return
            add_environments(self.project,plans)
            self.table.blockSignals(True)
            for row in range(self.table.rowCount()):self.table.item(row,0).setCheckState(UNCHECKED)
            self.table.blockSignals(False)
            self.refresh_existing();self.update_preview()
            QMessageBox.information(self,"eMS",tr("CAD folders created. Existing design files are unchanged."))
        except (ValueError,OSError) as exc:
            self.refresh_existing();self.update_preview();QMessageBox.warning(self,"eMS",tr(str(exc)))
