"""Local customer master; separate from project files and the application binary."""
from contextlib import contextmanager
from pathlib import Path
import csv
import re
import sqlite3
from openpyxl import load_workbook

FIELDS = ("Customer Code","Customer Name","Factory","Plant","Line","Location")
COLUMNS = ("code","name","factory","plant","line","location")
ALIASES = {
    "customer code":"Customer Code","mã khách hàng":"Customer Code","customer name":"Customer Name","tên khách hàng":"Customer Name",
    "factory":"Factory","nhà máy":"Factory","plant":"Plant","phân xưởng":"Plant","line":"Line","dây chuyền":"Line",
    "location":"Location","địa điểm":"Location","vị trí":"Location",
}

def database_path():
    import project_core
    return project_core.CONFIG.parent/".ems-customers.sqlite3"

def clean(record):
    values=tuple(str(record.get(k) or "").strip() for k in FIELDS)
    code,name,*rest=values
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",code) or code.endswith(".") or not name:
        raise ValueError("Enter a valid customer code and customer name.")
    if any(len(s)>250 or any(ord(c)<32 for c in s) for s in values):
        raise ValueError("Customer fields must be single-line text of up to 250 characters.")
    return (code.upper(),name,*rest)

def key(values):
    return tuple(s.casefold() for s in (values[0],*values[2:5]))

class CustomerDatabase:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else database_path()

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        conn=sqlite3.connect(self.path,timeout=10)
        try:
            conn.execute("""CREATE TABLE IF NOT EXISTS customer_sites (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL, name TEXT NOT NULL,
                factory TEXT NOT NULL, plant TEXT NOT NULL, line TEXT NOT NULL, location TEXT NOT NULL,
                code_key TEXT NOT NULL, factory_key TEXT NOT NULL, plant_key TEXT NOT NULL, line_key TEXT NOT NULL,
                UNIQUE(code_key,factory_key,plant_key,line_key))""")
            conn.commit()
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback(); raise
        finally:
            conn.close()

    def records(self):
        with self.connection() as c:
            rows=c.execute("SELECT id,code,name,factory,plant,line,location FROM customer_sites ORDER BY code_key,factory_key,plant_key,line_key").fetchall()
        return [(r[0],dict(zip(FIELDS,r[1:]))) for r in rows]

    @staticmethod
    def _check_name(c,values,exclude=-1):
        for (name,) in c.execute("SELECT name FROM customer_sites WHERE code_key=? AND id!=?",(values[0].casefold(),exclude)):
            if name.casefold()!=values[1].casefold():
                raise ValueError("Customer code already belongs to a different customer name.")

    def add_many(self,records):
        values=[clean(r) for r in records]
        added=skipped=0
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")
            for row in values:
                self._check_name(c,row)
                match=c.execute("SELECT code,name,factory,plant,line,location FROM customer_sites WHERE code_key=? AND factory_key=? AND plant_key=? AND line_key=?",key(row)).fetchone()
                if match:
                    if tuple(s.casefold() for s in match)==tuple(s.casefold() for s in row):
                        skipped+=1; continue
                    raise ValueError("Customer site already exists with different information. Edit it manually.")
                c.execute("INSERT INTO customer_sites(code,name,factory,plant,line,location,code_key,factory_key,plant_key,line_key) VALUES (?,?,?,?,?,?,?,?,?,?)",(*row,*key(row)))
                added+=1
        return added,skipped

    def edit(self,id,record,expected=None):
        row=clean(record)
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")
            current=c.execute("SELECT code,name,factory,plant,line,location FROM customer_sites WHERE id=?",(id,)).fetchone()
            if current is None or (expected is not None and tuple(expected[k] for k in FIELDS)!=current):
                raise ValueError("Customer record changed. Refresh and try again.")
            self._check_name(c,row,id)
            try:
                c.execute("UPDATE customer_sites SET code=?,name=?,factory=?,plant=?,line=?,location=?,code_key=?,factory_key=?,plant_key=?,line_key=? WHERE id=?",(*row,*key(row),id))
            except sqlite3.IntegrityError:
                raise ValueError("Customer site already exists with different information. Edit it manually.")

    def delete(self,id,expected):
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")
            current=c.execute("SELECT code,name,factory,plant,line,location FROM customer_sites WHERE id=?",(id,)).fetchone()
            if current is None or tuple(expected[k] for k in FIELDS)!=current:
                raise ValueError("Customer record changed. Refresh and try again.")
            c.execute("DELETE FROM customer_sites WHERE id=?",(id,))

def _rows(values):
    it=iter(values)
    try: header=next(it)
    except StopIteration: raise ValueError("Customer import has no header.")
    columns=[ALIASES.get(str(x or "").strip().casefold()) for x in header]
    named=[x for x in columns if x]
    if len(set(named))!=len(named) or not set(FIELDS[:2]).issubset(named):
        raise ValueError("Import requires unique Customer Code and Customer Name headers.")
    result=[]
    for row in it:
        if not any(v is not None and str(v).strip() for v in row): continue
        result.append({k:str(v if v is not None else "").strip() for k,v in zip(columns,row) if k})
    return result

def import_records(path):
    p=Path(path)
    if p.suffix.lower()==".csv":
        with p.open(encoding="utf-8-sig",newline="") as f: return _rows(csv.reader(f))
    if p.suffix.lower()==".xlsx":
        wb=load_workbook(p,read_only=True,data_only=True)
        try: return _rows(wb.active.iter_rows(values_only=True))
        finally: wb.close()
    if p.suffix.lower() in (".db",".sqlite",".sqlite3"):
        uri=p.resolve().as_uri()+"?mode=ro"
        c=sqlite3.connect(uri,uri=True)
        try:
            if c.execute("SELECT type FROM sqlite_master WHERE name='customer_sites'").fetchone()!=("table",):
                raise ValueError("Not a supported eMS customer database.")
            return [dict(zip(FIELDS,row)) for row in c.execute("SELECT code,name,factory,plant,line,location FROM customer_sites")]
        finally: c.close()
    raise ValueError("Select an Excel, CSV or eMS SQLite database file.")

def export_csv(path,records):
    # Exclusive creation avoids replacing an existing export.
    # Prefix spreadsheet formula triggers to prevent CSV formula execution.
    def plain(s):
        return "'"+s if s.startswith(("=","+","-","@","\t","\r")) else s
    with Path(path).open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f); writer.writerow(FIELDS)
        for record in records: writer.writerow([plain(str(record.get(k,""))) for k in FIELDS])
