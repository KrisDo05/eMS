"""Global customer hierarchy manager and cascading project picker."""
from pathlib import Path
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,
    QTreeWidget,QTreeWidgetItem,QFormLayout,QFileDialog,QMessageBox,QComboBox,QHeaderView,QListWidget,QListWidgetItem)
from PySide6.QtCore import Qt
from i18n import tr
from guide_ui import open_guide
from factory_ui import FactoryWorkspace
from factory_core import import_factory
from hierarchy_core import plan_reclassify,reclassify_factories
from customer_master import MasterDB,LEVELS,CODE_FIELDS,NAME_FIELDS,ancestry,project_record,export_workbook,SHEETS
from customer_core import import_records
from project_core import scan_projects
from openpyxl import load_workbook

def button(text,fn):
    b=QPushButton(tr(text)); b.clicked.connect(fn); return b

class NodeEdit(QDialog):
    def __init__(self,parent,level,record=None):
        super().__init__(parent); self.setWindowTitle(tr(LEVELS[level])); self.resize(540,400); self.fields={}
        layout=QVBoxLayout(self); form=QFormLayout()
        for k,label in [("code","Code"),("name","Name"),("location","Location"),("contact","Contact Name"),("email","Email"),("phone","Phone")]:
            w=QLineEdit((record or {}).get(k,"")); self.fields[k]=w; form.addRow(tr(CODE_FIELDS[level] if k=="code" else NAME_FIELDS[level] if k=="name" else label)+(" *" if k in ("code","name") else ""),w)
        layout.addLayout(form); row=QHBoxLayout(); row.addStretch(); row.addWidget(button("Cancel",self.reject)); row.addWidget(button("Save",self.accept)); layout.addLayout(row)
    def values(self): return {k:v.text().strip() for k,v in self.fields.items()}

class MasterPicker(QDialog):
    def __init__(self,parent,root=None,database=None):
        super().__init__(parent); self.database=database or MasterDB(); self.root=root; self.selected_record=None
        self.setWindowTitle(tr("Customer Database")); self.resize(680,460)
        layout=QVBoxLayout(self); layout.addWidget(QLabel(tr("Select customer, factory, plant and line in order.")))
        form=QFormLayout(); self.choices=[]
        for i,level in enumerate(LEVELS):
            combo=QComboBox(); combo.setMinimumWidth(350); self.choices.append(combo); form.addRow(tr(level),combo)
            combo.currentIndexChanged.connect(lambda _,i=i:self.populate_from(i+1))
        layout.addLayout(form); self.reference=QLabel(); layout.addWidget(self.reference); layout.addStretch()
        row=QHBoxLayout(); self.guide_button=button("User Guide",lambda:open_guide(self)); row.addWidget(self.guide_button); row.addWidget(button("Manage database",self.manage)); row.addStretch(); row.addWidget(button("Use selected customer",self.choose)); row.addWidget(button("Cancel",self.reject)); layout.addLayout(row)
        self.reload()

    def reload(self):
        self.nodes=self.database.nodes(); self.populate_from(0)
    def populate_from(self,start):
        for i in range(start,len(self.choices)):
            c=self.choices[i]; parent=self.choices[i-1].currentData() if i else None
            c.blockSignals(True); c.clear(); c.addItem(tr("Select..."),None)
            if i==0 or parent is not None:
                for n in self.nodes:
                    if n["level"]==i and n["parent"]==parent: c.addItem(n["code"]+" — "+n["name"],n["id"])
            c.setEnabled(c.count()>1); c.blockSignals(False)
        id=self.deepest()
        self.reference.setText(tr("Location Reference")+": "+project_record(self.nodes,id).get("Location Reference","") if id is not None else "")
    def deepest(self):
        return next((c.currentData() for c in reversed(self.choices) if c.currentData() is not None),None)
    def choose(self):
        id=self.deepest()
        if id is None:
            QMessageBox.information(self,"eMS",tr("Select a customer site first.")); return
        self.selected_record=project_record(self.nodes,id); self.accept()
    def manage(self):
        CustomerDialog(self,self.root,database=self.database).exec(); self.reload()

