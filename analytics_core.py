"""Project-local plan and observed progress. No existing Excel or metadata is overwritten."""
from dataclasses import dataclass, asdict
from datetime import date, timedelta
from pathlib import Path
import hashlib
import json
import os
import tempfile
import uuid
from collections import defaultdict
from project_core import info_path, project_profile, GUIDE_PROFILE

PHASES = ("Solution","Procurement","Simulation","Mechanical","Electrical","Programming",
          "Workshop","Installation","I/O Check","Function Test","Trial","SAT","Handover")
SITE_PHASES = ("Installation","I/O Check","Function Test","Trial","SAT")
FILE = "eMS_Master_Schedule.json"
MAX_TASKS = 500
MAX_HISTORY = 3650
MAX_BYTES = 24 * 1024**2

def day(value):
    try:
        if not isinstance(value,str):raise ValueError()
        d=date.fromisoformat(value)
        if d.isoformat()!=value or not 2000<=d.year<=2100:raise ValueError()
        return d
    except (ValueError,TypeError):
        raise ValueError("Enter a valid date (YYYY-MM-DD), year 2000–2100.") from None

@dataclass(frozen=True)
class Task:
    id: str
    name: str
    phase: str
    area: str
    owner: str
    start: str
    finish: str
    weight: int
    def validate(self):
        if not all(isinstance(x,str) for x in (self.id,self.name,self.phase,self.area,self.owner,self.start,self.finish)):
            raise ValueError("Invalid schedule fields.")
        if not self.id or len(self.id)>64 or not self.name.strip() or len(self.name)>240 or len(self.area)>120 or len(self.owner)>120:
            raise ValueError("Enter a task name and valid task details.")
        if self.phase not in PHASES:raise ValueError("Select a valid project phase.")
        s,e=day(self.start),day(self.finish)
        if s>e:raise ValueError("Planned finish must not precede start.")
        if type(self.weight) is not int or not 1<=self.weight<=1000:raise ValueError("Task weight must be an integer from 1 to 1000.")
        return self

@dataclass(frozen=True)
class Snapshot:
    date: str
    progress: dict

@dataclass(frozen=True)
class Schedule:
    tasks: tuple=()
    history: tuple=()

def new_task(name,phase,area,owner,start,finish,weight):
    return Task(uuid.uuid4().hex,name,phase,area,owner,start,finish,weight).validate()

def schedule_path(project):
    info=info_path(project)
    folder=info.parent/("00.01_Master_Timeline" if project_profile(project)==GUIDE_PROFILE else "00.01. Planning")
    return folder/FILE

def validate(s):
    if len(s.tasks)>MAX_TASKS or len(s.history)>MAX_HISTORY:raise ValueError("Schedule exceeds the supported size.")
    ids=set()
    for t in s.tasks:
        t.validate()
        if t.id in ids:raise ValueError("Duplicate task ID.")
        ids.add(t.id)
    if s.tasks and (max(day(t.finish) for t in s.tasks)-min(day(t.start) for t in s.tasks)).days>3660:raise ValueError("Schedule span exceeds 10 years.")
    prior=None
    for item in s.history:
        d=day(item.date)
        if prior is not None and d<=prior:raise ValueError("Progress dates must be unique and ascending.")
        prior=d
        if not ids or not isinstance(item.progress,dict) or set(item.progress)!=ids:raise ValueError("Progress snapshot must include every task.")
        if any(type(x) is not int or not 0<=x<=100 for x in item.progress.values()):raise ValueError("Progress must be a whole percentage between 0 and 100.")
    return s

def read_schedule(project):
    p=schedule_path(project)
    try:
        with p.open("rb") as f:raw=f.read(MAX_BYTES+1)
    except FileNotFoundError:return Schedule(),None
    if len(raw)>MAX_BYTES:raise ValueError("Schedule file exceeds size limit.")
    try:
        d=json.loads(raw)
        if not isinstance(d,dict) or d.get("schema")!=1:raise ValueError("Invalid schedule schema.")
        if not isinstance(d["tasks"],list) or not isinstance(d["history"],list):raise ValueError("Invalid schedule contents.")
        s=Schedule(tuple(Task(**t) for t in d["tasks"]),tuple(Snapshot(**x) for x in d["history"]))
        validate(s)
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        raise ValueError("Invalid schedule file; existing data was not changed.") from exc
    return s,hashlib.sha256(raw).hexdigest()

