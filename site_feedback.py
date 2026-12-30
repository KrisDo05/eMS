"""Shared site-feedback template; never rewrite an existing feedback register."""
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

from project_core import (
    GUIDE_PROFILE, SITE_FEEDBACK, ensure_site_management,
    project_profile, project_metadata,
)

REGISTER_NAME = "Site_Feedback_Register.xlsx"
HEADERS = (
    "Feedback ID", "Date", "Reporter", "Station / Location", "Issue Description",
    "Evidence Path", "Punch ID", "Responsible Team", "Owner", "Due Date",
    "Status", "Root Cause", "Corrective Action", "Preventive Action / Standard Update",
    "Study / Retest Reference", "Verification Result", "Verified By", "Closed Date",
)
STATUSES = ("Open", "Studying", "Action", "Verified", "Closed")
TEAMS = ("MEC", "ELE", "PLC", "Robot", "SOL", "PM", "Other / Cross-team")


def _register_bytes(code):
    wb = Workbook()
    try:
        ws = wb.active
        ws.title = "Site Feedback"
        end = get_column_letter(len(HEADERS))
        ws.merge_cells(f"A1:{end}1")
        ws["A1"] = "eMS | SITE FEEDBACK & TECHNICAL STUDY"
        ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
        ws["A1"].fill = PatternFill("solid", fgColor="16324F")
        ws.row_dimensions[1].height = 30
        ws["A2"] = "Project"
        ws["B2"] = str(code)
        ws["B2"].data_type = "s"
        ws.merge_cells("B2:D2")
        ws["A3"] = "How to use"
        ws.merge_cells(f"B3:{end}3")
        ws["B3"] = ("One unique ID per observation (SF-001, SF-002...). Link relative evidence and study paths. "
                    "Assign an owner and deadline. Close only after verification and a preventive action / standard decision.")
        ws["B3"].alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[3].height = 30
        ws["A4"] = "Shared file"
        ws.merge_cells(f"B4:{end}4")
        ws["B4"] = "Coordinate editing on shared storage. Add Excel table rows as needed; do not overwrite other teams' records."
        ws["B4"].alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[4].height = 24
        widths = (16,14,22,25,44,32,15,24,22,14,16,42,42,46,32,38,22,14)
        for col, (header, width) in enumerate(zip(HEADERS, widths), 1):
            cell = ws.cell(6, col, header)
            cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="137C80")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[get_column_letter(col)].width = width
        ws.row_dimensions[6].height = 30
        for row in range(7, 37):
            for col in range(1, len(HEADERS)+1):
                cell = ws.cell(row,col)
                cell.font = Font(name="Calibri", size=11)
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                if col in (2, 10, 18):
                    cell.number_format = "yyyy-mm-dd"
            ws.row_dimensions[row].height = 32
        table = Table(displayName="SiteFeedbackRegister", ref=f"A6:{end}36")
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(table)
        for field, options in (("Responsible Team", TEAMS), ("Status", STATUSES)):
            col = get_column_letter(HEADERS.index(field)+1)
            validation = DataValidation(type="list", formula1='"'+",".join(options)+'"',
                                        allow_blank=True, showErrorMessage=True, errorStyle="stop",
                                        errorTitle="Invalid selection", error="Select a value from the list.")
            ws.add_data_validation(validation)
            validation.add(f"{col}7:{col}10000")
        ws.freeze_panes = "C7"
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 90
        out = BytesIO()
        wb.save(out)
        return out.getvalue()
    finally:
        wb.close()


def ensure_feedback_register(project):
    """Explicitly create a blank workbook once; existing files stay byte-identical."""
    project = Path(project)
    if project_profile(project) != GUIDE_PROFILE:
        raise ValueError("Site feedback is available for the current eMS folder standard.")
    path = ensure_site_management(project) / SITE_FEEDBACK / REGISTER_NAME
    if path.exists():
        if not path.is_file():
            raise OSError("Feedback register path is not a file.")
        return path
    data = _register_bytes(project_metadata(project)["Project Code"])
    try:
        handle = path.open("xb")
    except FileExistsError:
        if not path.is_file():
            raise
        return path
    try:
        with handle:
            handle.write(data)
    except OSError:
        # We exclusively created this file; remove a partial workbook on write failure.
        path.unlink(missing_ok=True)
        raise
    return path
