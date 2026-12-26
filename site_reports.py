"""Site manager's daily report: one editable Excel report per project/day."""
from datetime import date
from pathlib import Path
import hashlib
import shutil
import os
import tempfile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from project_core import site_management_path, ensure_site_management, project_metadata

REPORT_FIELDS = (
    ("Site Manager", "Site manager / supervisor"),
    ("Personnel & Hours", "Personnel, working hours and overtime"),
    ("Planned Work", "Planned work today"),
    ("Installation", "Installation progress"),
    ("IO Check", "I/O check progress"),
    ("Function Test", "Function test progress"),
    ("Trial", "Trial production progress"),
    ("Training", "Training progress"),
    ("SAT", "SAT progress"),
    ("Issues & Support", "Issues, risks and support needed"),
    ("Next Day Plan", "Next day's plan"),
    ("References", "Links or paths to photos, checklists and test records"),
)
METADATA_FIELDS = ("Project Code", "Project Name", "Customer Name", "Factory", "Plant", "Line")
TITLE = "eMS | SITE DAILY REPORT"


def report_path(project, report_date):
    day = date.fromisoformat(report_date).isoformat()
    return site_management_path(project) / "Daily Report" / f"{day}_Site_Daily_Report.xlsx"


def load_report(project, report_date):
    path = report_path(project, report_date)
    if not path.exists():
        return {}
    wb = load_workbook(path, read_only=True)
    try:
        if "Daily Report" not in wb.sheetnames:
            raise ValueError("Existing file is not an eMS daily report. Keep it intact and review the file.")
        sheet = wb["Daily Report"]
        if sheet["A1"].value != TITLE:
            raise ValueError("Existing file is not an eMS daily report.")
        values = {key: value for key, value in sheet.iter_rows(min_row=2, max_col=2, values_only=True)}
        if values.get("Report Date") != report_date or not all(key in values for key, _ in REPORT_FIELDS):
            raise ValueError("Existing report structure or date does not match. Review it in Excel.")
        return {key: str(values[key] or "") for key, _ in REPORT_FIELDS}
    finally:
        wb.close()


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None

_UNSET = object()

def save_report(project, report_date, values, expected_hash=_UNSET):
    if not values.get("Site Manager", "").strip():
        raise ValueError("Enter the site manager's name.")
    path = report_path(project, report_date)
    metadata = project_metadata(project)
    ensure_site_management(project)
    lock = path.with_suffix(".lock")
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Report is being edited; check for a stale lock before retrying.")
    tmp_path = None
    wb = None
    try:
        old_hash = fingerprint(path)
        if expected_hash is not _UNSET and old_hash != expected_hash:
            raise ValueError("Report changed since opening. Reopen before saving.")
        if old_hash is not None:
            load_report(project, report_date)
            wb = load_workbook(path)
            sheet = wb["Daily Report"]
            row_map = {row[0].value: row[0].row for row in sheet.iter_rows(min_row=2,max_col=2)}
            for key, _ in REPORT_FIELDS:
                row = row_map[key]
                cell = sheet.cell(row,2,str(values.get(key,"")))
                cell.data_type = "s"
                cell.alignment = Alignment(wrap_text=True,vertical="top")
                sheet.row_dimensions[row].height = min(409,max(24,16*(str(cell.value).count("\n")+1+len(str(cell.value))//85)))
        else:
            wb = Workbook()
            sheet = wb.active
            sheet.title = "Daily Report"
            sheet.append([TITLE,None])
            sheet.merge_cells("A1:B1")
            sheet["A1"].fill = PatternFill("solid",fgColor="16324F")
            sheet["A1"].font = Font(color="FFFFFF",bold=True,size=15)
            rows = [(key,metadata.get(key,"")) for key in METADATA_FIELDS]
            rows += [("Report Date",report_date)]
            rows += [(key,values.get(key,"")) for key,_ in REPORT_FIELDS]
            for key,value in rows:
                sheet.append([key,str(value)])
                row = sheet.max_row
                sheet.cell(row,2).data_type = "s"
                sheet.cell(row,1).font = Font(bold=True,color="16324F")
                sheet.cell(row,1).fill = PatternFill("solid",fgColor="EAF0F8")
                sheet.cell(row,2).alignment = Alignment(wrap_text=True,vertical="top")
                sheet.row_dimensions[row].height = min(409,max(24,16*(str(value).count("\n")+1+len(str(value))//85)))
            sheet.column_dimensions["A"].width = 28
            sheet.column_dimensions["B"].width = 95
            sheet.freeze_panes = "B2"
            sheet.sheet_view.showGridLines = False
            sheet.page_setup.fitToWidth = 1
            sheet.sheet_properties.pageSetUpPr.fitToPage = True
        with tempfile.NamedTemporaryFile(dir=path.parent,suffix=".xlsx",delete=False) as temp:
            tmp_path = Path(temp.name)
        wb.save(tmp_path)
        if fingerprint(path) != old_hash:
            raise ValueError("Report changed while saving; no replacement performed.")
        if old_hash is not None:
            history = path.parent / "_history"
            history.mkdir(exist_ok=True)
            backup = history / f"{path.stem}_{old_hash[:16]}.xlsx"
            if not backup.exists():
                with backup.open("xb") as handle:
                    handle.write(path.read_bytes())
        os.replace(tmp_path,path)
    finally:
        if wb is not None: wb.close()
        if tmp_path is not None: tmp_path.unlink(missing_ok=True)
        lock.rmdir()
    return path
