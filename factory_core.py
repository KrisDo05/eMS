"""Scoped workspaces and factory-specific Excel interchange (same master DB)."""
from pathlib import Path
import sqlite3
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table,TableStyleInfo
from customer_master import MasterDB,LEVELS,CODE_FIELDS,NAME_FIELDS,fields,ancestry,sheet_rows

KEYS=("code","name","location","contact","email","phone")
FACTORY_SHEETS=("Plants","Lines","Cells","Stations")
INFO_HEADERS=("Customer Code","Customer Name","Factory Code","Factory Name","Location")
CONTACT_HEADERS=("Relative Reference","Contact Name","Email","Phone")

def save_children(db,parent,baseline,rows):
    """Atomic add/edit; omitted or blank existing records cannot delete data."""
    rows=list(rows); expected={n["id"]:n for n in baseline}
    prepared=[]; seen=set()
    for id,record in rows:
        vals=tuple(str(record.get(k,"")).strip() for k in KEYS)
        if id is None and not any(vals): continue
        if id is not None and id not in expected: raise ValueError("Master record changed. Refresh first.")
        vals=fields(*vals)
        if vals[0].casefold() in seen: raise ValueError("Code already exists under this parent with different data.")
        seen.add(vals[0].casefold()); prepared.append((id,vals))
    if set(expected)!={id for id,_ in prepared if id is not None}:
        raise ValueError("Existing records cannot be removed from the workspace. Use Delete selected in Customer Database.")
    added=updated=0
    with db.connection() as c:
        current=c.execute("SELECT * FROM master_nodes WHERE id=?",(parent["id"],)).fetchone()
        if current is None or dict(current)!=parent or parent["level"]>=5:
            raise ValueError("Master record changed. Refresh first.")
        children={r["id"]:dict(r) for r in c.execute("SELECT * FROM master_nodes WHERE parent=?",(parent["id"],))}
        if children!=expected: raise ValueError("Master record changed. Refresh first.")
        for id,vals in prepared:
            if id is None:
                db._insert(c,parent["id"],parent["level"]+1,vals); added+=1
            elif vals!=tuple(expected[id][k] for k in KEYS):
                try:
                    c.execute("UPDATE master_nodes SET code=?,code_key=?,name=?,location=?,contact=?,email=?,phone=? WHERE id=?",(vals[0],vals[0].casefold(),*vals[1:],id))
                except sqlite3.IntegrityError: raise ValueError("Code already exists under this parent with different data.")
                updated+=1
    return added,updated

def factory_path(nodes,id):
    path=ancestry(nodes,id)
    if len(path)<2: raise ValueError("Select a factory first.")
    return path[0],path[1]

def _headers(level):
    return (*CODE_FIELDS[2:level+1],NAME_FIELDS[level],"Location")

def export_factory(path,nodes,factory_id,template=False):
    customer,factory=factory_path(nodes,factory_id)
    wb=Workbook(); wb.remove(wb.active)
    def sheet(name,headers,rows,editable=True):
        ws=wb.create_sheet(name); ws.append(headers)
        for row in rows:
            ws.append(tuple(str(x) if x is not None else "" for x in row))
            for cell in ws[ws.max_row]: cell.data_type="s"
        if editable and ws.max_row==1: ws.append([""]*len(headers))
        ws.freeze_panes="A2"; ws.sheet_view.showGridLines=False
        for i,h in enumerate(headers,1): ws.column_dimensions[get_column_letter(i)].width=max(22,min(42,len(h)+10))
        for cell in ws[1]: cell.font=Font(color="FFFFFF",bold=True); cell.fill=PatternFill("solid",fgColor="16324F")
        if editable:
            tbl=Table(displayName="T_"+name,ref=f"A1:{get_column_letter(len(headers))}{ws.max_row}")
            tbl.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True)
            ws.add_table(tbl)
    sheet("Factory_Info",INFO_HEADERS,[(customer["code"],customer["name"],factory["code"],factory["name"],factory["location"])],False)
    scoped=[(n,ancestry(nodes,n["id"])) for n in nodes if n["level"]>=1]
    scoped=[(n,p) for n,p in scoped if p[1]["id"]==factory["id"]]
    for level,name in enumerate(FACTORY_SHEETS,2):
        rows=[(*[a["code"] for a in p[2:]],n["name"],n["location"]) for n,p in scoped if n["level"]==level] if not template else []
        sheet(name,_headers(level),rows)
    contacts=[("/".join(a["code"] for a in p[2:]) or ".",n["contact"],n["email"],n["phone"]) for n,p in scoped if any(n[k] for k in KEYS[3:])] if not template else []
    sheet("Contacts",CONTACT_HEADERS,contacts)
    try:
        with Path(path).open("xb") as f: wb.save(f)
    finally: wb.close()

