"""Optional project tracking. Existing project metadata and Excel remain intact."""
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
import hashlib
import json
import os
import tempfile
from project_core import info_path

TRACKING_FILE = "eMS_Tracking.json"
STAGES = ("Solution", "Design", "Programming", "FAT", "On Site", "Handover")
STATUSES = ("In progress", "On hold", "Waiting handover", "Completed")
DUE_WINDOW = 14


@dataclass(frozen=True)
class Tracking:
    stage: str = ""
    status: str = ""
    due: str = ""

    def validate(self):
        if not all(isinstance(v,str) for v in (self.stage,self.status,self.due)):
            raise ValueError("Invalid project tracking file; existing data was not changed.")
        if self.stage not in ("", *STAGES) or self.status not in ("", *STATUSES):
            raise ValueError("Invalid project tracking stage or status.")
        if self.due:
            try:
                if date.fromisoformat(self.due).isoformat() != self.due:
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError("Invalid project tracking date.") from None
        return self

    @property
    def deadline(self):
        return date.fromisoformat(self.due) if self.due else None


def tracking_path(project):
    return info_path(project) / TRACKING_FILE


def read_tracking(project):
    """Return validated data and file fingerprint; missing tracking is unknown."""
    path = tracking_path(project)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return Tracking(), None
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ValueError("Invalid project tracking file; existing data was not changed.")
    values = (data.get("stage", ""), data.get("status", ""), data.get("due", ""))
    if not all(isinstance(v, str) for v in values):
        raise ValueError("Invalid project tracking file; existing data was not changed.")
    return Tracking(*values).validate(), hashlib.sha256(raw).hexdigest()


def save_tracking(project, tracking, expected_hash):
    """Write only the separate tracking record; refuse a stale/corrupt record."""
    tracking.validate()
    path = tracking_path(project)
    _, current_hash = read_tracking(project)
    if current_hash != expected_hash:
        raise ValueError("Project tracking was changed elsewhere. Reopen and try again.")
    fd, filename = tempfile.mkstemp(dir=path.parent, prefix=".ems-tracking-", suffix=".tmp")
    tmp = Path(filename)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"schema": 1, "stage": tracking.stage, "status": tracking.status,
                       "due": tracking.due}, handle, ensure_ascii=False, indent=2)
        _, current_hash = read_tracking(project)
        if current_hash != expected_hash:
            raise ValueError("Project tracking was changed elsewhere. Reopen and try again.")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def dashboard_summary(rows, today=None):
    """rows: (path, project metadata, Tracking); untracked projects aren't assumed active."""
    today = today or date.today()
    counts = {"total": len(rows), "active": 0, "due": 0, "handover": 0,
              "overdue": 0, "untracked": 0, "without_due": 0}
    stages = dict.fromkeys(STAGES, 0)
    deadlines = []
    for path, data, tracking in rows:
        if not tracking.status:
            counts["untracked"] += 1
            continue
        if tracking.status == "Completed":
            continue
        counts["active"] += tracking.status == "In progress"
        counts["handover"] += tracking.status == "Waiting handover"
        if tracking.stage:
            stages[tracking.stage] += 1
        if tracking.deadline is None:
            counts["without_due"] += 1
            continue
        deadline = tracking.deadline
        counts["overdue"] += deadline < today
        counts["due"] += today <= deadline <= today + timedelta(days=DUE_WINDOW)
        deadlines.append((deadline, path, data, tracking))
    deadlines.sort(key=lambda item: (item[0], str(item[2].get("Project Code", "")).casefold(), str(item[1])))
    return counts, stages, deadlines
