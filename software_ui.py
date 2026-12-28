"""Software library, editable nested folder templates, and project selector."""
from pathlib import Path
import json
from PySide6.QtCore import Qt,QUrl,Signal
from PySide6.QtGui import QDesktopServices,QBrush,QColor
from PySide6.QtWidgets import (
    QWidget,QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QPlainTextEdit,
    QPushButton,QComboBox,QTreeWidget,QTreeWidgetItem,QTableWidget,QTableWidgetItem,
    QHeaderView,QAbstractItemView,QSplitter,QMessageBox,QFileDialog,QTabBar
)
from i18n import tr
from software_core import (TARGETS,TEAMS,INFO,Template,Selection,normalize_templates,
    normalize_selections,load_library,save_library,serialize,decode,default_templates,
    list_environments,add_environments,plan,checked_root)

ROLE=Qt.ItemDataRole.UserRole
CHECKED=Qt.CheckState.Checked
UNCHECKED=Qt.CheckState.Unchecked
READ_ONLY=Qt.ItemFlag.ItemIsSelectable|Qt.ItemFlag.ItemIsEnabled

def caption(text,title=False):
    label=QLabel(tr(text));label.setWordWrap(True);label.setTextFormat(Qt.TextFormat.PlainText)
    label.setObjectName("title" if title else "muted");return label

def button(text,fn,primary=False):
    b=QPushButton(tr(text));b.clicked.connect(fn)
    if primary:b.setObjectName("primary")
    return b

# Stable target identifiers remain unchanged on disk. These labels are UI only.
TEAM_NAMES = {"SIM":"Simulation", "LAYOUT":"Layout", "MEC":"Mechanical", "ELE":"Electrical", "PROG":"Programming"}
AREA_NAMES = {
    "SIM":"Simulation", "LAYOUT / 2D":"2D", "LAYOUT / 3D":"3D",
    "MEC / 3D":"3D", "MEC / 2D":"2D", "MEC / Fluid Power":"Fluid Power",
    "ELE / Design":"Design",
    "PROG / PLC":"PLC", "PROG / HMI":"HMI", "PROG / Robot":"Robot",
    "PROG / SCADA":"SCADA", "PROG / Vision":"Vision", "PROG / AGV-AMR":"AGV/AMR",
}
TARGET_ORDER = {target:i for i,target in enumerate(TARGETS)}
def team_label(team):
    return team+" · "+tr(TEAM_NAMES[team])
def area_label(target):
    return tr(AREA_NAMES[target])
def target_team(target):
    return target.split(" / ")[0]
def template_order(template):
    return (TARGET_ORDER[template.target],template.software.casefold())

SECTION_STYLE = """
QTabBar#softwareTeamTabs::tab {
    background: #e6edf5; color: #354c65; border: 1px solid #d3dfe9;
    border-radius: 7px; padding: 10px 14px; margin-right: 5px; font-weight: 600;
}
QTabBar#softwareTeamTabs::tab:selected {background:#153a63;color:white;border-color:#153a63;}
QTabBar#softwareTeamTabs::tab:!selected:hover {background:#d5e4f5;}
QTabBar#softwareAreaTabs::tab {
    background: white; color:#274766; border:1px solid #ccdbe8;
    border-radius: 6px; padding: 8px 12px; margin-right:5px;
}
QTabBar#softwareAreaTabs::tab:selected {background:#e2eeff;color:#1857ab;border-color:#70a8ea;font-weight:600;}
QTabBar#softwareAreaTabs::tab:!selected:hover {background:#eef5fc;}
"""

