"""Hierarchical customer master. Original v2.2 database remains untouched."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3, re, unicodedata
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from customer_core import database_path as legacy_path, import_records, clean
from plant_layout import ensure_layout_schema, insert_reference, LAYOUT_SHEET, LAYOUT_HEADERS

LEVELS=("Customer","Factory","Plant","Line","Cell","Station")
SHEETS=("01_Customers","02_Factories","03_Plants","04_Lines","05_Cells","06_Stations")
CODE_FIELDS=tuple(s+" Code" for s in LEVELS)
NAME_FIELDS=tuple(s+" Name" for s in LEVELS)
CONTACTS="07_Contacts"
PROJECTS="08_Projects"

def database_path():
    return legacy_path().with_name(".ems-customer-master.sqlite3")

def text(value):
    s=str(value if value is not None else "").strip()
    if len(s)>250 or any(ord(x)<32 for x in s):
        raise ValueError("Master fields must be single-line text of up to 250 characters.")
    return s

def fields(code,name,location="",contact="",email="",phone=""):
    vals=tuple(text(x) for x in (code,name,location,contact,email,phone))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}",vals[0]) or vals[0].endswith(".") or not vals[1]:
        raise ValueError("Enter a valid master code and name.")
    return (vals[0].upper(),*vals[1:])

def slug(value):
    s=unicodedata.normalize("NFKD",value).encode("ascii","ignore").decode()
    s=re.sub(r"[^A-Za-z0-9_.-]+","_",s).strip("._-")[:64].upper()
    return s or "UNSPECIFIED"

class MasterDB:
    def __init__(self,path=None,old=None):
        self.path=Path(path) if path is not None else database_path()
        self.old=Path(old) if old is not None else (legacy_path() if path is None else self.path.with_name("legacy.sqlite3"))

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        c=sqlite3.connect(self.path,timeout=10)
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            c.execute("""CREATE TABLE IF NOT EXISTS master_nodes(
              id INTEGER PRIMARY KEY AUTOINCREMENT,parent INTEGER REFERENCES master_nodes(id) ON DELETE RESTRICT,
              level INTEGER NOT NULL CHECK(level BETWEEN 0 AND 5),code TEXT NOT NULL,code_key TEXT NOT NULL,
              name TEXT NOT NULL,location TEXT NOT NULL,contact TEXT NOT NULL,email TEXT NOT NULL,phone TEXT NOT NULL,
              CHECK((level=0 AND parent IS NULL) OR (level>0 AND parent IS NOT NULL)))""")
            c.execute("CREATE UNIQUE INDEX IF NOT EXISTS master_sibling ON master_nodes(COALESCE(parent,0),code_key)")
            c.execute("CREATE TABLE IF NOT EXISTS master_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            ensure_layout_schema(c)
            c.commit()
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("SELECT 1 FROM master_settings WHERE key='legacy_migrated'").fetchone():
                if self.old.is_file() and self.old.resolve()!=self.path.resolve():
                    self._merge_legacy(c,import_records(self.old))
                c.execute("INSERT INTO master_settings VALUES('legacy_migrated','1')")
            yield c
            c.commit()
        except BaseException:
            c.rollback(); raise
        finally: c.close()

    def nodes(self):
        with self.connection() as c:
            return [dict(r) for r in c.execute("SELECT * FROM master_nodes ORDER BY level,code_key,id")]

    @staticmethod
    def _insert(c,parent,level,vals,merge=False):
        if not 0<=level<len(LEVELS): raise ValueError("Invalid hierarchy level.")
        if level==0:
            if parent is not None: raise ValueError("Customer must be a root.")
        else:
            p=c.execute("SELECT level FROM master_nodes WHERE id=?",(parent,)).fetchone()
            if p is None or p[0]!=level-1: raise ValueError("Select the correct parent level.")
        code,name,location,contact,email,phone=vals
        found=c.execute("SELECT * FROM master_nodes WHERE parent IS ? AND code_key=?",(parent,code.casefold())).fetchone()
        if found:
            if merge and all(found[k].casefold()==v.casefold() for k,v in zip(("code","name","location","contact","email","phone"),vals)):
                return found["id"],False
            raise ValueError("Code already exists under this parent with different data.")
        result=c.execute("INSERT INTO master_nodes(parent,level,code,code_key,name,location,contact,email,phone) VALUES (?,?,?,?,?,?,?,?,?)",(parent,level,code,code.casefold(),name,location,contact,email,phone))
        return result.lastrowid,True

    def add(self,parent,level,code,name,location="",contact="",email="",phone=""):
        with self.connection() as c: return self._insert(c,parent,level,fields(code,name,location,contact,email,phone))[0]

    def edit(self,id,expected,code,name,location="",contact="",email="",phone=""):
        vals=fields(code,name,location,contact,email,phone)
        with self.connection() as c:
            old=c.execute("SELECT * FROM master_nodes WHERE id=?",(id,)).fetchone()
            if old is None or dict(old)!=expected: raise ValueError("Master record changed. Refresh first.")
            try:
                c.execute("UPDATE master_nodes SET code=?,code_key=?,name=?,location=?,contact=?,email=?,phone=? WHERE id=?",(vals[0],vals[0].casefold(),*vals[1:],id))
            except sqlite3.IntegrityError: raise ValueError("Code already exists under this parent with different data.")

    def delete(self,id,expected):
        with self.connection() as c:
            old=c.execute("SELECT * FROM master_nodes WHERE id=?",(id,)).fetchone()
            if old is None or dict(old)!=expected: raise ValueError("Master record changed. Refresh first.")
            if c.execute("SELECT 1 FROM master_nodes WHERE parent=?",(id,)).fetchone():
                raise ValueError("Remove child records first. Existing projects are never deleted.")
            if c.execute("SELECT 1 FROM plant_layouts WHERE plant_id=?",(id,)).fetchone():
                raise ValueError("Remove Plant layout links first. Original files will not be deleted.")
            c.execute("DELETE FROM master_nodes WHERE id=?",(id,))

    @staticmethod
    def _legacy_node(c,parent,level,code,name,location=""):
        # Legacy had free-text names: reuse same name, suffix deterministic collisions.
        if level:
            for r in c.execute("SELECT * FROM master_nodes WHERE parent IS ? AND level=?",(parent,level)):
                if r["name"].casefold()==name.casefold(): return r["id"],False
        base=code; n=1
        while True:
            r=c.execute("SELECT * FROM master_nodes WHERE parent IS ? AND code_key=?",(parent,code.casefold())).fetchone()
            if r is None: return MasterDB._insert(c,parent,level,fields(code,name,location))
            if r["name"].casefold()==name.casefold(): return r["id"],False
            if level==0: raise ValueError("Customer code already belongs to a different customer name.")
            n+=1; code=f"{base}_{n}"

    def _merge_legacy(self,c,records):
        added=skipped=0
        for record in records:
            code,name,factory,plant,line,location=clean(record)
            values=[name,factory,plant,line]
            last=max(i for i,v in enumerate(values) if v)
            parent=None
            for level in range(last+1):
                label=values[level] or "(Unspecified)"
                # Legacy location belongs to the original record; keep it at deepest existing level.
                loc=location if level==last else ""
                parent,new=self._legacy_node(c,parent,level,code if level==0 else slug(label),label,loc)
                if new: added+=1
                else:
                    skipped+=1
                    existing=c.execute("SELECT location FROM master_nodes WHERE id=?",(parent,)).fetchone()[0]
                    if loc and not existing: c.execute("UPDATE master_nodes SET location=? WHERE id=?",(loc,parent))
                    elif loc and existing.casefold()!=loc.casefold():
                        # Preserve alternate exact legacy data in the source DB and migration notes.
                        c.execute("CREATE TABLE IF NOT EXISTS legacy_location_notes(id INTEGER PRIMARY KEY,node INTEGER REFERENCES master_nodes(id) ON DELETE CASCADE,location TEXT NOT NULL, UNIQUE(node,location))")
                        c.execute("INSERT OR IGNORE INTO legacy_location_notes(node,location) VALUES(?,?)",(parent,loc))
        return added,skipped

    def import_legacy(self,records):
        with self.connection() as c: return self._merge_legacy(c,records)

    def import_workbook(self,path):
        sheets,contacts,layouts=read_workbook(path,include_layouts=True)
        added=skipped=0
        with self.connection() as c:
            for level, rows in enumerate(sheets):
                for row in rows:
                    parent=self._find_path(c,row[:level]) if level else None
                    vals=fields(row[level],row[level+1],row[level+2])
                    ref=tuple(x.upper() for x in row[:level+1])
                    info=contacts.pop(ref,("","",""))
                    existing=c.execute("SELECT * FROM master_nodes WHERE parent IS ? AND code_key=?",(parent,vals[0].casefold())).fetchone()
                    if existing:
                        compare=(*vals[:3],*info)
                        # If contact sheet omits an existing contact, do not erase it.
                        if all(existing[k].casefold()==v.casefold() for k,v in zip(("code","name","location"),compare[:3])) and (not any(info) or tuple(existing[k] for k in ("contact","email","phone"))==info):
                            skipped+=1; continue
                        raise ValueError("Code already exists under this parent with different data.")
                    _,new=self._insert(c,parent,level,(*vals[:3],*info)); added+=int(new)
            if contacts: raise ValueError("Contact refers to a master record not included in the workbook.")
            for ref,name,revision,kind,link,current in layouts:
                codes=ref.split("/")
                if len(codes)!=3 or not all(codes):
                    raise ValueError("Layout reference must be a Customer/Factory/Plant code.")
                if current.casefold() not in ("yes","no","true","false","1","0",""):
                    raise ValueError("Invalid current layout flag.")
                found=self._find_path(c,codes)
                _,new=insert_reference(c,found,name,revision,kind,link,current.casefold() in ("yes","true","1"),merge=True)
                added+=int(new);skipped+=int(not new)
        return added,skipped

    @staticmethod
    def _find_path(c,codes):
        parent=None
        for code in codes:
            row=c.execute("SELECT id FROM master_nodes WHERE parent IS ? AND code_key=?",(parent,code.casefold())).fetchone()
            if row is None: raise ValueError("Parent code not found in customer master.")
            parent=row[0]
        return parent

def ancestry(nodes,id):
    lookup={n["id"]:n for n in nodes}; result=[]
    while id is not None:
        n=lookup[id]; result.append(n); id=n["parent"]
    return list(reversed(result))

def project_record(nodes,id):
    path=ancestry(nodes,id); out={}
    location=""
    for n in path:
        level=n["level"]; name=LEVELS[level]
        out[name+" Code"]=n["code"]
        out[name+" Name"]=n["name"]
        if level>0: out[name]=n["name"]
        if n["location"]: location=n["location"]
    out["Customer Master Code"]=path[0]["code"]
    out["Location"]=location
    out["Location Reference"]="/".join(n["code"] for n in path)
    return out

def sheet_rows(ws,headers):
    rows=iter(ws.iter_rows(values_only=True)); first=next(rows,None)
    if first is None or tuple(text(v) for v in first[:len(headers)])!=tuple(headers):
        raise ValueError("Invalid master workbook headers. Use the exported template.")
    result=[]
    for raw in rows:
        vals=tuple(text(v) for v in raw[:len(headers)])
        vals+=("",)*(len(headers)-len(vals))
        if any(vals): result.append(vals)
    return result

def read_workbook(path,include_layouts=False):
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        if not all(s in wb.sheetnames for s in SHEETS): raise ValueError("Invalid master workbook headers. Use the exported template.")
        sheets=[sheet_rows(wb[s],(*CODE_FIELDS[:i+1],NAME_FIELDS[i],"Location")) for i,s in enumerate(SHEETS)]
        contacts={}
        if CONTACTS in wb.sheetnames:
            for row in sheet_rows(wb[CONTACTS],("Location Reference","Contact Name","Email","Phone")):
                key=tuple(row[0].upper().split("/"))
                if key in contacts: raise ValueError("Only one main contact per master record is supported.")
                contacts[key]=row[1:]
        if include_layouts:
            layouts=[]
            if LAYOUT_SHEET in wb.sheetnames:
                rows=iter(wb[LAYOUT_SHEET].iter_rows(values_only=True))
                first=next(rows,None)
                if first is None or tuple(text(v) for v in first[:len(LAYOUT_HEADERS)])!=LAYOUT_HEADERS:
                    raise ValueError("Invalid Plant Layout workbook headers.")
                for raw in rows:
                    vals=tuple(str(v if v is not None else "").strip() for v in raw[:6])
                    vals+=("",)*(6-len(vals))
                    if any(vals):layouts.append(vals)
            return sheets,contacts,layouts
        return sheets,contacts
    finally: wb.close()

def export_workbook(path,nodes=(),projects=(),layouts=None):
    wb=Workbook(); wb.remove(wb.active)
    def sheet(name,headers,data):
        ws=wb.create_sheet(name); ws.append(headers)
        for row in data:
            ws.append(tuple(str(x) if x is not None else "" for x in row))
            for cell in ws[ws.max_row]: cell.data_type="s"
        for cell in ws[1]:
            cell.font=Font(color="FFFFFF",bold=True); cell.fill=PatternFill("solid",fgColor="16324F")
        ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
        ws.sheet_view.showGridLines=False
        for i,h in enumerate(headers,1): ws.column_dimensions[get_column_letter(i)].width=max(20,min(38,len(h)+8))
    for i,s in enumerate(SHEETS):
        data=[(*[a["code"] for a in ancestry(nodes,n["id"])],n["name"],n["location"]) for n in nodes if n["level"]==i]
        sheet(s,(*CODE_FIELDS[:i+1],NAME_FIELDS[i],"Location"),data)
    sheet(CONTACTS,("Location Reference","Contact Name","Email","Phone"),[("/".join(a["code"] for a in ancestry(nodes,n["id"])),n["contact"],n["email"],n["phone"]) for n in nodes if any(n[k] for k in ("contact","email","phone"))])
    headers=("Project Code","Project Name","Customer Code","Customer Name","Factory","Plant","Line","Location Reference")
    sheet(PROJECTS,headers,[[d.get(k,"") for k in headers] for d in projects])
    if layouts is not None:
        sheet(LAYOUT_SHEET,LAYOUT_HEADERS,[("/".join(a["code"] for a in ancestry(nodes,l["plant_id"])),l["name"],l["revision"],l["path_type"],l["path"],"Yes" if l["is_current"] else "No") for l in layouts])
    try:
        with Path(path).open("xb") as f: wb.save(f)
    finally: wb.close()
