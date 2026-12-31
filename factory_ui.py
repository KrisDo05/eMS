"""Scoped parent/child workspace: inline editing and bulk paste."""
from theme import themed_style, themed_color

from pathlib import Path
import csv,io
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTreeWidget,QTreeWidgetItem,
    QTableWidget,QTableWidgetItem,QHeaderView,QSplitter,QMessageBox,QFileDialog,QApplication)
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence,QShortcut
from customer_master import LEVELS,CODE_FIELDS,NAME_FIELDS,ancestry,fields
from factory_core import KEYS,save_children,export_factory,import_factory,factory_path
from guide_ui import open_guide
from i18n import tr

def button(text,fn):
    b=QPushButton(tr(text)); b.clicked.connect(fn); return b

class FactoryWorkspace(QDialog):
    def __init__(self,parent,db,selected=None):
        super().__init__(parent); self.db=db; self.parent_node=None; self.baseline=[]; self.ids=[]; self.loading=False
        self.setWindowTitle(tr("Factory Workspace")); self.resize(1180,710)
        layout=QVBoxLayout(self)
        h=QLabel(tr("Factory Workspace")); h.setObjectName("title"); layout.addWidget(h)
        info=QLabel(tr("Choose a parent on the left. Edit its direct children on the right. Paste multiple rows from Excel, then save the batch.")); info.setWordWrap(True); layout.addWidget(info)
        split=QSplitter(); self.tree=QTreeWidget(); self.tree.setHeaderLabels([tr("Customer / Factory hierarchy")]); self.tree.setMinimumWidth(260)
        split.addWidget(self.tree)
        from PySide6.QtWidgets import QWidget
        panel=QWidget(); right=QVBoxLayout(panel); self.context=QLabel(); self.context.setWordWrap(True); right.addWidget(self.context)
        self.level_info=QLabel(); self.level_info.setWordWrap(True); self.level_info.setStyleSheet(themed_style("font-weight:600;color:#A64B0A;")); right.addWidget(self.level_info)
        self.table=QTableWidget(0,len(KEYS)); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        for i,w in enumerate((150,245,135,150,180,135)): self.table.setColumnWidth(i,w)
        self.table.horizontalHeader().setMinimumSectionSize(100)
        right.addWidget(self.table,1)
        tools=QHBoxLayout(); self.add_button=button("Add row",self.add_row); tools.addWidget(self.add_button)
        self.paste_button=button("Paste Excel",self.paste); tools.addWidget(self.paste_button)
        self.remove_button=button("Remove new row",self.remove_new); tools.addWidget(self.remove_button)
        tools.addStretch(); self.save_button=button("Save all changes",self.save); tools.addWidget(self.save_button); right.addLayout(tools)
        split.addWidget(panel); split.setSizes([320,860]); layout.addWidget(split,1)
        row=QHBoxLayout(); self.export_button=button("Export factory Excel",lambda:self.export(False)); row.addWidget(self.export_button)
        self.template_button=button("Factory Excel template",lambda:self.export(True)); row.addWidget(self.template_button)
        self.import_button=button("Import factory Excel",self.import_file); row.addWidget(self.import_button)
        row.addWidget(button("User Guide",lambda:open_guide(self))); row.addStretch(); row.addWidget(button("Close",self.reject)); layout.addLayout(row)
        self.tree.currentItemChanged.connect(self.switch)
        self.table.itemChanged.connect(self.changed)
        self.shortcut=QShortcut(QKeySequence(QKeySequence.StandardKey.Paste),self.table); self.shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut); self.shortcut.activated.connect(self.paste)
        self.reload(selected)

    def reload(self,id=None):
        self.nodes=self.db.nodes(); self.loading=True; self.tree.clear(); self.items={}
        for n in self.nodes:
            if n["level"]==5: continue
            par=self.tree if n["parent"] is None else self.items[n["parent"]]
            item=QTreeWidgetItem(par,[n["code"]+" - "+n["name"]]); item.setData(0,Qt.ItemDataRole.UserRole,n)
            self.items[n["id"]]=item
        self.tree.expandAll()
        station=next((n for n in self.nodes if n["id"]==id and n["level"]==5),None)
        if station: id=station["parent"]
        if id not in self.items: id=next((n["id"] for n in self.nodes if n["level"]==1),next(iter(self.items),None))
        item=self.items.get(id)
        if item: self.tree.setCurrentItem(item)
        self.loading=False; self.load(item.data(0,Qt.ItemDataRole.UserRole) if item else None)

    def load(self,n):
        self.loading=True; self.parent_node=n
        self.baseline=[x for x in self.nodes if n and x["parent"]==n["id"]]
        self.ids=[]; self.table.setRowCount(0)
        level=n["level"]+1 if n else 0
        self.table.setHorizontalHeaderLabels([tr(CODE_FIELDS[level])+" *",tr(NAME_FIELDS[level])+" *",tr("Location"),tr("Contact Name"),tr("Email"),tr("Phone")])
        for rec in self.baseline: self.append(rec)
        if n: self.append({})
        self.context.setText(" / ".join(a["code"]+" - "+a["name"] for a in ancestry(self.nodes,n["id"])) if n else tr("Select a customer site first."))
        self.level_info.setText(tr("Now entering: {level}. Code and name are required.",level=tr(LEVELS[level])) if n else "")
        self.add_button.setText(tr("Add "+LEVELS[level].lower()) if n else tr("Add row"))
        self.loading=False
        for b in (self.add_button,self.paste_button,self.remove_button,self.save_button): b.setEnabled(n is not None)
        for b in (self.export_button,self.template_button,self.import_button): b.setEnabled(n is not None and n["level"]>=1)

    def append(self,rec):
        i=self.table.rowCount(); self.table.insertRow(i); self.ids.append(rec.get("id"))
        for j,k in enumerate(KEYS): self.table.setItem(i,j,QTableWidgetItem(rec.get(k,"")))
    def add_row(self):
        if not self.parent_node: return
        self.loading=True; self.append({}); self.loading=False
        self.table.setCurrentCell(self.table.rowCount()-1,0)
    def changed(self,item):
        if self.loading or not self.parent_node: return
        last=self.table.rowCount()-1
        if item.row()==last and any(self.table.item(last,j).text().strip() for j in range(len(KEYS))):
            self.loading=True; self.append({}); self.loading=False
    def rows(self):
        return [(self.ids[i],{k:self.table.item(i,j).text().strip() if self.table.item(i,j) else "" for j,k in enumerate(KEYS)}) for i in range(self.table.rowCount())]
    def dirty(self):
        expected={n["id"]:tuple(n[k] for k in KEYS) for n in self.baseline}
        return any((id is None and any(r.values())) or (id is not None and tuple(r[k] for k in KEYS)!=expected.get(id)) for id,r in self.rows())
    def confirm_discard(self):
        return not self.dirty() or QMessageBox.question(self,"eMS",tr("Discard unsaved workspace changes?"))==QMessageBox.StandardButton.Yes
    def switch(self,item,prev):
        if self.loading: return
        if not self.confirm_discard():
            self.loading=True; self.tree.setCurrentItem(prev); self.loading=False; return
        self.load(item.data(0,Qt.ItemDataRole.UserRole) if item else None)
    def reject(self):
        if self.confirm_discard(): super().reject()
    def remove_new(self):
        i=self.table.currentRow()
        if i<0: return
        if self.ids[i] is not None: QMessageBox.information(self,"eMS",tr("Existing records cannot be removed from the workspace. Use Delete selected in Customer Database.")); return
        self.table.removeRow(i); self.ids.pop(i)
        if not self.ids or self.ids[-1] is not None or any(self.table.item(self.table.rowCount()-1,j).text().strip() for j in range(len(KEYS))): self.add_row()
    def paste(self):
        try: self.paste_text(QApplication.clipboard().text())
        except Exception as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))
    def paste_text(self,text):
        if not text.strip() or not self.parent_node: return
        rows=list(csv.reader(io.StringIO(text),delimiter="\t"))
        r=max(0,self.table.currentRow()); col=max(0,self.table.currentColumn())
        if any(len(row)+col>len(KEYS) for row in rows): raise ValueError("Paste columns exceed the workspace table.")
        self.loading=True
        try:
            while self.table.rowCount()<r+len(rows): self.append({})
            for i,row in enumerate(rows):
                for j,v in enumerate(row): self.table.item(r+i,col+j).setText(v)
            if any(self.table.item(self.table.rowCount()-1,j).text().strip() for j in range(len(KEYS))): self.append({})
        finally: self.loading=False
    def save(self):
        if not self.parent_node: return
        try:
            rows=self.rows()
            for i,(id,rec) in enumerate(rows):
                if id is None and not any(rec.values()): continue
                if not rec["code"] or not rec["name"]:
                    self.table.setCurrentCell(i,0 if not rec["code"] else 1)
                    QMessageBox.warning(self,"eMS",tr("Row {row}: code and name are required.",row=i+1)); return
                try: fields(*(rec[k] for k in KEYS))
                except ValueError as exc:
                    self.table.setCurrentCell(i,0); QMessageBox.warning(self,"eMS",tr("Row {row}: {error}",row=i+1,error=tr(str(exc)))); return
            parent=self.parent_node; prev={n["id"] for n in self.baseline}
            a,u=save_children(self.db,parent,self.baseline,rows)
            chosen=parent["id"]
            if parent["level"]==0 and a==1:
                new=next((n for n in self.db.nodes() if n["parent"]==chosen and n["id"] not in prev),None)
                if new: chosen=new["id"]
            self.reload(chosen)
            QMessageBox.information(self,"eMS",tr("Saved {added} new and {updated} changed records.",added=a,updated=u))
        except Exception as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))
    def current_factory(self):
        return factory_path(self.nodes,self.parent_node["id"])[1]
    def export(self,template):
        if self.dirty(): QMessageBox.information(self,"eMS",tr("Save or discard workspace changes before using Excel.")); return
        try:
            f=self.current_factory(); p,_=QFileDialog.getSaveFileName(self,tr("Export factory Excel"),f["code"]+"_Factory_Database.xlsx","Excel (*.xlsx)")
            if p: export_factory(p,self.db.nodes(),f["id"],template)
        except Exception as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))
    def import_file(self):
        if self.dirty(): QMessageBox.information(self,"eMS",tr("Save or discard workspace changes before using Excel.")); return
        try:
            f=self.current_factory(); p,_=QFileDialog.getOpenFileName(self,tr("Import factory Excel"),"","Excel (*.xlsx)")
            if p:
                a,s=import_factory(self.db,p,f["id"]); self.reload(self.parent_node["id"])
                QMessageBox.information(self,"eMS",tr("Imported {added} new records; skipped {skipped} identical records.",added=a,skipped=s))
        except Exception as exc: QMessageBox.warning(self,"eMS",tr(str(exc)))