class SoftwareSections(QWidget):
    """Two-level team / discipline navigator. Selections belong to the dialog,
    not the visible tabs, so navigation never drops checked software."""
    changed=Signal()
    def __init__(self,parent=None,selection_mode=False):
        super().__init__(parent);self.selection_mode=selection_mode
        self._counts={};self._chosen={};self._last={}
        self.setStyleSheet(SECTION_STYLE)
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(8)
        self.team_tabs=QTabBar();self.team_tabs.setObjectName("softwareTeamTabs")
        self.team_tabs.setAccessibleName(tr("Engineering team"));self.team_tabs.setExpanding(False)
        self.team_tabs.setUsesScrollButtons(True);self.team_tabs.setElideMode(Qt.TextElideMode.ElideNone)
        for team in TEAMS:
            i=self.team_tabs.addTab(team_label(team));self.team_tabs.setTabData(i,team)
        layout.addWidget(self.team_tabs)
        row=QHBoxLayout();row.setSpacing(8)
        self.area_tabs=QTabBar();self.area_tabs.setObjectName("softwareAreaTabs")
        self.area_tabs.setAccessibleName(tr("Software area"));self.area_tabs.setExpanding(False)
        self.area_tabs.setUsesScrollButtons(True);self.area_tabs.setElideMode(Qt.TextElideMode.ElideNone)
        row.addWidget(self.area_tabs,1)
        self.search=QLineEdit();self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText(tr("Search this software area..."))
        self.search.setAccessibleName(tr("Search this software area..."))
        self.search.setMinimumWidth(170);self.search.setMaximumWidth(270);row.addWidget(self.search)
        layout.addLayout(row)
        self.team_tabs.currentChanged.connect(self._team_changed)
        self.area_tabs.currentChanged.connect(self._area_changed)
        self._team_changed()

    def team(self):
        return self.team_tabs.tabData(self.team_tabs.currentIndex())
    def target(self):
        return self.area_tabs.tabData(self.area_tabs.currentIndex())
    def _team_changed(self,*_):
        team=self.team();self.area_tabs.blockSignals(True)
        while self.area_tabs.count():self.area_tabs.removeTab(0)
        for target in TARGETS:
            if target_team(target)==team:
                i=self.area_tabs.addTab(area_label(target));self.area_tabs.setTabData(i,target)
        current=self._last.get(team)
        index=next((i for i in range(self.area_tabs.count()) if self.area_tabs.tabData(i)==current),0)
        self.area_tabs.setCurrentIndex(index);self.area_tabs.blockSignals(False)
        if self.target():self._last[team]=self.target()
        self._labels();self.changed.emit()
    def _area_changed(self,*_):
        if self.target():self._last[self.team()]=self.target()
        self.changed.emit()
    def choose(self,target):
        """Select a stable target, even if the library contains no templates."""
        team=target_team(target)
        for i in range(self.team_tabs.count()):
            if self.team_tabs.tabData(i)==team:self.team_tabs.setCurrentIndex(i);break
        for i in range(self.area_tabs.count()):
            if self.area_tabs.tabData(i)==target:self.area_tabs.setCurrentIndex(i);break
    def update_counts(self,templates,selected_keys=()):
        chosen=set(selected_keys);self._counts={target:0 for target in TARGETS};self._chosen={target:0 for target in TARGETS}
        for t in templates:
            self._counts[t.target]+=1
            if t.key in chosen:self._chosen[t.target]+=1
        self._labels()
    def _labels(self):
        for i in range(self.team_tabs.count()):
            team=self.team_tabs.tabData(i)
            targets=[t for t in TARGETS if target_team(t)==team]
            count=sum(self._counts.get(t,0) for t in targets)
            selected=sum(self._chosen.get(t,0) for t in targets)
            suffix=f" ({selected}/{count})" if self.selection_mode else ""
            self.team_tabs.setTabText(i,team_label(team)+suffix)
            self.team_tabs.setTabToolTip(i,tr("{count} software templates",count=count))
        for i in range(self.area_tabs.count()):
            target=self.area_tabs.tabData(i)
            count=self._counts.get(target,0);selected=self._chosen.get(target,0)
            suffix=f" ({selected}/{count})" if self.selection_mode else f" ({count})"
            self.area_tabs.setTabText(i,area_label(target)+suffix)
            self.area_tabs.setTabToolTip(i,"/".join(TARGETS[target]))

def preview_node(parent,template,version=None,path=None,short=False):
    destination=str(path or template.relative).replace("\\","/")
    root=QTreeWidgetItem(parent,[Path(path or template.relative).name if short else destination])
    root.setToolTip(0,destination)
    if short and root.treeWidget().columnCount()>1:root.setText(1,version or "")
    QTreeWidgetItem(root,[INFO+(" — "+version if version else "")])
    nodes={():root}
    for rel in template.folders:
        parts=tuple(rel.split("/"))
        for i,name in enumerate(parts,1):
            if parts[:i] not in nodes:
                nodes[parts[:i]]=QTreeWidgetItem(nodes[parts[:i-1]],[name])
    root.setExpanded(True)
    for item in nodes.values():item.setExpanded(True)
    return root

def section_node(parent,label,level=0):
    node=QTreeWidgetItem(parent,[label])
    font=node.font(0);font.setBold(True);node.setFont(0,font)
    node.setForeground(0,QBrush(QColor("#173c64" if level==0 else "#355f89")))
    node.setBackground(0,QBrush(QColor("#dfeaf6" if level==0 else "#f0f5fb")))
    node.setExpanded(True)
    return node