class ReclassifyDialog(QDialog):
    def __init__(self,parent,nodes,customer,selected=None):
        super().__init__(parent); self.nodes=nodes; self.customer=customer; self.resize(660,540)
        self.setWindowTitle(tr("Correct factory / plant level"))
        layout=QVBoxLayout(self)
        label=QLabel(tr("Customer")+": "+customer["code"]+" - "+customer["name"]); layout.addWidget(label)
        label=QLabel(tr("First create the real factory. Choose it as destination, then check the factories entered in place of plants.")); label.setWordWrap(True); layout.addWidget(label)
        self.factories=[n for n in nodes if n["parent"]==customer["id"] and n["level"]==1]
        self.destination=QComboBox(); self.destination.addItem(tr("Select..."),None)
        for n in self.factories: self.destination.addItem(n["code"]+" - "+n["name"],n["id"])
        form=QFormLayout(); form.addRow(tr("Destination factory"),self.destination); layout.addLayout(form)
        layout.addWidget(QLabel(tr("Factories to convert into plants")))
        self.sources=QListWidget(); layout.addWidget(self.sources,1)
        for n in self.factories:
            item=QListWidgetItem(n["code"]+" - "+n["name"]); item.setData(Qt.ItemDataRole.UserRole,n["id"])
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if n["id"]==selected else Qt.CheckState.Unchecked); self.sources.addItem(item)
        self.preview=QLabel(); self.preview.setWordWrap(True); layout.addWidget(self.preview)
        warning=QLabel(tr("Every descendant shifts one level. Existing project snapshots are not changed. A database backup is created before saving.")); warning.setWordWrap(True); layout.addWidget(warning)
        row=QHBoxLayout(); row.addStretch(); row.addWidget(button("Cancel",self.reject)); self.apply_button=button("Convert to plants",self.confirm); row.addWidget(self.apply_button); layout.addLayout(row)
        self.destination.currentIndexChanged.connect(self.update_preview); self.sources.itemChanged.connect(self.update_preview); self.update_preview()
    def selection(self):
        return self.destination.currentData(),[self.sources.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.sources.count()) if self.sources.item(i).checkState()==Qt.CheckState.Checked]
    def update_preview(self,*_):
        target,source=self.selection()
        self.apply_button.setEnabled(False)
        try:
            changes=plan_reclassify(self.nodes,target,source)
            lookup={n["id"]:n for n in self.nodes}
            prefix=project_record(self.nodes,target)["Location Reference"]
            paths=[project_record(self.nodes,id)["Location Reference"]+" → "+prefix+"/"+lookup[id]["code"] for id in source]
            self.preview.setText("\n".join(paths)+"\n"+tr("Affected records: {count}",count=len(changes)))
            self.apply_button.setEnabled(True)
        except ValueError as exc: self.preview.setText(tr(str(exc)))
    def confirm(self):
        if QMessageBox.question(self,"eMS",tr("Confirm conversion and create a database backup? Existing project files will not be changed."))==QMessageBox.StandardButton.Yes: self.accept()

