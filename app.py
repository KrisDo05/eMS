import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import json, re, os, subprocess
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

VERSION = "1.0.0"
CONFIG = Path.home() / ".ems-settings.json"
TREE = {
"00. COM":["Project Info","Planning","Meeting Records","Risk and Change","Reports"],
"01. CUSTOMER":["URS","Standards","Site Survey","Reference","Communication"],
"02. SALES":["Quotation","Contract","Handover"],
"03. SOL":["Feasibility","Concept","Capacity","Preliminary BOM"],
"04. SIM":["Layout","Resources","Simulation","Reports"],
"05. MECH":["Input","3D Design","2D Drawings","BOM","Release"],
"06. ELEC":["Input","EPLAN","IO List","BOM","Release"],
"07. SW":["Input","PLC","HMI","Robot","SCADA","Vision","AGV AMR","Backup"],
"08. SUP":["Purchasing","Delivery"],
"09. FAT":["Checklist","Test Records","Punch List"],
"10. SITE":["Installation","IO Check","Function Test","Trial","Training","SAT"],
"11. SERVICE":["Maintenance","Change Requests","Backup"]
}
FIELDS = ["Customer Code","Project Release Code","Project Name","Customer Name","Factory","Plant","Line","Project Manager","Location"]
def safe(s):
    if not s or re.search(r'[<>:"/\\|?*\x00-\x1f]',s) or s.endswith((".", " ")):
        raise ValueError("Invalid Windows folder name")
    return s
def create_project(root, data):
    if not re.fullmatch(r"[A-Za-z0-9]+",data["Customer Code"]) or not re.fullmatch(r"\d{4}",data["Project Release Code"]):
        raise ValueError("Use a customer code and four-digit release code")
    code = data["Customer Code"].upper()+"."+data["Project Release Code"]
    folder = root / safe(code+" - "+data["Project Name"])
    if any(root.glob(code+" - *")):
        raise ValueError("Project code already exists")
    folder.mkdir()
    for parent, children in TREE.items():
        for i, child in enumerate(children):
            (folder / parent / f"{parent[:2]}.{i:02d}. {child}").mkdir(parents=True)
    info = folder / "00. COM" / "00.00. Project Info"
    wb = Workbook()
    ws = wb.active
    ws.title = "Project Info"
    ws.append(["eMS | PROJECT INFORMATION",""])
    ws.merge_cells("A1:B1")
    ws.append(["Project Code",code])
    for k,v in data.items(): ws.append([k,v])
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 70
    for cell in ws[1]:
        cell.fill = PatternFill("solid",fgColor="16324F")
        cell.font = Font(color="FFFFFF",bold=True,size=14)
    for row in ws.iter_rows(min_row=2):
        row[0].font = Font(bold=True,color="16324F")
        row[1].alignment = Alignment(wrap_text=True)
    wb.save(info / (code+"_Project_Info.xlsx"))
    (info / "project.json").write_text(json.dumps({"Project Code":code,**data},ensure_ascii=False,indent=2),encoding="utf-8")
    return folder

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("eMS | Engineering Master System "+VERSION)
        self.geometry("1050x650")
        self.configure(bg="#eef2f6")
        self.root_dir = None
        try:
            self.root_dir = Path(json.loads(CONFIG.read_text())["root"])
        except (OSError,ValueError,KeyError): pass
        ttk.Style(self).theme_use("clam")
        header=tk.Frame(self,bg="#16324f",padx=24,pady=18)
        header.pack(fill="x")
        tk.Label(header,text="eMS  /  Engineering Master System",font=("Segoe UI",20,"bold"),fg="white",bg="#16324f").pack(anchor="w")
        bar=ttk.Frame(self,padding=16); bar.pack(fill="x")
        ttk.Button(bar,text="+ Create Project",command=self.new).pack(side="left")
        ttk.Button(bar,text="Storage Settings",command=self.storage).pack(side="left",padx=8)
        ttk.Button(bar,text="Open Project",command=self.open_project).pack(side="left")
        self.query=tk.StringVar()
        ttk.Entry(bar,textvariable=self.query,width=30).pack(side="right")
        self.query.trace_add("write",lambda *_:self.refresh())
        self.status=ttk.Label(self,padding=12); self.status.pack(fill="x")
        self.table=ttk.Treeview(self,columns=("code","name","customer","plant"),show="headings")
        for col,title,width in [("code","Project Code",130),("name","Project Name",420),("customer","Customer",180),("plant","Plant",150)]:
            self.table.heading(col,text=title); self.table.column(col,width=width)
        self.table.pack(fill="both",expand=True,padx=16,pady=12)
        self.table.bind("<Double-1>",lambda e:self.open_project())
        self.refresh()
    def storage(self):
        p=filedialog.askdirectory(title="Select local or OneDrive project storage")
        if p:
            self.root_dir=Path(p)
            CONFIG.write_text(json.dumps({"root":p}),encoding="utf-8")
            self.refresh()
    def refresh(self):
        self.table.delete(*self.table.get_children())
        count=0
        if self.root_dir and self.root_dir.is_dir():
            for p in sorted(self.root_dir.glob("*/00. COM/00.00. Project Info/project.json")):
                try: d=json.loads(p.read_text(encoding="utf-8"))
                except (OSError,ValueError): continue
                vals=[d.get(k,"") for k in ("Project Code","Project Name","Customer Name","Plant")]
                if self.query.get().lower() in " ".join(vals).lower():
                    self.table.insert("", "end",iid=str(p.parents[2]),values=vals); count+=1
        self.status.config(text=f"Projects: {count}   |   Storage: {self.root_dir or 'Not configured'}")
    def open_project(self):
        sel=self.table.selection()
        if sel: os.startfile(sel[0])
    def new(self):
        if not self.root_dir or not self.root_dir.is_dir():
            self.storage()
            if not self.root_dir or not self.root_dir.is_dir(): return
        w=tk.Toplevel(self); w.title("Create Project"); w.transient(self); w.grab_set()
        entries={}
        for i,k in enumerate(FIELDS):
            ttk.Label(w,text=k).grid(row=i,column=0,padx=16,pady=7,sticky="w")
            e=ttk.Entry(w,width=52); e.grid(row=i,column=1,padx=16,pady=7); entries[k]=e
        def submit():
            d={k:e.get().strip() for k,e in entries.items()}
            if not all(d[k] for k in FIELDS[:6]):
                messagebox.showerror("eMS","Complete the first six fields",parent=w); return
            try: p=create_project(self.root_dir,d)
            except Exception as exc:
                messagebox.showerror("eMS",str(exc),parent=w); return
            w.destroy(); self.refresh(); messagebox.showinfo("eMS",f"Created: {p}")
        ttk.Button(w,text="Create Project",command=submit).grid(row=len(FIELDS),column=1,pady=16)
if __name__ == "__main__":
    App().mainloop()