def grouped_preview(tree,rows):
    """rows: (template, version, project-relative destination)."""
    expanded=set()
    def remember(item):
        key=item.data(0,ROLE)
        if key and item.isExpanded():expanded.add(key)
        for i in range(item.childCount()):remember(item.child(i))
    for i in range(tree.topLevelItemCount()):remember(tree.topLevelItem(i))
    tree.clear();teams={};areas={}
    for template,version,path in sorted(rows,key=lambda row:template_order(row[0])):
        team=template.team;target=template.target
        if team not in teams:teams[team]=section_node(tree,team_label(team))
        if target not in areas:
            group_path=str(Path(path).parent).replace("\\","/")
            if target=="SIM":
                areas[target]=teams[team]
            else:
                areas[target]=section_node(teams[team],area_label(target)+" · "+Path(path).parent.name,1)
                areas[target].setToolTip(0,group_path)
        item=preview_node(areas[target],template,version,path,short=True)
        key=template.target+"|"+template.folder.casefold()
        item.setData(0,ROLE,key)
        item.setExpanded(key in expanded)
    # Keep group headings open, but show only software names by default.
    for node in teams.values():node.setExpanded(True)
    for node in areas.values():node.setExpanded(True)

def table_setup(table,headers):
    table.setColumnCount(len(headers));table.setHorizontalHeaderLabels([tr(s) for s in headers])
    table.setAlternatingRowColors(True);table.verticalHeader().hide()
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

class TemplateEditor(QDialog):
    def __init__(self,parent,template=None):
        super().__init__(parent);self.result=None;self.resize(1020,680)
        self.setWindowTitle(tr("Edit software template" if template else "Add software template"))
        outer=QVBoxLayout(self)
        outer.addWidget(caption("Edit software template" if template else "Add software template",True))
        form=QFormLayout()
        self.name=QLineEdit(template.software if template else "")
        self.target=QComboBox()
        for target,parts in TARGETS.items():self.target.addItem(target+"  •  "+"/".join(parts),target)
        if template:self.target.setCurrentIndex(self.target.findData(template.target))
        self.folder=QLineEdit(template.folder if template else "")
        self.folder.setPlaceholderText("Inventor")
        self.description=QLineEdit(template.description if template else "")
        self.description.setMaxLength(500)
        form.addRow(tr("Software"),self.name);form.addRow(tr("Team destination"),self.target)
        form.addRow(tr("Folder name"),self.folder);form.addRow(tr("Description"),self.description)
        outer.addLayout(form)
        outer.addWidget(caption("One folder path per line. Use / to create subfolders. Leave empty for a native-project folder only."))
        split=QSplitter();outer.addWidget(split,1)
        self.paths=QPlainTextEdit("\n".join(template.folders) if template else "")
        self.paths.setPlaceholderText("Project\nLibrary/Parts\nLibrary/Assemblies\nBackup")
        split.addWidget(self.paths)
        self.preview=QTreeWidget();self.preview.setHeaderLabels([tr("Folder preview")]);split.addWidget(self.preview);split.setSizes([470,510])
        self.issue=caption("");outer.addWidget(self.issue)
        row=QHBoxLayout();row.addStretch();row.addWidget(button("Cancel",self.reject));self.save_button=button("Save template",self.apply,True);row.addWidget(self.save_button);outer.addLayout(row)
        for field in (self.name,self.folder,self.description):field.textChanged.connect(self.refresh)
        self.target.currentIndexChanged.connect(self.refresh);self.paths.textChanged.connect(self.refresh)
        self.refresh()

    def template(self):
        return Template(self.name.text().strip(),self.target.currentData(),self.folder.text().strip(),
            tuple(s.strip() for s in self.paths.toPlainText().splitlines() if s.strip()),self.description.text()).validate()

    def refresh(self,*_):
        self.preview.clear();self.issue.clear()
        try:
            t=self.template();preview_node(self.preview,t);self.save_button.setEnabled(True)
        except ValueError as exc:
            self.issue.setText(tr(str(exc)));self.save_button.setEnabled(False)

    def apply(self):
        try:self.result=self.template();self.accept()
        except ValueError as exc:self.issue.setText(tr(str(exc)))