def import_factory(db,path,factory_id=None):
    """Import additions only, bound to one existing factory. Whole batch rolls back."""
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        if not all(name in wb.sheetnames for name in ("Factory_Info",*FACTORY_SHEETS,"Contacts")):
            raise ValueError("Invalid factory workbook. Use Factory Excel template.")
        info=sheet_rows(wb["Factory_Info"],INFO_HEADERS)
        if len(info)!=1: raise ValueError("Factory_Info must contain exactly one factory.")
        sheets=[sheet_rows(wb[name],_headers(level)) for level,name in enumerate(FACTORY_SHEETS,2)]
        contacts={}
        for ref,name,email,phone in sheet_rows(wb["Contacts"],CONTACT_HEADERS):
            key=tuple(ref.upper().split("/")) if ref!="." else ()
            if key in contacts: raise ValueError("Only one main contact per master record is supported.")
            contacts[key]=(name,email,phone)
    finally: wb.close()
    customer_code,customer_name,code,name,location=info[0]
    added=skipped=0
    with db.connection() as c:
        target=db._find_path(c,(customer_code,code))
        if factory_id is not None and target!=factory_id: raise ValueError("Workbook belongs to a different factory.")
        factory=c.execute("SELECT * FROM master_nodes WHERE id=?",(target,)).fetchone()
        customer=c.execute("SELECT * FROM master_nodes WHERE id=?",(factory["parent"],)).fetchone()
        if factory["level"]!=1 or customer["name"].casefold()!=customer_name.casefold() or factory["name"].casefold()!=name.casefold() or factory["location"].casefold()!=location.casefold():
            raise ValueError("Factory_Info differs from the existing factory. Review before importing.")
        prefix=(customer["code"],factory["code"])
        for level,rows in enumerate(sheets,2):
            for row in rows:
                rel=row[:level-1]; parent=db._find_path(c,(*prefix,*rel[:-1]))
                vals=fields(rel[-1],row[level-1],row[level])
                existing=c.execute("SELECT * FROM master_nodes WHERE parent=? AND code_key=?",(parent,vals[0].casefold())).fetchone()
                if existing:
                    if existing["name"].casefold()!=vals[1].casefold() or existing["location"].casefold()!=vals[2].casefold():
                        raise ValueError("Code already exists under this parent with different data.")
                    skipped+=1
                else:
                    db._insert(c,parent,level,vals); added+=1
        for ref,values in contacts.items():
            id=db._find_path(c,(*prefix,*ref))
            existing=c.execute("SELECT * FROM master_nodes WHERE id=?",(id,)).fetchone()
            values=fields(existing["code"],existing["name"],existing["location"],*values)[3:]
            current=tuple(existing[k] for k in KEYS[3:])
            if any(current) and current!=values: raise ValueError("Code already exists under this parent with different data.")
            if any(values) and not any(current):
                c.execute("UPDATE master_nodes SET contact=?,email=?,phone=? WHERE id=?",(*values,id))
    return added,skipped
