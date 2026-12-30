"""Project-local site collaboration data. The shared JSON is the authoritative register.

Excel exports are snapshots; existing Excel files are never updated. Locks and
optimistic fingerprints protect a single filesystem, not simultaneous offline sync.
"""
from datetime import date, datetime, timezone
from pathlib import Path
from contextlib import contextmanager
import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid

from project_core import GUIDE_PROFILE, SITE_FEEDBACK, ensure_site_management, project_profile, project_metadata, site_management_path
from site_feedback import TEAMS

STORE = "eMS_Site_Collaboration.json"
KINDS = ("PL", "SF")
STATUSES = {
    "PL": ("Open", "In progress", "Blocked", "Ready for retest", "Closed"),
    "SF": ("Open", "Studying", "Action", "Verified", "Closed"),
}
PRIORITIES = ("Low", "Normal", "High", "Critical")
COMMON = ("date", "reporter", "station", "title", "description", "team", "owner",
          "deadline", "priority", "status", "action", "verification", "verifier", "reference")
FIELDS = COMMON + ("root_cause", "prevention", "punch_id", "lesson")


def _path(project):
    if project_profile(project) != GUIDE_PROFILE:
        raise ValueError("Site Collaboration requires the current eMS folder standard.")
    return site_management_path(project) / STORE


def _empty():
    return {"schema": 1, "records": [], "next": {"PL": 1, "SF": 1}}


def _date(s):
    if not isinstance(s, str) or not s or date.fromisoformat(s).isoformat() != s:
        raise ValueError("Enter a date as YYYY-MM-DD.")
    return s


def _validate(record):
    kind = record["kind"]
    if kind not in KINDS or not re.fullmatch(kind + r"-[0-9]{3,}", record["id"]):
        raise ValueError("Invalid record ID.")
    if any(not isinstance(record.get(key), str) for key in FIELDS):
        raise ValueError("Invalid record fields.")
    for key in ("reporter", "station", "title", "description"):
        if not record[key].strip():
            raise ValueError("Reporter, station, title and description are required.")
    _date(record["date"])
    if record["deadline"]:
        _date(record["deadline"])
    if record["status"] not in STATUSES[kind] or record["priority"] not in PRIORITIES or record["team"] not in ("", *TEAMS):
        raise ValueError("Select valid status, priority and responsible team.")
    if record["status"] != "Open" and not all(record[x].strip() for x in ("team", "owner", "deadline")):
        raise ValueError("Assign team, owner and deadline before progressing.")
    verified = record["status"] in ("Verified", "Closed")
    if (verified or record["status"] == "Ready for retest") and not record["action"].strip():
        raise ValueError("Record corrective action before retest or verification.")
    if verified and not all(record[x].strip() for x in ("verification", "verifier")):
        raise ValueError("Record verification result and verifier before verification or closure.")
    if kind == "SF" and verified and not record["root_cause"].strip():
        raise ValueError("Record root cause before verifying site feedback.")
    if kind == "SF" and record["status"] == "Closed" and not all(record[x].strip() for x in ("prevention", "lesson")):
        raise ValueError("Record preventive action and lesson learned before closing feedback.")
    if kind == "PL" and record["punch_id"]:
        raise ValueError("Only feedback records can reference a punch.")
    if not isinstance(record.get("attachments"), list) or any(not isinstance(a, str) for a in record["attachments"]):
        raise ValueError("Invalid attachments.")
    for a in record["attachments"]:
        p = Path(a)
        if p.is_absolute() or "\\" in a or ":" in a or ".." in p.parts:
            raise ValueError("Invalid attachment reference.")
    if not isinstance(record.get("updated"), str) or not isinstance(record.get("closed_date"), str):
        raise ValueError("Invalid record dates.")
    if record["closed_date"]:
        _date(record["closed_date"])
    return record


def _validate_store(data):
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("records"), list):
        raise ValueError("Invalid collaboration file. Existing data was not changed.")
    seen = set()
    maximum = dict.fromkeys(KINDS, 0)
    for r in data["records"]:
        if not isinstance(r, dict):
            raise ValueError("Invalid collaboration record.")
        _validate(r)
        if r["id"] in seen:
            raise ValueError("Duplicate record ID in collaboration file.")
        seen.add(r["id"])
        maximum[r["kind"]] = max(maximum[r["kind"]], int(r["id"].split("-")[1]))
    for r in data["records"]:
        if r["punch_id"] and (not r["punch_id"].startswith("PL-") or r["punch_id"] not in seen):
            raise ValueError("Feedback references a missing punch record.")
    if not isinstance(data.get("next"), dict) or any(type(data["next"].get(k)) is not int or data["next"][k] <= maximum[k] for k in KINDS):
        raise ValueError("Invalid record sequence.")
    return data


