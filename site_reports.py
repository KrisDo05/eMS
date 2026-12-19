"""Site manager's daily report: one editable Excel report per project/day."""
from datetime import date
from pathlib import Path
import json
import os
import tempfile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from project_core import SITE_MANAGEMENT, ensure_site_management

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


def project_metadata(project):
    path = Path(project) / "00. COM" / "00.00. Project Info" / "project.json"
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def report_path(project, report_date):
    day = date.fromisoformat(report_date).isoformat()
    return Path(project) / SITE_MANAGEMENT / "Daily Report" / f"{day}_Site_Daily_Report.xlsx"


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


def save_report(project, report_date, values):
    if not values.get("Site Manager", "").strip():
        raise ValueError("Enter the site manager's name.")
    path = report_path(project, report_date)
    metadata = project_metadata(project)
    ensure_site_management(project)
    if path.exists():
        load_report(project, report_date)  # never replace an unrelated workbook
    wb = Workbook()
    sheet = wb.active
    sheet.title = "Daily Report"
    sheet.append([TITLE, None])
    sheet.merge_cells("A1:B1")
    sheet["A1"].fill = PatternFill("solid", fgColor="16324F")
    sheet["A1"].font = Font(color="FFFFFF", bold=True, size=15)
    rows = [(key, metadata.get(key, "")) for key in METADATA_FIELDS]
    rows += [("Report Date", report_date)]
    rows += [(key, values.get(key, "")) for key, _ in REPORT_FIELDS]
    for key, value in rows:
        sheet.append([key, str(value)])
        row = sheet.max_row
        sheet.cell(row, 2).data_type = "s"
        sheet.cell(row, 1).font = Font(bold=True, color="16324F")
        sheet.cell(row, 1).fill = PatternFill("solid", fgColor="EAF0F8")
        sheet.cell(row, 2).alignment = Alignment(wrap_text=True, vertical="top")
        sheet.row_dimensions[row].height = min(409, max(24, 16 * (str(value).count("\n") + 1 + len(str(value)) // 85)))
    sheet.column_dimensions["A"].width = 28
    sheet.column_dimensions["B"].width = 95
    sheet.freeze_panes = "B2"
    sheet.sheet_view.showGridLines = False
    sheet.print_options.horizontalCentered = True
    sheet.page_setup.orientation = "portrait"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    # Write to a temporary file in the same folder, then replace atomically.
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".xlsx", delete=False) as temp:
        tmp_path = Path(temp.name)
    try:
        wb.save(tmp_path)
        os.replace(tmp_path, path)
    finally:
        wb.close()
        tmp_path.unlink(missing_ok=True)
    return path