class SoftwareLibraryPage(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);self.templates=[];self.load_ok=False
        outer=QVBoxLayout(self);outer.setContentsMargins(26,24,26,24);outer.setSpacing(12)
        outer.addWidget(caption("Software Library",True))
        outer.addWidget(caption("Manage reusable software folder templates for every engineering team. Changes apply to future selections only."))
        self.sections=SoftwareSections(self);outer.addWidget(self.sections)
        self.search=self.sections.search
        split=QSplitter();outer.addWidget(split,1)
        left=QWidget();layout=QVBoxLayout(left);layout.setContentsMargins(0,0,0,0)
        self.table=QTableWidget(0,2);table_setup(self.table,("Software","Folder name"))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table,1)
        self.count=caption("");layout.addWidget(self.count);split.addWidget(left)
        right=QWidget();r=QVBoxLayout(right);r.setContentsMargins(9,0,0,0);r.setSpacing(10)
        self.selected=caption("",True);r.addWidget(self.selected)
        self.destination=caption("");r.addWidget(self.destination)
        self.description=caption("");r.addWidget(self.description)
        self.tree=QTreeWidget();self.tree.setHeaderLabels([tr("Folder structure")]);r.addWidget(self.tree,1)
        row=QHBoxLayout();self.edit_button=button("Edit template",self.edit,True);self.delete_button=button("Remove template",self.remove)
        row.addWidget(self.edit_button);row.addWidget(self.delete_button);r.addLayout(row)
        split.addWidget(right);split.setSizes([510,560])
        actions=QHBoxLayout();self.add_button=button("+ Add software",self.add,True);actions.addWidget(self.add_button)
        self.import_button=button("Import library",self.import_library);actions.addWidget(self.import_button)
        self.export_button=button("Export library",self.export_library);actions.addWidget(self.export_button)
        self.reload_button=button("Refresh",self.reload);actions.addWidget(self.reload_button);actions.addStretch()
        outer.addLayout(actions)
        self.status=caption("");outer.addWidget(self.status)
        self.sections.changed.connect(self.filter);self.search.textChanged.connect(self.filter)
        self.table.itemSelectionChanged.connect(self.show_selected);self.table.cellDoubleClicked.connect(lambda *_:self.edit())
        self.reload()

    def reload(self,*_):
        try:self.templates=load_library();self.load_ok=True;self.status.clear()
        except (OSError,ValueError) as exc:
            self.templates=[];self.load_ok=False;self.status.setText(tr("Library could not be read; existing data was not changed.")+" "+tr(str(exc)))
        self.populate()

    def populate(self,key=None):
        self.table.blockSignals(True);self.table.setRowCount(0)
        self.table.setSortingEnabled(False)
        self.templates.sort(key=template_order)
        for i,t in enumerate(self.templates):
            self.table.insertRow(i)
            for col,value in enumerate((t.software,t.folder)):
                item=QTableWidgetItem(value);item.setData(ROLE,i);self.table.setItem(i,col,item)
        self.table.blockSignals(False)
        self.sections.update_counts(self.templates)
        for b in (self.add_button,self.import_button,self.export_button):b.setEnabled(self.load_ok)
        if key:
            chosen=next((t for t in self.templates if t.key==key),None)
            if chosen:
                self.search.clear();self.sections.choose(chosen.target)
        self.filter()
        if key:
            for i,t in enumerate(self.templates):
                if t.key==key and not self.table.isRowHidden(i):self.table.selectRow(i);break

    def filter(self,*_):
        target=self.sections.target();q=self.search.text().strip().casefold()
        visible=[]
        for i,t in enumerate(self.templates):
            show=target==t.target and q in " ".join((t.software,t.folder,t.description)).casefold()
            self.table.setRowHidden(i,not show)
            if show:visible.append(i)
        self.count.setText(tr("{shown} in this area · {total} in library",shown=len(visible),total=len(self.templates)))
        if self.table.currentRow() not in visible or not self.table.selectedItems():
            self.table.clearSelection()
            if visible:self.table.selectRow(visible[0])
        self.show_selected()

    def current(self):
        row=self.table.currentRow()
        if row>=0 and not self.table.isRowHidden(row) and self.table.selectedItems():
            return self.templates[row]
        return None

    def show_selected(self):
        self.tree.clear();t=self.current()
        for b in (self.edit_button,self.delete_button):b.setEnabled(bool(t and self.load_ok))
        if not t:
            self.selected.setText(tr("Select a software template"));self.destination.clear();self.description.clear();return
        self.selected.setText(t.software)
        self.destination.setText(str(t.relative).replace("\\","/"))
        self.description.setText(tr(t.description) if t.description else "")
        preview_node(self.tree,t)

    def commit(self,new,key=None):
        try:
            new=normalize_templates(new);save_library(new);self.templates=new;self.populate(key);self.status.setText(tr("Software library saved. Existing projects are unchanged."))
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

    def add(self):
        dialog=TemplateEditor(self)
        target=self.sections.target()
        if target:dialog.target.setCurrentIndex(dialog.target.findData(target))
        if dialog.exec():self.commit(self.templates+[dialog.result],dialog.result.key)

    def edit(self):
        t=self.current()
        if not t:return
        dialog=TemplateEditor(self,t)
        if dialog.exec():self.commit([dialog.result if x.key==t.key else x for x in self.templates],dialog.result.key)

    def remove(self):
        t=self.current()
        if not t:return
        if QMessageBox.question(self,"eMS",tr("Remove this template from the library? Existing project folders will not be deleted."))==QMessageBox.StandardButton.Yes:
            self.commit([x for x in self.templates if x.key!=t.key])

    def export_library(self):
        path,_=QFileDialog.getSaveFileName(self,tr("Export library"),"eMS_Software_Library.json","JSON (*.json)")
        if not path:return
        try:
            Path(path).write_text(json.dumps(serialize(self.templates),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            self.status.setText(tr("Software library exported."))
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

    def import_library(self):
        path,_=QFileDialog.getOpenFileName(self,tr("Import library"),"","JSON (*.json)")
        if not path:return
        try:
            incoming=decode(json.loads(Path(path).read_text(encoding="utf-8")))
            keys={x.key for x in self.templates}
            names={(x.target,x.software.casefold()) for x in self.templates}
            additions=[x for x in incoming if x.key not in keys and (x.target,x.software.casefold()) not in names]
            if QMessageBox.question(self,"eMS",tr("Import {count} new templates? Matching library entries will be kept unchanged.",count=len(additions)))==QMessageBox.StandardButton.Yes:
                self.commit(self.templates+additions)
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

class SoftwareDialog(QDialog):
    def __init__(self,parent,selected=(),project=None):
        super().__init__(parent);self.project=Path(project) if project is not None else None
        self.templates=load_library();self.entries=normalize_selections(selected);self.resize(1180,720)
        self.setWindowTitle(tr("Project Software"))
        outer=QVBoxLayout(self);outer.addWidget(caption("Project Software",True))
        outer.addWidget(caption("Tick the software and team destination required by the customer. Enter the version; folder names never include it."))
        self.sections=SoftwareSections(self,selection_mode=True);outer.addWidget(self.sections)
        self.search=self.sections.search
        split=QSplitter();outer.addWidget(split,1)
        self.table=QTableWidget(0,3);table_setup(self.table,("Use","Software","Version"))
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(2,145)
        list_panel=QWidget();list_layout=QVBoxLayout(list_panel);list_layout.setContentsMargins(0,0,0,0)
        list_layout.addWidget(self.table,1);self.filter_status=caption("");self.filter_status.hide();list_layout.addWidget(self.filter_status)
        split.addWidget(list_panel)
        self.preview=QTreeWidget();self.preview.setHeaderLabels([tr("Selected folder preview"),tr("Version")])
        self.preview.setColumnWidth(0,310);self.preview.header().setStretchLastSection(True)
        split.addWidget(self.preview);split.setSizes([690,480])
        self.existing=QTreeWidget()
        if self.project is not None:
            outer.addWidget(caption("Existing software folders — read only"))
            self.existing.setHeaderLabels([tr("Software"),tr("Version"),tr("Folder")])
            self.existing.setColumnWidth(0,250);self.existing.setColumnWidth(1,120)
            self.existing.setMaximumHeight(180);outer.addWidget(self.existing)
            self.existing.itemDoubleClicked.connect(self.open_existing)
        self.issue=caption("");outer.addWidget(self.issue)
        row=QHBoxLayout();self.count=caption("");row.addWidget(self.count,1)
        row.addWidget(button("Cancel" if self.project is None else "Close",self.reject))
        self.apply_button=button("Use selected software" if self.project is None else "Create selected software folders",self.apply,True)
        row.addWidget(self.apply_button);outer.addLayout(row)
        self.table.itemChanged.connect(self.on_change);self.sections.changed.connect(self.filter);self.search.textChanged.connect(self.filter)
        self.populate();self.refresh_existing()
        if self.entries:self.sections.choose(self.entries[0].template.target)

    def populate(self):
        chosen={s.template.key:s for s in self.entries}
        # Keep selected snapshots even if another library edit removed an entry.
        self.templates=[chosen[t.key].template if t.key in chosen else t for t in self.templates]
        known={t.key for t in self.templates}
        self.templates.extend(s.template for s in self.entries if s.template.key not in known)
        self.templates.sort(key=template_order)
        self.table.blockSignals(True);self.table.setRowCount(0)
        for i,t in enumerate(self.templates):
            self.table.insertRow(i)
            check=QTableWidgetItem();check.setFlags(READ_ONLY|Qt.ItemFlag.ItemIsUserCheckable)
            check.setCheckState(CHECKED if t.key in chosen else UNCHECKED);self.table.setItem(i,0,check)
            item=QTableWidgetItem(t.software);item.setFlags(READ_ONLY);self.table.setItem(i,1,item)
            item=QTableWidgetItem(chosen[t.key].version if t.key in chosen else "")
            self.table.setItem(i,2,item)
        self.table.blockSignals(False);self.filter();self.update_preview()

    def filter(self,*_):
        target=self.sections.target();q=self.search.text().strip().casefold()
        visible=0
        for i,t in enumerate(self.templates):
            show=target==t.target and q in " ".join((t.software,t.folder)).casefold()
            self.table.setRowHidden(i,not show)
            visible+=int(show)
        self.filter_status.setText(tr("No matching software in this area."))
        self.filter_status.setVisible(not visible)

    def on_change(self,item):
        if item.column()==2:
            t=self.templates[item.row()]
            self.table.blockSignals(True)
            for i,other in enumerate(self.templates):
                if i!=item.row() and (other.team,other.software.casefold())==(t.team,t.software.casefold()):
                    self.table.item(i,2).setText(item.text())
            self.table.blockSignals(False)
        self.update_preview()

    def selection(self):
        return normalize_selections([Selection(t,self.table.item(i,2).text().strip())
            for i,t in enumerate(self.templates) if self.table.item(i,0).checkState()==CHECKED])

    def update_preview(self):
        self.issue.clear()
        raw=[(t,self.table.item(i,2).text().strip()) for i,t in enumerate(self.templates)
            if self.table.item(i,0).checkState()==CHECKED]
        self.sections.update_counts(self.templates,[t.key for t,_ in raw])
        self.count.setText(tr("{count} software templates selected",count=len(raw)))
        rows=[]
        try:
            selections=self.selection()
            if self.project is not None and selections:
                results=plan(self.project,selections)
                rows=[(s.template,s.version,path.relative_to(self.project)) for s,path in results]
            else:
                rows=[(s.template,s.version,s.template.relative) for s in selections]
            self.apply_button.setEnabled(bool(selections) or self.project is None)
        except (OSError,ValueError) as exc:
            self.issue.setText(tr(str(exc)));self.apply_button.setEnabled(False)
            # Keep the grouped selection visible while the user enters versions;
            # actual creation remains disabled until the full plan is valid.
            for t,version in raw:
                try:
                    path=t.relative if self.project is None else checked_root(self.project,t.target).relative_to(self.project)/t.root_name
                    rows.append((t,version or tr("Version required"),path))
                except (OSError,ValueError):continue
        grouped_preview(self.preview,rows)

    def refresh_existing(self):
        if self.project is None:return
        self.existing.clear();teams={};areas={}
        rows=sorted(list_environments(self.project),key=lambda row:template_order(row[0].template))
        for s,path in rows:
            t=s.template
            if t.team not in teams:teams[t.team]=section_node(self.existing,team_label(t.team))
            if t.target not in areas:
                areas[t.target]=teams[t.team] if t.target=="SIM" else section_node(teams[t.team],area_label(t.target),1)
            item=QTreeWidgetItem(areas[t.target],[t.software,s.version,str(path.relative_to(self.project))]);item.setData(0,ROLE,str(path))
        self.existing.expandAll()

    def open_existing(self,item,*_):
        value=item.data(0,ROLE)
        if not value:return
        p=Path(value)
        if not p.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))):
            QMessageBox.warning(self,"eMS",tr("Windows could not open this path."))

    def apply(self):
        try:
            choices=self.selection()
            if self.project is None:self.entries=choices;self.accept();return
            add_environments(self.project,choices)
            self.entries=[];self.templates=load_library();self.populate();self.refresh_existing()
            QMessageBox.information(self,"eMS",tr("Software folders created. Existing project files are unchanged."))
        except (OSError,ValueError) as exc:
            self.refresh_existing();self.update_preview();QMessageBox.warning(self,"eMS",tr(str(exc)))
