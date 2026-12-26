"""Customer master database and reusable project wizard picker."""
from pathlib import Path
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,
    QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QFormLayout,QFileDialog,QMessageBox)
from PySide6.QtCore import Qt
from i18n import tr
from customer_core import CustomerDatabase,FIELDS,import_records,export_csv
from project_core import scan_projects

def button(text,fn):
    b=QPushButton(tr(text)); b.clicked.connect(fn); return b

class CustomerEdit(QDialog):
    def __init__(self,parent,record=None):
        super().__init__(parent); self.setWindowTitle(tr("Customer details")); self.resize(520,380); self.fields={}
        layout=QVBoxLayout(self); form=QFormLayout()
        for k in FIELDS:
            item=QLineEdit((record or {}).get(k,"")); self.fields[k]=item
            form.addRow(tr(k)+(" *" if k in FIELDS[:2] else ""),item)
        layout.addLayout(form); row=QHBoxLayout(); row.addStretch()
        row.addWidget(button("Cancel",self.reject)); row.addWidget(button("Save",self.accept)); layout.addLayout(row)
    def record(self): return {k:v.text().strip() for k,v in self.fields.items()}

class CustomerDialog(QDialog):
    def __init__(self,parent,root=None,picker=False,database=None):
        super().__init__(parent); self.database=database or CustomerDatabase(); self.root=root; self.picker=picker; self.selected_record=None
        self.setWindowTitle(tr("Customer Database")); self.resize(1120,650)
        layout=QVBoxLayout(self); title=QLabel(tr("Customer Database")); title.setObjectName("title"); layout.addWidget(title)
        help=QLabel(tr("One customer code can have multiple factories, plants and lines. Changes here do not modify existing projects.")); help.setWordWrap(True); layout.addWidget(help)
        self.search=QLineEdit(); self.search.setPlaceholderText(tr("Search customers...")); layout.addWidget(self.search)
        tools=QHBoxLayout()
        for text,fn in [("Add customer / site",self.add),("Edit selected",self.edit),("Delete selected",self.delete),("Import database",self.import_file),("Import existing projects",self.import_projects),("Export CSV",self.export),("CSV template",self.template)]:
            tools.addWidget(button(text,fn))
        layout.addLayout(tools)
        self.table=QTableWidget(0,len(FIELDS)); self.table.setHorizontalHeaderLabels([tr(k) for k in FIELDS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True); layout.addWidget(self.table,1)
        self.status=QLabel(); layout.addWidget(self.status)
        row=QHBoxLayout(); row.addStretch()
        if picker: row.addWidget(button("Use selected customer",self.choose))
        row.addWidget(button("Close",self.reject)); layout.addLayout(row)
        self.table.cellDoubleClicked.connect(lambda *_:self.choose() if picker else self.edit())
        self.search.textChanged.connect(self.refresh)
        self.refresh()

    def warn(self,exc): QMessageBox.warning(self,"eMS",tr(str(exc)))
    def refresh(self):
        try:
            rows=self.database.records(); query=self.search.text().casefold()
            self.table.setRowCount(0)
            for id,record in rows:
                if query not in " ".join(record.values()).casefold(): continue
                i=self.table.rowCount(); self.table.insertRow(i)
                for j,k in enumerate(FIELDS):
                    item=QTableWidgetItem(record[k]); item.setData(Qt.ItemDataRole.UserRole,(id,record)); self.table.setItem(i,j,item)
            self.status.setText(tr("{count} customer sites | {customers} customers",count=len(rows),customers=len({r["Customer Code"] for _,r in rows})))
            if self.table.rowCount(): self.table.selectRow(0)
        except Exception as exc: self.warn(exc)
    def selection(self):
        item=self.table.item(self.table.currentRow(),0)
        if item is None:
            QMessageBox.information(self,"eMS",tr("Select a customer site first.")); return None
        return item.data(Qt.ItemDataRole.UserRole)
    def choose(self):
        selected=self.selection()
        if selected: self.selected_record=selected[1]; self.accept()
    def add(self):
        dialog=CustomerEdit(self)
        if dialog.exec(): self.merge([dialog.record()])
    def edit(self):
        selected=self.selection()
        if not selected: return
        id,record=selected; dialog=CustomerEdit(self,record)
        if dialog.exec():
            try: self.database.edit(id,dialog.record(),record); self.refresh()
            except Exception as exc: self.warn(exc)
    def delete(self):
        selected=self.selection()
        if selected and QMessageBox.question(self,"eMS",tr("Remove this customer site from the database only? Project folders will not be deleted."))==QMessageBox.StandardButton.Yes:
            try: self.database.delete(*selected); self.refresh()
            except Exception as exc: self.warn(exc)
    def merge(self,records):
        try:
            added,skipped=self.database.add_many(records); self.refresh()
            QMessageBox.information(self,"eMS",tr("Imported {added} new records; skipped {skipped} identical records.",added=added,skipped=skipped))
        except Exception as exc: self.warn(exc)
    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self,tr("Import database"),"","Customer files (*.xlsx *.csv *.db *.sqlite *.sqlite3)")
        if path:
            try: self.merge(import_records(path))
            except Exception as exc: self.warn(exc)
    def import_projects(self):
        path=QFileDialog.getExistingDirectory(self,tr("Select project storage"),str(self.root or Path.home()))
        if path:
            try:
                projects,warnings=scan_projects(path)
                if warnings: QMessageBox.warning(self,"eMS","\n".join(warnings))
                self.merge([data for _,data in projects])
            except Exception as exc: self.warn(exc)
    def save_csv(self,records):
        path,_=QFileDialog.getSaveFileName(self,tr("Export CSV"),"Customers.csv","CSV (*.csv)")
        if path:
            try: export_csv(path,records)
            except Exception as exc: self.warn(exc)
    def export(self):
        try: self.save_csv([r for _,r in self.database.records()])
        except Exception as exc: self.warn(exc)
    def template(self): self.save_csv([])