def read_collaboration(project):
    path = _path(project)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return _empty(), None
    data = _validate_store(json.loads(raw.decode("utf-8")))
    return data, hashlib.sha256(raw).hexdigest()


@contextmanager
def _lock(path):
    lock = path.with_suffix(".lock")
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Collaboration is being saved. Retry after the other user finishes; review stale locks manually.")
    try:
        yield
    finally:
        lock.rmdir()


def _inside(base, path):
    p = path.resolve()
    if not p.is_relative_to(base.resolve()):
        raise ValueError("Attachment path is outside the project.")
    return p


def attachment_path(project, relative):
    return _inside(Path(project), Path(project) / relative)


def _write(path, data, expected_hash, project):
    fd, filename = tempfile.mkstemp(dir=path.parent, prefix=".ems-site-", suffix=".tmp")
    temp = Path(filename)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        _, current_hash = read_collaboration(project)
        if current_hash != expected_hash:
            raise ValueError("Site data changed elsewhere. Reload before saving.")
        if expected_hash is not None:
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected_hash:
                raise ValueError("Site data changed elsewhere. Reload before saving.")
            history = path.parent / "_collaboration_history"
            history.mkdir(exist_ok=True)
            backup = history / (expected_hash + ".json")
            try:
                with backup.open("xb") as h:
                    h.write(raw)
            except FileExistsError:
                pass
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def draft_from_punch(punch):
    if punch["kind"] != "PL":
        raise ValueError("Select a punch record.")
    result = {key: punch[key] for key in ("date", "reporter", "station", "title", "description", "team", "owner", "deadline", "priority", "reference")}
    result.update(punch_id=punch["id"], status="Open")
    return result


def save_record(project, kind, values, expected_hash, record_id=None, files=()):
    """Create or edit one record and copy new attachments. Never change the other record's status."""
    if kind not in KINDS:
        raise ValueError("Invalid record type.")
    project = Path(project)
    path = _path(project)
    ensure_site_management(project)
    with _lock(path):
        data, actual = read_collaboration(project)
        if expected_hash != actual:
            raise ValueError("Site data changed elsewhere. Reload before saving.")
        old = next((r for r in data["records"] if r["id"] == record_id and r["kind"] == kind), None)
        if record_id and old is None:
            raise ValueError("Selected record no longer exists.")
        rid = record_id or f"{kind}-{data['next'][kind]:03d}"
        rec = {k: str(values.get(k, old[k] if old else "")).strip() for k in FIELDS}
        if kind == "PL":
            rec.update(root_cause="", prevention="", lesson="", punch_id="")
        rec.update(id=rid, kind=kind, attachments=list(old["attachments"]) if old else [],
                   updated=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   closed_date=((old["closed_date"] if old and old["status"] == "Closed" else date.today().isoformat()) if rec["status"] == "Closed" else ""))
        _validate(rec)
        if rec["punch_id"] and not any(r["id"] == rec["punch_id"] and r["kind"] == "PL" for r in data["records"]):
            raise ValueError("Select an existing punch ID.")
        # Feedback conversion links to the original punch; its source evidence remains accessible there.
        if old:
            data["records"][data["records"].index(old)] = rec
        else:
            data["records"].append(rec)
            data["next"][kind] += 1
        copied = []
        try:
            for source in files:
                src = Path(source)
                if not src.is_file():
                    raise ValueError("Attachment not found.")
                folder = path.parent / ("Punch List" if kind == "PL" else SITE_FEEDBACK)
                folder = folder / "Evidence" / rid
                _inside(project, folder)
                folder.mkdir(parents=True, exist_ok=True)
                # Use an independent name and limit long paths; preserve original filename in suffix.
                stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", src.stem)[:65].rstrip(". ") or "file"
                ext = re.sub(r'[^.A-Za-z0-9_-]', "_", src.suffix)[:15]
                dest = folder / (uuid.uuid4().hex[:12] + "_" + stem + ext)
                with src.open("rb") as fi, dest.open("xb") as fo:
                    copied.append(dest)
                    shutil.copyfileobj(fi, fo)
                rec["attachments"].append(dest.relative_to(project).as_posix())
            _validate_store(data)
            _write(path, data, actual, project)
        except Exception:
            for p in copied:
                p.unlink(missing_ok=True)
            raise
        return rec


