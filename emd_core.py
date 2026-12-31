"""Lean eMD bridge. No remote credentials, browser engine or catalog data are stored."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4
import json
import re
import shutil
import tempfile
import zipfile

from openpyxl import load_workbook
import project_core

MAX_FILE = 32 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_ROWS = 20000
HEADERS = ("STT","TÊN VẬT TƯ","THÔNG SỐ","MÃ VẬT TƯ","MÃ VẬT LIỆU","ĐV","SL","VL","KL","HÃNG SX","GHI CHÚ","ĐƠN GIÁ","THÀNH TIỀN","Leadtimes","Cần hàng")
DMVT_ERROR = "Choose an eMD Excel export with DMVT and Data sheets."
GUIDE_BOM = "08_ELE/08.07_BOM"
LEGACY_BOM = "06. ELEC/06.03. BOM"


def normalize_url(value):
    """A deliberate HTTPS address, never credentials or tokens."""
    value = str(value).strip()
    if not value:
        return ""
    if len(value)>2048 or any(ch.isspace() or ord(ch)<32 for ch in value) or "\\" in value:
        raise ValueError("Enter a valid HTTPS eMD address.")
    try:
        u=urlsplit(value)
        if (u.scheme.lower()!="https" or not u.hostname or u.username is not None
                or u.password is not None or u.query or u.fragment):
            raise ValueError()
        if u.port is not None and not 1<=u.port<=65535:
            raise ValueError()
    except (ValueError,UnicodeError):
        raise ValueError("Enter a valid HTTPS eMD address.") from None
    return value


def load_url():
    try:
        settings=json.loads(project_core.CONFIG.read_text(encoding="utf-8"))
        return normalize_url(settings.get("emd_url","")) if isinstance(settings,dict) else ""
    except (OSError,ValueError,TypeError):
        return ""


def save_url(url):
    url=normalize_url(url)
    project_core.save_preferences(emd_url=url)
    return url


def _text(value):
    if value is None:return ""
    if isinstance(value, bool):return str(value)
    return str(value).strip()


def _decimal(value,positive=False):
    if isinstance(value,bool) or value is None or not isinstance(value,(int,float,Decimal)):
        raise ValueError("BOM quantity or unit price is invalid.")
    try:
        d=Decimal(str(value))
    except InvalidOperation:
        raise ValueError("BOM quantity or unit price is invalid.") from None
    if not d.is_finite() or d<0 or (positive and d==0) or d>Decimal("1000000000000000"):
        raise ValueError("BOM quantity or unit price is invalid.")
    return d


@dataclass(frozen=True)
class Line:
    item:str
    group:str
    name:str
    code:str
    brand:str
    unit:str
    qty:Decimal
    price:Decimal|None

    @property
    def amount(self):
        return self.qty*self.price if self.price is not None else None


@dataclass(frozen=True)
class Preview:
    filename:str
    content:bytes
    digest:str
    project_code:str
    source_title:str
    groups:int
    lines:tuple[Line,...]

    @property
    def priced(self):return sum(x.price is not None for x in self.lines)
    @property
    def missing_codes(self):return sum(not x.code for x in self.lines)
    @property
    def subtotal(self):return sum((x.amount for x in self.lines if x.amount is not None),Decimal(0))


def preview_file(path):
    path=Path(path)
    if path.suffix.lower()!=".xlsx":
        raise ValueError(DMVT_ERROR)
    with path.open("rb") as f:
        content=f.read(MAX_FILE+1)
    if len(content)>MAX_FILE:
        raise ValueError("BOM workbook exceeds the 32 MiB import limit.")
    return preview_bytes(content,path.name)


def preview_bytes(content,filename):
    """Read only the eMD DMVT header and material rows. Never save with openpyxl."""
    if len(content)>MAX_FILE:
        raise ValueError("BOM workbook exceeds the 32 MiB import limit.")
    try:
        with zipfile.ZipFile(BytesIO(content)) as z:
            files=z.infolist()
            if (len(files)>4096 or sum(x.file_size for x in files)>MAX_EXPANDED
                or any("vbaproject" in x.filename.casefold() for x in files)):
                raise ValueError("BOM workbook is too large or contains macros.")
        wb=load_workbook(BytesIO(content),read_only=True,data_only=False,keep_links=False)
    except ValueError:raise
    except Exception as exc:raise ValueError(DMVT_ERROR) from exc
    try:
        if not {"DMVT","Data"}.issubset(wb.sheetnames):
            raise ValueError(DMVT_ERROR)
        ws=wb["DMVT"]
        # Do not trust the XML's declared sheet dimensions; read the bounded range.
        if ws.max_row and ws.max_row>MAX_ROWS+60:
            raise ValueError("BOM exceeds the 20,000-row import limit.")
        header=next(ws.iter_rows(min_row=6,max_row=6,max_col=15,values_only=True),())
        if tuple(_text(x).casefold() for x in header)!=tuple(x.casefold() for x in HEADERS):
            raise ValueError(DMVT_ERROR)
        value=ws["C3"].value
        if not isinstance(value,str) or value.startswith("=") or len(value)>500:
            raise ValueError("BOM is missing its eMD project code.")
        code,sep,_=value.partition(" - ")
        code=code.strip()
        if not sep or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}",code):
            raise ValueError("BOM is missing its eMD project code.")
        rows=[];group="";groups=0; current_id=""; ended=False
        for row in ws.iter_rows(min_row=7,max_row=MAX_ROWS+7,max_col=15,values_only=True):
            no=_text(row[0])
            if no.casefold() in ("tổng","tổng cộng","total"):
                ended=True;break
            if not no and not any(x is not None for x in row):continue
            if re.fullmatch(r"[0-9]+",no):
                group=_text(row[1]);current_id=no
                if not group:raise ValueError("BOM contains an incomplete material group.")
                groups+=1;continue
            if not re.fullmatch(r"[0-9]+\.[0-9]+",no) or not group or no.split(".",1)[0]!=current_id:
                raise ValueError("BOM contains an invalid group or material row.")
            if not _text(row[1]):
                raise ValueError("BOM contains a material without a name.")
            price=None if row[11] in (None,"") else _decimal(row[11])
            rows.append(Line(no,group,_text(row[1]),_text(row[3]),_text(row[9]),_text(row[5]),_decimal(row[6],True),price))
            if len(rows)>MAX_ROWS:raise ValueError("BOM exceeds the 20,000-row import limit.")
        if not ended or not rows or not groups:
            raise ValueError("BOM has no complete material list or total row.")
        return Preview(Path(filename).name,content,sha256(content).hexdigest(),code,value,groups,tuple(rows))
    except ValueError:raise
    except Exception as exc:raise ValueError(DMVT_ERROR) from exc
    finally:wb.close()


def valid_revision(value):
    value=str(value).strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9_.-]{0,23}",value) or value.endswith("."):
        raise ValueError("Enter a revision of up to 24 letters, digits, dots, dashes or underscores.")
    return value


def bom_path(project):
    project=Path(project)
    profile=project_core.project_profile(project)
    root=project/(LEGACY_BOM if profile==project_core.LEGACY_PROFILE else GUIDE_BOM)
    # Never repair, infer or redirect an existing project folder tree.
    actual=root.resolve()
    if not root.is_dir() or not actual.is_relative_to(project.resolve()):
        raise ValueError("Electrical BOM folder is missing or outside the selected project.")
    return root


def bridge_path(project):
    root=bom_path(project)
    bridge=root/"eMD"
    if bridge.is_symlink() or (bridge.exists() and (not bridge.is_dir() or not bridge.resolve().is_relative_to(root.resolve()))):
        raise ValueError("eMD BOM archive is not a valid project folder.")
    return bridge


def check_project(project,preview):
    data=project_core.project_metadata(Path(project))
    code=str(data["Project Code"]).strip()
    if code.casefold()!=preview.project_code.casefold():
        raise ValueError("BOM project code does not match the selected eMS project.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}",code):
        raise ValueError("Invalid project code in project metadata.")
    project_core.safe(code)
    return code


def _read_receipt(directory):
    source=directory/"manifest.json"
    if source.is_symlink() or not source.is_file() or source.stat().st_size>32768:
        raise ValueError("Invalid eMD receipt.")
    raw=json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(raw,dict) or raw.get("schema")!=1:
        raise ValueError("Invalid eMD receipt.")
    rev=valid_revision(raw["revision"])
    if not re.fullmatch(r"[a-f0-9]{64}",raw["sha256"]):raise ValueError("Invalid eMD receipt.")
    name=raw["file"]
    if not isinstance(name,str) or Path(name).name!=name or "\\" in name or Path(name).suffix.lower()!=".xlsx":
        raise ValueError("Invalid eMD receipt.")
    if not all(isinstance(raw[k],int) and 0<=raw[k]<=MAX_ROWS for k in ("lines","priced","groups","missing_codes")):
        raise ValueError("Invalid eMD receipt.")
    if raw["priced"]>raw["lines"] or raw["missing_codes"]>raw["lines"]:raise ValueError("Invalid eMD receipt.")
    if len(str(raw["subtotal"]))>60 or not Decimal(raw["subtotal"]).is_finite():raise ValueError("Invalid eMD receipt.")
    datetime.fromisoformat(raw["imported_at"])
    workbook=directory/name
    available=workbook.is_file() and not workbook.is_symlink() and workbook.resolve().is_relative_to(directory.resolve())
    return {**raw,"revision":rev,"path":workbook,"available":available}


def history(project):
    bridge=bridge_path(project)
    if not bridge.exists():return [],0
    result=[];warnings=0
    code=str(project_core.project_metadata(project)["Project Code"])
    for entry in bridge.iterdir():
        if entry.name.startswith(".") or not entry.is_dir() or entry.is_symlink():continue
        try:
            record=_read_receipt(entry)
            if str(record.get("project_code","")).casefold()!=code.casefold():raise ValueError("Wrong project receipt.")
            result.append(record)
        except (ValueError,OSError,KeyError,TypeError,InvalidOperation):warnings+=1
    return sorted(result,key=lambda r:r["imported_at"],reverse=True),warnings


def import_bom(project,preview,revision):
    """Publish exact source bytes and a small receipt as one new immutable snapshot."""
    code=check_project(project,preview)
    revision=valid_revision(revision)
    # Fresh confirmation of content integrity and project binding.
    if sha256(preview.content).hexdigest()!=preview.digest:
        raise ValueError("BOM preview changed. Select the workbook again.")
    bridge=bridge_path(project)
    bridge.mkdir(exist_ok=True)
    lock=bridge/".import.lock"
    try:lock.mkdir()
    except FileExistsError:raise ValueError("Another eMD BOM import is active. Refresh and retry.") from None
    staged=None
    try:
        records,warnings=history(project)
        if any(x["sha256"]==preview.digest and x["available"] for x in records):
            raise ValueError("This exact BOM is already archived for this project.")
        if any(x["revision"]==revision for x in records):
            raise ValueError("This revision already exists. Enter a new revision.")
        if warnings:
            raise ValueError("Some eMD archive receipts are invalid. Review the archive before importing.")
        now=datetime.now(timezone.utc)
        stamp=now.strftime("%Y%m%dT%H%M%SZ")
        name=f"{code}_eMD_BOM_{revision}.xlsx"
        final=bridge/f"{revision}_{stamp}_{uuid4().hex[:8]}"
        manifest={"schema":1,"project_code":code,"source_title":preview.source_title,"source_name":preview.filename,
                  "file":name,"revision":revision,"sha256":preview.digest,"imported_at":now.isoformat(timespec="microseconds"),
                  "lines":len(preview.lines),"groups":preview.groups,"priced":preview.priced,
                  "missing_codes":preview.missing_codes,"subtotal":str(preview.subtotal)}
        staged=Path(tempfile.mkdtemp(prefix=".staging-",dir=bridge))
        (staged/name).write_bytes(preview.content)
        (staged/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
        staged.rename(final)
        return _read_receipt(final)
    finally:
        if staged is not None and staged.exists():shutil.rmtree(staged)
        lock.rmdir()


def verify_archived(record):
    """Check for missing/edited snapshots before presenting the archived file."""
    p=Path(record["path"])
    if not record["available"] or not p.is_file() or p.is_symlink():
        raise ValueError("Archived BOM workbook is missing.")
    with p.open("rb") as f:
        content=f.read(MAX_FILE+1)
    if len(content)>MAX_FILE or sha256(content).hexdigest()!=record["sha256"]:
        raise ValueError("Archived BOM differs from its imported checksum.")
    return p