def save_schedule(project,s,expected_hash):
    validate(s)
    p=schedule_path(project)
    p.parent.mkdir(exist_ok=True)
    lock=p.with_suffix(".lock")
    try:lock.mkdir()
    except FileExistsError:raise ValueError("Schedule is being saved; retry after the other user finishes.") from None
    temp=None
    try:
        old,hash_value=read_schedule(project)
        if hash_value!=expected_hash:raise ValueError("Schedule changed elsewhere. Reopen before saving.")
        # Baseline is immutable after the first observation. No silently recalculated history.
        if old.history and old.tasks!=s.tasks:raise ValueError("Baseline is locked after recording progress.")
        if old.history:
            # Only append dates or correct latest same-day snapshot. Earlier history must remain.
            if len(s.history)<len(old.history) or s.history[:len(old.history)-1]!=old.history[:-1]:
                raise ValueError("Earlier progress history cannot be changed.")
            n=len(old.history)-1
            if s.history[n].date!=old.history[n].date or (len(s.history)>len(old.history) and s.history[n]!=old.history[n]):
                raise ValueError("Earlier progress history cannot be changed.")
        raw=json.dumps({"schema":1,"tasks":[asdict(t) for t in s.tasks],"history":[asdict(x) for x in s.history]},ensure_ascii=False,indent=2).encode()
        if len(raw)>MAX_BYTES:raise ValueError("Schedule file exceeds size limit.")
        fd,tempname=tempfile.mkstemp(dir=p.parent,prefix=".ems-schedule-",suffix=".tmp")
        temp=Path(tempname)
        with os.fdopen(fd,"wb") as f:f.write(raw)
        if read_schedule(project)[1]!=expected_hash:raise ValueError("Schedule changed elsewhere. Reopen before saving.")
        os.replace(temp,p)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)
        lock.rmdir()
    return hashlib.sha256(raw).hexdigest()

def record_progress(s,when,values,today=None):
    d=day(when)
    if d>(today or date.today()):raise ValueError("Progress date cannot be in the future.")
    current=Snapshot(when,dict(values))
    if s.history and when<s.history[-1].date:raise ValueError("Progress date cannot precede the latest snapshot.")
    history=s.history[:-1]+(current,) if s.history and when==s.history[-1].date else s.history+(current,)
    return validate(Schedule(s.tasks,history))

def planned(t,asof):
    start,finish=day(t.start),day(t.finish)
    if asof<start:return 0.0
    if asof>=finish:return 100.0
    return 100*((asof-start).days+1)/((finish-start).days+1)

def weighted(tasks,values):
    tasks=tuple(tasks)
    if not tasks:return None
    return sum(t.weight*values[t.id] for t in tasks)/sum(t.weight for t in tasks)

def progress_summary(s,today=None):
    today=today or date.today()
    latest=s.history[-1] if s.history else None
    asof=day(latest.date) if latest else today
    values=latest.progress if latest else None
    plan={t.id:planned(t,asof) for t in s.tasks}
    phases=[]
    for phase in PHASES:
        tasks=[t for t in s.tasks if t.phase==phase]
        if tasks:phases.append((phase,weighted(tasks,plan),weighted(tasks,values) if values is not None else None))
    actual=weighted(s.tasks,values) if values is not None else None
    target=weighted(s.tasks,plan)
    overdue=[];due=[]
    if values is not None:
        for t in s.tasks:
            if values[t.id]>=100:continue
            if day(t.finish)<asof:overdue.append(t)
            elif day(t.finish)<=asof+timedelta(days=14):due.append(t)
    return {"asof":asof,"plan":target,"actual":actual,"gap":None if actual is None or target is None else actual-target,
            "phases":phases,"overdue":sorted(overdue,key=lambda t:t.finish),"due":sorted(due,key=lambda t:t.finish),
            "has_actual":latest is not None,"history_count":len(s.history)}

def curves(s,today=None,limit=100):
    if not s.tasks:return [],[]
    today=today or date.today()
    start=min(day(t.start) for t in s.tasks)
    end=max(day(t.finish) for t in s.tasks)
    if s.history:
        start=min(start,day(s.history[0].date));end=max(end,day(s.history[-1].date))
    span=(end-start).days
    step=max(1,(span+max(2,limit)-2)//(max(2,limit)-1))
    dates=sorted(set([start+timedelta(days=i) for i in range(0,span+1,step)]+[end]+[day(t.start) for t in s.tasks]+[day(t.finish) for t in s.tasks]))
    # Actual points are observations only; no forecast or fabricated historical values.
    plan=[(d,weighted(s.tasks,{t.id:planned(t,d) for t in s.tasks})) for d in dates]
    actual=[(day(x.date),weighted(s.tasks,x.progress)) for x in s.history]
    return plan,actual

def site_matrix(s):
    if not s.history:return [],[]
    tasks=[t for t in s.tasks if t.phase in SITE_PHASES]
    areas=sorted({t.area.strip() or "—" for t in tasks},key=str.casefold)
    vals=s.history[-1].progress
    matrix=[(a,[weighted([t for t in tasks if (t.area.strip() or "—")==a and t.phase==ph],vals) for ph in SITE_PHASES]) for a in areas]
    return SITE_PHASES,matrix

def punch_summary(project):
    """Use the actual register, never infer a zero from a missing or unsupported register."""
    if project_profile(project)!=GUIDE_PROFILE:return None
    from site_collaboration import read_collaboration, counts
    d,rev=read_collaboration(project)
    if rev is None:return None
    groups=defaultdict(lambda:[0,0])
    for r in d["records"]:
        if r["kind"]!="PL":continue
        groups[r["team"] or "Unassigned"][r["status"]!="Closed"]+=1
    return counts(d)["PL"],sorted(((k,v[0],v[1]) for k,v in groups.items()),key=lambda r:(-r[2],r[0]))