def matching_records(data, kind=None, search="", team="", status=""):
    term = search.casefold().strip()
    result = []
    for r in data["records"]:
        if kind and r["kind"] != kind or team and r["team"] != team or status and r["status"] != status:
            continue
        if term and term not in " ".join(str(r[k]) for k in ("id", "title", "station", "description", "owner", "reporter", "punch_id")).casefold():
            continue
        result.append(r)
    return sorted(result, key=lambda r: (r["status"] == "Closed", r["deadline"] or "9999-99-99", r["id"]))


def counts(data, today=None):
    today = today or date.today().isoformat()
    out = {"PL": {}, "SF": {}}
    for kind in KINDS:
        rows = matching_records(data, kind)
        out[kind] = {"total": len(rows), "open": sum(r["status"] != "Closed" for r in rows),
                     "closed": sum(r["status"] == "Closed" for r in rows),
                     "overdue": sum(bool(r["deadline"]) and r["deadline"] < today and r["status"] != "Closed" for r in rows)}
    return out


def export_excel(project, path):
    """Export a read-only-in-app snapshot (two sheets) to a new file; never overwrite."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    from io import BytesIO
    data, _ = read_collaboration(project)
    wb = Workbook()
    try:
        wb.remove(wb.active)
        headers = {"id": "ID", "date": "Date", "reporter": "Reporter", "station": "Station",
                   "title": "Title", "description": "Description", "team": "Team", "owner": "Owner",
                   "deadline": "Deadline", "priority": "Priority", "status": "Status", "action": "Corrective action",
                   "verification": "Verification result", "verifier": "Verified by", "reference": "Reference",
                   "root_cause": "Root cause", "prevention": "Preventive action / standard update",
                   "punch_id": "Linked punch", "lesson": "Lesson learned", "attachments": "Attachments (relative paths)",
                   "closed_date": "Closed date", "updated": "Updated UTC", "linked_feedback": "Linked feedback"}
        for kind, title in (("PL", "Punch List"), ("SF", "Site Feedback")):
            ws = wb.create_sheet(title)
            keys = ("id", *COMMON, *(("linked_feedback",) if kind == "PL" else ("punch_id","root_cause","prevention","lesson")), "attachments", "closed_date", "updated")
            end = get_column_letter(len(keys))
            ws.merge_cells(f"A1:{end}1")
            ws["A1"] = "eMS | " + title + " — " + project_metadata(project)["Project Code"]
            ws["A1"].data_type = "s"
            ws["A1"].fill = PatternFill("solid", fgColor="16324F")
            ws["A1"].font = Font(bold=True, size=15, color="FFFFFF")
            ws.row_dimensions[1].height = 28
            ws.append(["Snapshot — edit records in eMS, not this export."])
            ws.merge_cells(f"A2:{end}2")
            ws.append([headers[k] for k in keys])
            for col, key in enumerate(keys, 1):
                c = ws.cell(3, col)
                c.fill = PatternFill("solid", fgColor="137C80")
                c.font = Font(bold=True, color="FFFFFF")
                c.alignment = Alignment(wrap_text=True, vertical="center")
                ws.column_dimensions[get_column_letter(col)].width = 42 if key in ("description","action","verification","root_cause","prevention","lesson","attachments","reference") else 20
            ws.row_dimensions[3].height = 28
            for rec in matching_records(data, kind):
                values = {**rec, "attachments": "\n".join(rec["attachments"]),
                          "linked_feedback": ", ".join(r["id"] for r in data["records"] if r["punch_id"] == rec["id"])}
                ws.append([values[k] for k in keys])
                for cell in ws[ws.max_row]:
                    cell.data_type = "s"  # All user input remains text, never formulas.
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
            ws.freeze_panes = "C4"
            ws.auto_filter.ref = f"A3:{end}{max(ws.max_row, 3)}"
            ws.sheet_view.showGridLines = False
        buffer = BytesIO()
        wb.save(buffer)
        with Path(path).open("xb") as target:
            target.write(buffer.getvalue())
    finally:
        wb.close()
    return Path(path)
