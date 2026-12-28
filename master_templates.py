"""Original blank templates. No customer data copied; existing files are never overwritten."""
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from docx import Document
from folder_standard import GUIDE_PROFILE

# Each file resides in the owning team's existing directory.
SPECS = [
    ("Master_Timeline", "00_COM/00.01_Master_Timeline", "00. COM/00.01. Planning", ["Task ID","Stage","Task","Owner","Planned Start","Planned Finish","Actual Finish","Status","Notes"], "status"),
    ("Document_Register", "00_COM/00.02_Document_Register", "00. COM/00.00. Project Info", ["Document ID","Name","Owner","Revision","Status","Release Date","Approved By","Relative Path","Change Summary","Issue Purpose","Package Revision"], "revision"),
    ("Issue_Register", "00_COM/00.04_Issues_And_Changes", "00. COM/00.03. Risk and Change", ["Issue ID","Stage","Description","Owner","Due Date","Status","Retest Evidence","Closed By","Closed Date"], "status"),
    ("Robot_Cycle_Time", "05_SIM/05.02_Cycle_Time_Validation", "04. SIM/04.02. Simulation", ["Robot / Cell","Operation","Target (s)","Measured (s)","Delta (s)","Notes"], "cycle"),
    ("Station_Cycle_Time", "03_SOL/03.02_Capacity_And_Cycle_Time", "03. SOL/03.02. Capacity", ["Station","Operation","Target (s)","Measured (s)","Delta (s)","Notes"], "cycle"),
    ("Mechanical_BOM", "07_MEC/07.06_BOM", "05. MECH/05.03. BOM", ["Item","Part Number","Description","Manufacturer","Quantity","Unit","Revision","Notes"], ""),
    ("Electrical_BOM", "08_ELE/08.07_BOM", "06. ELEC/06.03. BOM", ["Item","Part Number","Description","Manufacturer","Quantity","Unit","Revision","Notes"], ""),
    ("Physical_IO_List", "08_ELE/08.04_IO_Network", "06. ELEC/06.02. IO List", ["Signal ID","Station","Device Tag","Description","Type","Address","Terminal","Drawing Ref","Notes"], ""),
    ("Power_Load_List", "08_ELE/08.02_Calculation", None, ["Equipment Tag","Description","Supply","Rated Power (kW)","Rated Current (A)","Duty / Load Factor","Data Source","Calculation Ref","Review Status","Notes"], ""),
    ("Network_List", "08_ELE/08.04_IO_Network", None, ["Device Tag","Station","Device","Protocol","Network / VLAN","IP Address / Node","Subnet","Device Name","Interface / Port","Drawing Ref","Notes"], ""),
    ("Safety_Function_List", "08_ELE/08.05_Safety", None, ["Function ID","Zone","Hazard / Risk Ref","Protective Device","Required Function","Requirement Ref","Validation Ref","Reviewer","Status","Notes"], ""),
    ("Cable_List", "08_ELE/08.06_Cable", None, ["Cable Tag","From Device","From Terminal","To Device","To Terminal","Cable Type","Cores / Size","Length (m)","Route","Drawing Ref","Revision","Notes"], ""),
    ("IO_Mapping", "09_PROG/09.00_System_Sequence_And_Interface", "07. SW/07.00. Input", ["Signal ID","Source","Destination","PLC Tag","Robot Tag","Data Type","Description","Notes"], ""),
    ("IO_Test", "11_SITE/11.02_Wiring_And_IO_Check", "10. SITE/10.01. IO Check", ["Signal ID","Expected","Actual","Result","Tested By","Date","Evidence"], "test"),
    ("Function_Test", "11_SITE/11.03_Commissioning", "10. SITE/10.02. Function Test", ["Test ID","Station","Precondition","Expected","Actual","Result","Tested By","Evidence"], "test"),
    ("FAT_Checklist", "10_WKS/10.03_FAT", "09. FAT/09.00. Checklist", ["Test ID","Requirement","Expected","Actual","Result","Tested By","Revision","Evidence"], "test"),
    ("SAT_Checklist", "11_SITE/11.05_SAT", "10. SITE/10.05. SAT", ["Test ID","Requirement","Expected","Actual","Result","Tested By","Revision","Evidence"], "test"),
    ("Packing_List", "10_WKS/10.05_Packing_And_Shipment", "09. FAT/09.01. Test Records", ["Package","Item","Description","Quantity","Unit","Weight (kg)","Destination","Notes"], ""),
]
def workbook(path, title, code, headers, kind):
    wb=Workbook()
    ws=wb.active
    ws.title=title[:31]
    end=get_column_letter(len(headers))
    ws.merge_cells(f"A1:{end}1")
    ws["A1"]=f"eMS | {title.replace('_',' ').upper()}"
    ws["A1"].font=Font(size=16,bold=True,color="FFFFFF")
    ws["A1"].fill=PatternFill("solid",fgColor="16324F")
    ws.row_dimensions[1].height=30
    ws["A2"]="Project"; ws["B2"]=code
    ws["A3"]="Revision"; ws["B3"]="R00 / WIP"
    ws["A4"]="Instructions"; ws["B4"]="Fill rows; add table rows as needed. Keep released copies separate."
    ws.merge_cells(f"B4:{end}4")
    for i,h in enumerate(headers,1):
        ws.cell(6,i,h)
        ws.column_dimensions[get_column_letter(i)].width=max(18,min(35,len(h)+5))
    for row in range(7,37):
        for col in range(1,len(headers)+1):
            ws.cell(row,col)
        if kind=="cycle":
            ws.cell(row,5,f'=IF(COUNT(C{row}:D{row})=2,D{row}-C{row},"")')
    table=Table(displayName="MasterData",ref=f"A6:{end}36")
    table.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True)
    ws.add_table(table)
    if kind in ("status","revision","test"):
        header="Result" if kind=="test" else "Status"
        c=get_column_letter(headers.index(header)+1)
        options={"status":"Open,In Progress,Blocked,Closed","revision":"WIP,Review,Released,Archive","test":"Not Tested,Pass,Fail,N/A"}[kind]
        if kind=="revision" and "Issue Purpose" in headers:
            options="Draft,Under Review,Approved,Released,Superseded"
        dv=DataValidation(type="list",formula1=f'"{options}"',allow_blank=True,showErrorMessage=True,error="Select a valid status.")
        ws.add_data_validation(dv); dv.add(f"{c}7:{c}10000")
    if "Issue Purpose" in headers:
        col=get_column_letter(headers.index("Issue Purpose")+1)
        dv=DataValidation(type="list",formula1='"Preliminary,Review,Approval,Build,AsBuilt"',allow_blank=True,showErrorMessage=True,error="Select an issue purpose.")
        ws.add_data_validation(dv);dv.add(f"{col}7:{col}10000")
    ws.freeze_panes="C7"
    ws.sheet_view.showGridLines=False
    ws.page_setup.orientation="landscape"
    ws.page_setup.fitToWidth=1
    ws.sheet_properties.pageSetUpPr.fitToPage=True
    with path.open("xb") as handle:
        wb.save(handle)
    wb.close()

def meeting_minutes(path, code):
    doc=Document()
    doc.add_heading("eMS | Meeting Minutes",0)
    doc.add_paragraph(f"Project: {code}     Revision: R00 / WIP")
    for title in ("Date / Location","Participants","Agenda","Discussion & Decisions","Action Items","Next Meeting"):
        doc.add_heading(title,1)
        doc.add_paragraph(" ")
    with path.open("xb") as handle:
        doc.save(handle)

def populate_templates(project, profile, code):
    created=[]
    for name, guide, legacy, headers, kind in SPECS:
        destination=guide if profile==GUIDE_PROFILE else legacy
        if destination is None: continue
        path=Path(project)/destination/f"{name}.xlsx"
        if not path.exists():
            chosen=headers
            if name=="Document_Register" and profile!=GUIDE_PROFILE:
                chosen=[h for h in headers if h not in ("Issue Purpose","Package Revision")]
            workbook(path,name,code,chosen,kind)
            created.append(path)
    path=Path(project)/("00_COM/00.03_Meetings_And_Actions" if profile==GUIDE_PROFILE else "00. COM/00.02. Meeting Records")/"Meeting_Minutes.docx"
    if not path.exists():
        meeting_minutes(path,code); created.append(path)
    return created

