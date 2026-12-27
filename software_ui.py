"""Software library, editable nested folder templates, and project selector."""
from pathlib import Path
import json
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QPlainTextEdit,
    QPushButton,QComboBox,QTreeWidget,QTreeWidgetItem,QTableWidget,QTableWidgetItem,
    QHeaderView,QAbstractItemView,QSplitter,QMessageBox,QFileDialog
)
from i18n import tr
from software_core import (TARGETS,TEAMS,INFO,Template,Selection,normalize_templates,
    normalize_selections,load_library,save_library,serialize,decode,default_templates,
    list_environments,add_environments,plan)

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

def filters(layout):
    row=QHBoxLayout();team=QComboBox()
    team.addItem(tr("All teams"),"")
    for name in TEAMS:team.addItem(name,name)
    search=QLineEdit();search.setPlaceholderText(tr("Search software..."))
    row.addWidget(team);row.addWidget(search,1);layout.addLayout(row)
    return team,search

def preview_node(parent,template,version=None,path=None):
    destination=str(path or template.relative).replace("\\","/")
    root=QTreeWidgetItem(parent,[destination])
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
        self.team,self.search=filters(outer)
        split=QSplitter();outer.addWidget(split,1)
        left=QWidget();layout=QVBoxLayout(left);layout.setContentsMargins(0,0,0,0)
        self.table=QTableWidget(0,2);table_setup(self.table,("Software","Team destination"))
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
        self.team.currentIndexChanged.connect(self.filter);self.search.textChanged.connect(self.filter)
        self.table.itemSelectionChanged.connect(self.show_selected);self.table.cellDoubleClicked.connect(lambda *_:self.edit())
        self.reload()

    def reload(self,*_):
        try:self.templates=load_library();self.load_ok=True;self.status.clear()
        except (OSError,ValueError) as exc:
            self.templates=[];self.load_ok=False;self.status.setText(tr("Library could not be read; existing data was not changed.")+" "+tr(str(exc)))
        self.populate()

    def populate(self,key=None):
        self.table.setRowCount(0)
        self.table.setSortingEnabled(False)
        self.templates.sort(key=lambda t:(TEAMS.index(t.team),t.target,t.software.casefold()))
        for i,t in enumerate(self.templates):
            self.table.insertRow(i)
            for col,value in enumerate((t.software,t.target)):
                item=QTableWidgetItem(value);item.setData(ROLE,i);self.table.setItem(i,col,item)
        for b in (self.add_button,self.import_button,self.export_button):b.setEnabled(self.load_ok)
        self.filter()
        if key:
            for i,t in enumerate(self.templates):
                if t.key==key and not self.table.isRowHidden(i):self.table.selectRow(i);break

    def filter(self,*_):
        team=self.team.currentData();q=self.search.text().strip().casefold()
        visible=[]
        for i,t in enumerate(self.templates):
            show=(not team or team==t.team) and q in " ".join((t.software,t.folder,t.target,t.description)).casefold()
            self.table.setRowHidden(i,not show)
            if show:visible.append(i)
        self.count.setText(tr("{shown} / {total} templates",shown=len(visible),total=len(self.templates)))
        if self.table.currentRow() not in visible:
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
        if self.team.currentData():
            target=next(t for t in TARGETS if t.split(" / ")[0]==self.team.currentData())
            dialog.target.setCurrentIndex(dialog.target.findData(target))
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
        self.team,self.search=filters(outer)
        split=QSplitter();outer.addWidget(split,1)
        self.table=QTableWidget(0,4);table_setup(self.table,("Use","Software","Team destination","Version"))
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch)
        split.addWidget(self.table)
        self.preview=QTreeWidget();self.preview.setHeaderLabels([tr("Selected folder preview")]);split.addWidget(self.preview);split.setSizes([690,480])
        self.existing=QTreeWidget()
        if self.project is not None:
            outer.addWidget(caption("Existing software folders — read only"))
            self.existing.setHeaderLabels([tr("Software"),tr("Team destination"),tr("Version"),tr("Folder")])
            self.existing.setColumnWidth(0,220);self.existing.setColumnWidth(1,150);self.existing.setColumnWidth(2,90)
            self.existing.setMaximumHeight(150);outer.addWidget(self.existing)
            self.existing.itemDoubleClicked.connect(self.open_existing)
        self.issue=caption("");outer.addWidget(self.issue)
        row=QHBoxLayout();self.count=caption("");row.addWidget(self.count,1)
        row.addWidget(button("Cancel" if self.project is None else "Close",self.reject))
        self.apply_button=button("Use selected software" if self.project is None else "Create selected software folders",self.apply,True)
        row.addWidget(self.apply_button);outer.addLayout(row)
        self.table.itemChanged.connect(self.on_change);self.team.currentIndexChanged.connect(self.filter);self.search.textChanged.connect(self.filter)
        self.populate();self.refresh_existing()

    def populate(self):
        chosen={s.template.key:s for s in self.entries}
        # Keep selected snapshots even if another library edit removed an entry.
        self.templates=[chosen[t.key].template if t.key in chosen else t for t in self.templates]
        known={t.key for t in self.templates}
        self.templates.extend(s.template for s in self.entries if s.template.key not in known)
        self.templates.sort(key=lambda t:(TEAMS.index(t.team),t.target,t.software.casefold()))
        self.table.blockSignals(True);self.table.setRowCount(0)
        for i,t in enumerate(self.templates):
            self.table.insertRow(i)
            check=QTableWidgetItem();check.setFlags(READ_ONLY|Qt.ItemFlag.ItemIsUserCheckable)
            check.setCheckState(CHECKED if t.key in chosen else UNCHECKED);self.table.setItem(i,0,check)
            for col,value in ((1,t.software),(2,t.target)):
                item=QTableWidgetItem(value);item.setFlags(READ_ONLY);self.table.setItem(i,col,item)
            item=QTableWidgetItem(chosen[t.key].version if t.key in chosen else "")
            self.table.setItem(i,3,item)
        self.table.blockSignals(False);self.filter();self.update_preview()

    def filter(self,*_):
        team=self.team.currentData();q=self.search.text().strip().casefold()
        for i,t in enumerate(self.templates):
            show=(not team or t.team==team) and q in " ".join((t.software,t.folder,t.target)).casefold()
            self.table.setRowHidden(i,not show)

    def on_change(self,item):
        if item.column()==3:
            t=self.templates[item.row()]
            self.table.blockSignals(True)
            for i,other in enumerate(self.templates):
                if i!=item.row() and (other.team,other.software.casefold())==(t.team,t.software.casefold()):
                    self.table.item(i,3).setText(item.text())
            self.table.blockSignals(False)
        self.update_preview()

    def selection(self):
        return normalize_selections([Selection(t,self.table.item(i,3).text().strip())
            for i,t in enumerate(self.templates) if self.table.item(i,0).checkState()==CHECKED])

    def update_preview(self):
        self.preview.clear();self.issue.clear()
        count=sum(self.table.item(i,0).checkState()==CHECKED for i in range(self.table.rowCount()))
        self.count.setText(tr("{count} software templates selected",count=count))
        try:
            selections=self.selection()
            if self.project is not None and selections:
                results=plan(self.project,selections)
                for s,path in results:preview_node(self.preview,s.template,s.version,path.relative_to(self.project))
            else:
                for s in selections:preview_node(self.preview,s.template,s.version)
            self.apply_button.setEnabled(bool(selections) or self.project is None)
        except (OSError,ValueError) as exc:
            self.issue.setText(tr(str(exc)));self.apply_button.setEnabled(False)

    def refresh_existing(self):
        if self.project is None:return
        self.existing.clear()
        for s,path in list_environments(self.project):
            t=s.template;item=QTreeWidgetItem(self.existing,[t.software,t.target,s.version,str(path.relative_to(self.project))]);item.setData(0,ROLE,str(path))

    def open_existing(self,item,*_):
        p=Path(item.data(0,ROLE))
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
