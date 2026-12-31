"""Global customer hierarchy manager and cascading project picker."""
from pathlib import Path
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,
    QTreeWidget,QTreeWidgetItem,QFormLayout,QFileDialog,QMessageBox,QComboBox,QHeaderView,QListWidget,QListWidgetItem,
    QWidget,QFrame,QSplitter,QScrollArea,QMenu,QTableWidget,QTableWidgetItem,QAbstractItemView,QSizePolicy)
from PySide6.QtCore import Qt,QSize
from PySide6.QtGui import QColor,QBrush
from collections import Counter,defaultdict
from theme import ACCENT,MUTED,nav_icon
from i18n import tr
from guide_ui import open_guide
from factory_ui import FactoryWorkspace
from factory_core import import_factory
from hierarchy_core import plan_reclassify,reclassify_factories
from customer_master import MasterDB,LEVELS,CODE_FIELDS,NAME_FIELDS,ancestry,project_record,export_workbook,SHEETS
from customer_core import import_records
from plant_layout_ui import PlantLayoutDialog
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
    def __init__(self,parent,root=None,database=None,embedded=False,autoload=True):
        super().__init__(parent); self.database=database or MasterDB(); self.root=root; self.nodes=[]; self.projects=[]
        self.embedded=embedded; self.items={}; self.records={}; self.children={}; self.counts={}
        self.expanded_ids=set(); self.searching=False; self.table_mode=False
        if embedded: self.setWindowFlags(Qt.WindowType.Widget)
        self.setWindowTitle(tr("Customer Database")); self.resize(1320,780)
        layout=QVBoxLayout(self); layout.setContentsMargins(18,14,18,12); layout.setSpacing(10)
        heading=QHBoxLayout()
        title=QLabel(tr("Customer Workspace")); title.setObjectName("title"); heading.addWidget(title,1)
        self.new_customer_button=button("+ Add customer",self.add_customer); self.new_customer_button.setObjectName("primary"); heading.addWidget(self.new_customer_button)
        self.data_button=QPushButton(tr("Data tools")); data_menu=QMenu(self.data_button)
        for text,fn in [("Import database",self.import_file),("Import existing projects",self.import_projects),("Export Excel",self.export),("Excel template",self.template)]:
            data_menu.addAction(tr(text),fn)
        self.data_button.setMenu(data_menu); heading.addWidget(self.data_button)
        heading.addWidget(button("Refresh",self.refresh))
        self.guide_button=button("User Guide",lambda:open_guide(self)); heading.addWidget(self.guide_button)
        layout.addLayout(heading)
        summary=QHBoxLayout(); summary.setSpacing(8); self.metrics=[]
        for level in LEVELS:
            card=QFrame();card.setObjectName("card"); box=QVBoxLayout(card);box.setContentsMargins(12,7,12,7);box.setSpacing(1)
            caption=QLabel(tr(level));caption.setObjectName("metricLabel");box.addWidget(caption)
            value=QLabel("0");value.setObjectName("metricValue");value.setStyleSheet("font-size:22px;");box.addWidget(value)
            summary.addWidget(card,1);self.metrics.append(value)
        layout.addLayout(summary)
        toolbar=QHBoxLayout()
        self.search=QLineEdit(); self.search.setClearButtonEnabled(True); self.search.setPlaceholderText(tr("Search customers...")); toolbar.addWidget(self.search,1)
        self.view_button=QPushButton(tr("Table view"));self.view_button.setCheckable(True); self.view_button.toggled.connect(self.set_table_mode);toolbar.addWidget(self.view_button)
        self.expand_button=button("Expand all",lambda:self.tree.expandAll());toolbar.addWidget(self.expand_button)
        self.collapse_button=button("Collapse all",lambda:self.tree.collapseAll());toolbar.addWidget(self.collapse_button)
        layout.addLayout(toolbar)
        # Selection actions remain available in both views; destructive and rare actions live in a menu.
        actions=QHBoxLayout()
        self.add_child_button=button("Add child",self.add_child);self.add_child_button.setObjectName("primary");actions.addWidget(self.add_child_button)
        self.edit_button=button("Edit selected",self.edit);actions.addWidget(self.edit_button)
        self.factory_button=button("Factory Workspace",self.workspace);actions.addWidget(self.factory_button)
        self.layout_button=button("Plant Layout",self.open_layout);self.layout_button.setVisible(False);actions.addWidget(self.layout_button)
        self.more_button=QPushButton(tr("More actions"));more=QMenu(self.more_button)
        self.reclassify_button=more.addAction(tr("Correct factory / plant level"),self.reclassify)
        self.delete_action=more.addAction(tr("Delete selected"),self.delete)
        self.more_button.setMenu(more);actions.addWidget(self.more_button);actions.addStretch()
        layout.addLayout(actions)
        self.splitter=QSplitter(Qt.Orientation.Horizontal);self.splitter.setChildrenCollapsible(False);self.splitter.setHandleWidth(8)
        explorer=QFrame();explorer.setObjectName("card");el=QVBoxLayout(explorer);el.setContentsMargins(10,8,10,10);el.setSpacing(6)
        self.explorer_title=QLabel(tr("Customer Explorer"));self.explorer_title.setObjectName("section");el.addWidget(self.explorer_title)
        self.tree=QTreeWidget(); self.tree.setHeaderLabels([tr(x) for x in ("Name","Level",*CODE_FIELDS,"Location","Projects","Contact Name")])
        self.tree.setObjectName("customerTree");self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.tree.header().setStretchLastSection(False);self.tree.setIndentation(20)
        self.tree.setAlternatingRowColors(True);self.tree.setUniformRowHeights(True)
        self.tree.setStyleSheet("QTreeWidget::item {min-height:32px;padding:3px 4px;} QTreeWidget::item:selected {background:#FAE6D6;color:#292D31;}")
        for i,w in enumerate((310,135,120,115,105,105,100,100,190,85,155)):self.tree.setColumnWidth(i,w)
        el.addWidget(self.tree,1); explorer.setMinimumWidth(280);self.splitter.addWidget(explorer)
        self.detail_scroll=QScrollArea();self.detail_scroll.setWidgetResizable(True);self.detail_scroll.setMinimumWidth(430)
        self.detail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        panel=QFrame();panel.setObjectName("card"); detail=QVBoxLayout(panel);detail.setContentsMargins(16,14,16,14);detail.setSpacing(10)
        def plain(text="",name="",wrap=True):
            x=QLabel(text);x.setTextFormat(Qt.TextFormat.PlainText);x.setWordWrap(wrap)
            x.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            if name:x.setObjectName(name)
            return x
        self.detail_ref=plain("","muted");detail.addWidget(self.detail_ref)
        self.detail_name=plain("","projectName");detail.addWidget(self.detail_name)
        self.detail_level=plain("","projectCode");detail.addWidget(self.detail_level)
        self.detail_location=plain("","muted");detail.addWidget(self.detail_location)
        self.project_count=plain("","section");detail.addWidget(self.project_count)
        self.child_title=plain(tr("Direct children"),"section");detail.addWidget(self.child_title)
        self.child_table=QTableWidget(0,3);self.child_table.setHorizontalHeaderLabels([tr("Code"),tr("Name"),tr("Projects")])
        self.child_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);self.child_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.child_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);self.child_table.verticalHeader().hide()
        self.child_table.verticalHeader().setDefaultSectionSize(34);self.child_table.setAlternatingRowColors(True);self.child_table.setShowGrid(False)
        self.child_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.child_table.setColumnWidth(0,105);self.child_table.setColumnWidth(2,85);self.child_table.setMinimumHeight(135)
        detail.addWidget(self.child_table,1)
        self.child_hint=plain(tr("Double-click a row to open its details."),"muted");detail.addWidget(self.child_hint)
        self.contact_title=plain(tr("Contact information"),"section");detail.addWidget(self.contact_title)
        form=QFormLayout();self.contact_fields={}
        for key,title in (("contact","Contact Name"),("email","Email"),("phone","Phone")):
            value=plain("—");self.contact_fields[key]=value;form.addRow(tr(title),value)
        detail.addLayout(form)
        self.detail_scroll.setWidget(panel);self.splitter.addWidget(self.detail_scroll)
        self.splitter.setStretchFactor(0,2);self.splitter.setStretchFactor(1,3);self.splitter.setSizes([430,700])
        layout.addWidget(self.splitter,1)
        bottom=QHBoxLayout();self.ref_label=plain("","muted");bottom.addWidget(self.ref_label,1)
        self.status=plain("","muted");bottom.addWidget(self.status)
        if not embedded:bottom.addWidget(button("Close",self.reject))
        layout.addLayout(bottom)
        self.tree.currentItemChanged.connect(self.selection_changed)
        self.tree.itemDoubleClicked.connect(lambda *_:self.edit() if self.table_mode else None)
        self.child_table.cellDoubleClicked.connect(self.open_child)
        self.search.textChanged.connect(self.fill)
        self.set_table_mode(False)
        if autoload:self.refresh()
        else:self.selection_changed(None,None)

    def reject(self):
        if not self.embedded:super().reject()

    def warn(self,exc): QMessageBox.warning(self,"eMS",tr(str(exc)))
    def refresh(self):
        try:
            self.nodes=self.database.nodes()
            self.projects=[d for _,d in scan_projects(self.root)[0]] if self.root and Path(self.root).is_dir() else []
            self.index_records()
            self.fill()
        except Exception as exc: self.warn(exc)

    def index_records(self):
        # Build small parent chains once, rather than repeatedly searching the whole database.
        self.paths={};self.records={};self.children=defaultdict(list)
        for n in self.nodes:
            chain=self.paths.get(n["parent"],[])+[n];self.paths[n["id"]]=chain
            self.records[n["id"]]=project_record(chain,n["id"]);self.children[n["parent"]].append(n)
        direct=Counter();legacy=Counter()
        names=("Customer Name","Factory","Plant","Line")
        for project in self.projects:
            ref=str(project.get("Location Reference","")).casefold()
            if ref:
                parts=ref.split("/")
                for i in range(1,len(parts)+1):direct["/".join(parts[:i])]+=1
            else:
                code=str(project.get("Customer Code","")).casefold()
                values=tuple(str(project.get(k,"")).casefold() for k in names)
                for i in range(1,len(names)+1):legacy[(code,*values[:i])]+=1
        self.counts={}
        for n in self.nodes:
            record=self.records[n["id"]];count=direct[record["Location Reference"].casefold()]
            if n["level"]<=3:
                key=(record["Customer Code"].casefold(),*(record.get(k,"").casefold() for k in names[:n["level"]+1]))
                count+=legacy[key]
            self.counts[n["id"]]=count

    def count_projects(self,node):
        return self.counts.get(node["id"],0)

    def set_table_mode(self,active):
        self.table_mode=active
        self.view_button.setText(tr("Explorer view" if active else "Table view"))
        self.explorer_title.setText(tr("Customer table" if active else "Customer Explorer"))
        self.detail_scroll.setVisible(not active)
        self.tree.header().setSectionResizeMode(0,QHeaderView.ResizeMode.Interactive if active else QHeaderView.ResizeMode.Stretch)
        for col in range(1,self.tree.columnCount()):self.tree.setColumnHidden(col,not active)
        if active:self.tree.setColumnWidth(0,310)
        else:self.splitter.setSizes([430,700])
        for id,item in self.items.items():
            n=item.data(0,Qt.ItemDataRole.UserRole);item.setText(0,n["name"] if active else n["code"]+"  ·  "+n["name"])

    def fill(self,*_):
        previous=self.tree.currentItem(); old=previous.data(0,Qt.ItemDataRole.UserRole) if previous else None
        q=self.search.text().strip().casefold()
        if not self.searching:
            self.expanded_ids={id for id,item in self.items.items() if item.isExpanded()}
        self.searching=bool(q)
        self.tree.blockSignals(True);self.tree.setUpdatesEnabled(False)
        try:
            self.tree.clear(); items={}; shown=set(); matched=set()
            if q:
                for n in self.nodes:
                    record=self.records[n["id"]]
                    if q in " ".join(str(n[k]) for k in ("code","name","location","contact","email","phone")).casefold() or q in record["Location Reference"].casefold():
                        matched.add(n["id"]);shown.update(a["id"] for a in self.paths[n["id"]])
                for n in self.nodes:
                    if any(a["id"] in matched for a in self.paths[n["id"]]):shown.add(n["id"])
            for n in self.nodes:
                if q and n["id"] not in shown:continue
                parent=self.tree if n["parent"] is None else items.get(n["parent"])
                if parent is None:continue
                record=self.records[n["id"]]
                name=n["name"] if self.table_mode else n["code"]+"  ·  "+n["name"]
                item=QTreeWidgetItem(parent,[name,tr(LEVELS[n["level"]]),*[record.get(k,"") for k in CODE_FIELDS],n["location"],str(self.count_projects(n)),n["contact"]])
                item.setToolTip(0,n["name"]+"\n"+record["Location Reference"])
                item.setData(0,Qt.ItemDataRole.UserRole,n);item.setSizeHint(0,QSize(0,36));items[n["id"]]=item
                if n["level"]==0:
                    font=item.font(0);font.setBold(True);item.setFont(0,font)
                if n["level"] in (0,1):item.setIcon(0,nav_icon("customers" if n["level"]==0 else "projects"))
                else:item.setIcon(0,nav_icon("projects"))
                if q or n["id"] in self.expanded_ids:item.setExpanded(True)
            self.items=items
            if old and old["id"] in items:target=items[old["id"]]
            elif matched:target=next((items[n["id"]] for n in self.nodes if n["id"] in matched),None)
            else:target=self.tree.topLevelItem(0)
            if target:
                self.tree.setCurrentItem(target)
                if not q and old and old["id"] in items:
                    parent=target.parent()
                    while parent:parent.setExpanded(True);parent=parent.parent()
            totals=Counter(n["level"] for n in self.nodes)
            for i,value in enumerate(self.metrics):value.setText(str(totals[i]))
            self.status.setText(tr("{count} records shown",count=len(items)))
        finally:
            self.tree.setUpdatesEnabled(True);self.tree.blockSignals(False)
        self.selection_changed(self.tree.currentItem(),None)

    def selection_changed(self,item,_):
        n=item.data(0,Qt.ItemDataRole.UserRole) if item else None
        next_level=n["level"]+1 if n else 6
        self.add_child_button.setEnabled(next_level<6)
        self.add_child_button.setText(tr(("Add "+LEVELS[next_level].lower()) if next_level<6 else "Add child"))
        self.reclassify_button.setEnabled(bool(n and n["level"]<=1))
        self.edit_button.setEnabled(bool(n));self.delete_action.setEnabled(bool(n))
        self.layout_button.setVisible(bool(n and n["level"]==2))
        self.child_table.setRowCount(0)
        ref=self.records[n["id"]]["Location Reference"] if n else ""
        self.ref_label.setText(ref);self.detail_ref.setText(ref)
        self.detail_name.setText(n["name"] if n else tr("Select a customer site first."))
        self.detail_level.setText(tr(LEVELS[n["level"]])+"  ·  "+n["code"] if n else "")
        self.detail_location.setText(self.records[n["id"]].get("Location","") if n else "")
        self.project_count.setText(tr("Linked projects")+": "+str(self.count_projects(n)) if n else "")
        children=self.children.get(n["id"],[]) if n else []
        self.child_title.setText(tr(LEVELS[next_level])+": "+str(len(children)) if next_level<6 else tr("Direct children")+": 0")
        for i,child in enumerate(children):
            self.child_table.insertRow(i)
            for col,value in enumerate((child["code"],child["name"],str(self.count_projects(child)))):
                cell=QTableWidgetItem(value);cell.setToolTip(value);cell.setData(Qt.ItemDataRole.UserRole,child["id"]);self.child_table.setItem(i,col,cell)
        self.child_hint.setVisible(bool(children))
        for key,label in self.contact_fields.items():label.setText(n[key] or "—" if n else "—")

    def select_node(self,id):
        if id not in self.items:self.search.clear()
        if id in self.items:
            target=self.items[id];parent=target.parent()
            while parent:parent.setExpanded(True);parent=parent.parent()
            self.tree.setCurrentItem(target);self.tree.scrollToItem(target)

    def open_child(self,row,column):
        item=self.child_table.item(row,0)
        if item:self.select_node(item.data(Qt.ItemDataRole.UserRole))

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
                self.select_node(target)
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
                self.select_node(id)
            except Exception as exc: self.warn(exc)
    def open_layout(self):
        item=self.tree.currentItem()
        node=item.data(0,Qt.ItemDataRole.UserRole) if item else None
        if not node or node["level"]!=2:return
        try:
            reference=self.records[node["id"]]["Location Reference"]
            PlantLayoutDialog(self,self.database,node,reference,self.root).exec()
        except Exception as exc:self.warn(exc)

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
    def save(self,nodes,projects,layouts=()):
        path,_=QFileDialog.getSaveFileName(self,tr("Export Excel"),"Customer_Master.xlsx","Excel (*.xlsx)")
        if path:
            try: export_workbook(path,nodes,projects,layouts)
            except Exception as exc: self.warn(exc)
    def export(self):
        try:
            with self.database.connection() as c:
                nodes=[dict(r) for r in c.execute("SELECT * FROM master_nodes ORDER BY level,code_key,id")]
                layouts=[dict(r) for r in c.execute("SELECT * FROM plant_layouts ORDER BY plant_id,is_current DESC,id DESC")]
            projects=[d for _,d in scan_projects(self.root)[0]] if self.root and Path(self.root).is_dir() else []
            self.save(nodes,projects,layouts)
        except Exception as exc:self.warn(exc)
    def template(self): self.save([],[])

