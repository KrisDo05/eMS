from pathlib import Path
import json, re, os, subprocess
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

VERSION = "1.4.0"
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
"10. SITE":["Installation","IO Check","Function Test","Trial","Training","SAT","Site Management"],
"11. SERVICE":["Maintenance","Change Requests","Backup"]
}
SITE_MANAGEMENT = Path("10. SITE") / "10.06. Site Management"
SITE_SUBFOLDERS = ("Site Planning", "Daily Report", "Punch List")
SUBFOLDERS = {("10. SITE", "Site Management"): SITE_SUBFOLDERS}

def ensure_site_management(project):
    """Add only the new management folders; keep existing site records intact."""
    management = Path(project) / SITE_MANAGEMENT
    for child in SITE_SUBFOLDERS:
        (management / child).mkdir(parents=True, exist_ok=True)
    return management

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
    ensure_site_management(folder)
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