class CustomerDialog(QDialog):
    def __init__(self,parent,root=None,database=None):
        super().__init__(parent); self.database=database or MasterDB(); self.root=root; self.nodes=[]; self.projects=[]
        self.setWindowTitle(tr("Customer Database")); self.resize(1320,740)
        layout=QVBoxLayout(self); title=QLabel(tr("Global Customer Master")); title.setObjectName("title"); layout.addWidget(title)
        info=QLabel(tr("Customer → Factory → Plant → Line → Cell → Station. Codes are unique within each parent. Old projects are not changed.")); info.setWordWrap(True); layout.addWidget(info)
        self.search=QLineEdit(); self.search.setPlaceholderText(tr("Search customers...")); layout.addWidget(self.search)
        row=QHBoxLayout()
        row.addWidget(button("Factory Workspace",self.workspace)); row.addWidget(button("Add customer",self.add_customer))
        self.add_child_button=button("Add child",self.add_child); row.addWidget(self.add_child_button)
        row.addWidget(button("Edit selected",self.edit)); self.reclassify_button=button("Correct factory / plant level",self.reclassify); row.addWidget(self.reclassify_button)
        row.addWidget(button("Delete selected",self.delete)); row.addWidget(button("Refresh",self.refresh))
        row.addStretch(); layout.addLayout(row)
        tools=QHBoxLayout()
        for text,fn in [("Import database",self.import_file),("Import existing projects",self.import_projects),("Export Excel",self.export),("Excel template",self.template)]: tools.addWidget(button(text,fn))
        self.guide_button=button("User Guide",lambda:open_guide(self)); tools.addWidget(self.guide_button)
        tools.addStretch(); layout.addLayout(tools)
        self.tree=QTreeWidget(); self.tree.setHeaderLabels([tr(x) for x in ("Name","Level",*CODE_FIELDS,"Location","Projects","Contact Name")])
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.tree.header().setStretchLastSection(False)
        for i,w in enumerate((245,135,120,115,105,105,100,100,155,85,150)): self.tree.setColumnWidth(i,w)
        self.tree.setAlternatingRowColors(True); layout.addWidget(self.tree,1)
        self.ref_label=QLabel(); self.ref_label.setWordWrap(True); layout.addWidget(self.ref_label)
        self.tree.currentItemChanged.connect(self.selection_changed)
        self.status=QLabel(); layout.addWidget(self.status)
        row=QHBoxLayout(); row.addStretch(); row.addWidget(button("Close",self.reject)); layout.addLayout(row)
        self.tree.itemDoubleClicked.connect(lambda *_:self.edit())
        self.search.textChanged.connect(self.fill)
        self.refresh()
    def warn(self,exc): QMessageBox.warning(self,"eMS",tr(str(exc)))
    def refresh(self):
        try:
            self.nodes=self.database.nodes()
            self.projects=[d for _,d in scan_projects(self.root)[0]] if self.root and Path(self.root).is_dir() else []
            self.fill()
        except Exception as exc: self.warn(exc)
    def count_projects(self,node):
        record=project_record(self.nodes,node["id"]); ref=record["Location Reference"].casefold()
        names=("Customer Name","Factory","Plant","Line")
        count=0
        for p in self.projects:
            pr=str(p.get("Location Reference","")).casefold()
            if pr:
                if pr==ref or pr.startswith(ref+"/"): count+=1
            elif node["level"]<=3 and str(p.get("Customer Code","")).casefold()==record["Customer Code"].casefold() and all(str(p.get(k,"")).casefold()==record.get(k,"").casefold() for k in names[:node["level"]+1]):
                count+=1
        return count
    def fill(self):
        previous=self.tree.currentItem(); old=previous.data(0,Qt.ItemDataRole.UserRole) if previous else None
        q=self.search.text().casefold(); self.tree.clear(); items={}; shown=set()
        if q:
            for n in self.nodes:
                if q in " ".join(str(n[k]) for k in ("code","name","location","contact","email","phone")).casefold():
                    shown.update(a["id"] for a in ancestry(self.nodes,n["id"]))
                    shown.add(n["id"])
            # Display descendants of matching roots too.
            for n in self.nodes:
                if n["parent"] in shown and q in " ".join(str(a["code"])+" "+str(a["name"]) for a in ancestry(self.nodes,n["id"])).casefold(): shown.add(n["id"])
        for n in self.nodes:
            if q and n["id"] not in shown: continue
            parent=self.tree if n["parent"] is None else items.get(n["parent"])
            if parent is None: continue
            record=project_record(self.nodes,n["id"])
            item=QTreeWidgetItem(parent,[n["name"],tr(LEVELS[n["level"]]),*[record.get(k,"") for k in CODE_FIELDS],n["location"],str(self.count_projects(n)),n["contact"]])
            item.setToolTip(0,record["Location Reference"])
            item.setData(0,Qt.ItemDataRole.UserRole,n); items[n["id"]]=item
        self.tree.expandAll()
        self.status.setText(" | ".join(f"{tr(level)}: {sum(n['level']==i for n in self.nodes)}" for i,level in enumerate(LEVELS)))
        self.items=items
        if old and old["id"] in items: self.tree.setCurrentItem(items[old["id"]])
        elif self.tree.topLevelItemCount(): self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self.selection_changed(self.tree.currentItem(),None)
    def selection_changed(self,item,_):
        n=item.data(0,Qt.ItemDataRole.UserRole) if item else None
        next_level=n["level"]+1 if n else 6
        self.add_child_button.setEnabled(next_level<6)
        self.add_child_button.setText(tr(("Add "+LEVELS[next_level].lower()) if next_level<6 else "Add child"))
        self.reclassify_button.setEnabled(bool(n and n["level"]<=1))
        self.ref_label.setText(tr("Location Reference")+": "+project_record(self.nodes,n["id"])["Location Reference"] if n else "")
    def reclassify(self):
        n=self.selected()
        if not n or n["level"]>1: return
        self.nodes=self.database.nodes()
        lookup={v["id"]:v for v in self.nodes}
        current=lookup.get(n["id"])
        if current!=n: self.warn(ValueError("Master record changed. Refresh first.")); self.refresh(); return
        customer=n if n["level"]==0 else lookup[n["parent"]]
        dlg=ReclassifyDialog(self,self.nodes,customer,n["id"] if n["level"]==1 else None)
        if dlg.exec():
            try:
                target,source=dlg.selection()
                count,backup=reclassify_factories(self.database,self.nodes,target,source)
                self.refresh()
                if target in self.items: self.tree.setCurrentItem(self.items[target])
                QMessageBox.information(self,"eMS",tr("Converted {count} records. Database backup:\n{path}",count=count,path=str(backup)))
            except Exception as exc: self.warn(exc)
    def selected(self):
        item=self.tree.currentItem()
        if item is None:
            QMessageBox.information(self,"eMS",tr("Select a customer site first.")); return None
        return item.data(0,Qt.ItemDataRole.UserRole)
    def new(self,parent,level):
        dialog=NodeEdit(self,level)
        if dialog.exec():
            try:
                id=self.database.add(parent,level,**dialog.values()); self.refresh()
                if id in self.items: self.tree.setCurrentItem(self.items[id])
            except Exception as exc: self.warn(exc)
    def workspace(self):
        item=self.tree.currentItem(); n=item.data(0,Qt.ItemDataRole.UserRole) if item else None
        try:
            FactoryWorkspace(self,self.database,n["id"] if n else None).exec(); self.refresh()
        except Exception as exc: self.warn(exc)
    def add_customer(self): self.new(None,0)
    def add_child(self):
        n=self.selected()
        if n:
            if n["level"]==len(LEVELS)-1: QMessageBox.information(self,"eMS",tr("Station is the last level.")); return
            self.new(n["id"],n["level"]+1)
    def edit(self):
        n=self.selected()
        if n:
            dialog=NodeEdit(self,n["level"],n)
            if dialog.exec():
                try: self.database.edit(n["id"],n,**dialog.values()); self.refresh()
                except Exception as exc: self.warn(exc)
    def delete(self):
        n=self.selected()
        if n and QMessageBox.question(self,"eMS",tr("Remove this customer site from the database only? Project folders will not be deleted."))==QMessageBox.StandardButton.Yes:
            try: self.database.delete(n["id"],n); self.refresh()
            except Exception as exc: self.warn(exc)
    def result(self,counts):
        self.refresh(); QMessageBox.information(self,"eMS",tr("Imported {added} new records; skipped {skipped} identical records.",added=counts[0],skipped=counts[1]))
    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self,tr("Import database"),"","Customer files (*.xlsx *.csv *.db *.sqlite *.sqlite3)")
        if path:
            try:
                if Path(path).suffix.lower()==".xlsx":
                    wb=load_workbook(path,read_only=True)
                    try:
                        master=all(s in wb.sheetnames for s in SHEETS)
                        factory="Factory_Info" in wb.sheetnames
                    finally: wb.close()
                    if factory: self.result(import_factory(self.database,path)); return
                    if master: self.result(self.database.import_workbook(path)); return
                self.result(self.database.import_legacy(import_records(path)))
            except Exception as exc: self.warn(exc)
    def import_projects(self):
        path=QFileDialog.getExistingDirectory(self,tr("Select project storage"),str(self.root or Path.home()))
        if path:
            try:
                projects,warnings=scan_projects(path)
                if warnings: QMessageBox.warning(self,"eMS","\n".join(warnings))
                self.result(self.database.import_legacy([d for _,d in projects]))
            except Exception as exc: self.warn(exc)
    def save(self,nodes,projects):
        path,_=QFileDialog.getSaveFileName(self,tr("Export Excel"),"Customer_Master.xlsx","Excel (*.xlsx)")
        if path:
            try: export_workbook(path,nodes,projects)
            except Exception as exc: self.warn(exc)
    def export(self): self.save(self.nodes,self.projects)
    def template(self): self.save([],[])
