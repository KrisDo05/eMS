from pathlib import Path
import json, re, os, shutil, tempfile
from folder_standard import GUIDE_TREE, GUIDE_PROFILE, LEGACY_PROFILE, GUIDE_INFO, LEGACY_INFO, GUIDE_SITE, LEGACY_SITE, release_subfolders, normalize_fluid_systems, fluid_subfolders
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

VERSION = "3.2.0"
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
SITE_FEEDBACK = "Site Feedback & Technical Study"
FEEDBACK_SUBFOLDERS = ("Evidence", "Technical Study", "Lessons Learned")

def site_subfolders(profile):
    return SITE_SUBFOLDERS + ((SITE_FEEDBACK,) if profile == GUIDE_PROFILE else ())

def profile_tree(profile):
    if profile == LEGACY_PROFILE:
        return {p: [f"{p[:2]}.{i:02d}. {c}" for i,c in enumerate(cs)] for p,cs in TREE.items()}
    if profile == GUIDE_PROFILE:
        return {p: list(cs) for p,cs in GUIDE_TREE.items()}
    raise ValueError("Unknown folder standard")

def info_path(project):
    project = Path(project)
    matches = [project / rel for rel in (LEGACY_INFO, GUIDE_INFO) if (project / rel / "project.json").is_file()]
    if len(matches) != 1:
        raise ValueError("Project metadata is missing or ambiguous; select the correct eMS project folder.")
    return matches[0]

def project_profile(project):
    return LEGACY_PROFILE if info_path(project).relative_to(project).as_posix() == LEGACY_INFO else GUIDE_PROFILE

def site_management_path(project):
    return Path(project) / (LEGACY_SITE if project_profile(Path(project)) == LEGACY_PROFILE else GUIDE_SITE)

def ensure_site_management(project):
    management = site_management_path(project)
    profile = project_profile(Path(project))
    for child in site_subfolders(profile):
        (management / child).mkdir(parents=True, exist_ok=True)
    if profile == GUIDE_PROFILE:
        for child in FEEDBACK_SUBFOLDERS:
            (management / SITE_FEEDBACK / child).mkdir(parents=True, exist_ok=True)
    return management

def project_metadata(project):
    data = json.loads((info_path(project) / "project.json").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data.get("Project Code"):
        raise ValueError("Invalid project metadata")
    return data

def scan_projects(root):
    """Discover existing projects without writing or rebuilding anything."""
    root = Path(root)
    if not root.is_dir():
        return [], []
    paths = [root] if any((root / i / "project.json").is_file() for i in (LEGACY_INFO, GUIDE_INFO)) else sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".ems-"))
    projects, warnings = [], []
    for p in paths:
        if not any((p / i / "project.json").is_file() for i in (LEGACY_INFO, GUIDE_INFO)):
            continue
        try:
            projects.append((p, project_metadata(p)))
        except (OSError, ValueError) as exc:
            warnings.append(f"{p.name}: {exc}")
    return projects, warnings

FIELDS = ["Customer Code","Project Release Code","Project Name","Customer Name","Factory","Plant","Line","Project Manager","Location"]
def safe(s):
    if not s or re.search(r'[<>:"/\\|?*\x00-\x1f]', s) or s.endswith((".", " ")) or s in (".", ".."):
        raise ValueError("Invalid Windows folder name")
    if re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", s.split(".")[0]):
        raise ValueError("Reserved Windows folder name")
    return s

def project_code(data):
    if any(not isinstance(data.get(k), str) or not data[k].strip() for k in FIELDS):
        raise ValueError("Complete every required field")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", data["Customer Code"]) or not re.fullmatch(r"[0-9]{4}", data["Project Release Code"]):
        raise ValueError("Use a customer code (letters, digits, dot, dash, underscore) and four-digit release code")
    if data["Customer Code"].endswith("."):
        raise ValueError("Customer code cannot end with a dot")
    return data["Customer Code"].upper()+"."+data["Project Release Code"]

def validate_destination(root, data):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("Select an existing storage folder")
    code = project_code(data)
    folder = root / safe(code+" - "+data["Project Name"])
    if any(p.name.casefold().startswith((code+" - ").casefold()) for p in root.iterdir()):
        raise ValueError("Project code already exists")
    return folder

def write_info(info, data, code, profile):
    wb = Workbook()
    ws = wb.active
    ws.title = "Project Info"
    ws.append(["eMS | PROJECT INFORMATION",""])
    ws.merge_cells("A1:B1")
    ws.append(["Project Code",code])
    for k in FIELDS: ws.append([k,data[k]])
    ws.append(["Folder Standard", profile])
    for k in ("Customer Master Code","Factory Code","Plant Code","Line Code","Cell Code","Cell Name","Station Code","Station Name","Location Reference","Fluid Power Systems","Software Environments"):
        if data.get(k): ws.append([k,data[k]])
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 70
    ws["A1"].fill = PatternFill("solid",fgColor="16324F")
    ws["A1"].font = Font(color="FFFFFF",bold=True,size=14)
    ws.freeze_panes = "B3"
    ws.sheet_view.showGridLines = False
    for row in ws.iter_rows(min_row=2):
        row[0].font = Font(bold=True,color="16324F")
        row[1].data_type = "s"
        row[1].alignment = Alignment(wrap_text=True)
    wb.save(info / (code+"_Project_Info.xlsx"))
    wb.close()
    (info / "project.json").write_text(json.dumps({**data,"Project Code":code,"Folder Standard":profile},ensure_ascii=False,indent=2),encoding="utf-8")

def create_project(root, data, profile=LEGACY_PROFILE, include_templates=True, simulations=(), cad_environments=(), fluid_systems=(), software_environments=()):
    """Create in a private staging folder first, then publish without modifying existing projects."""
    from master_templates import populate_templates
    from simulation_core import add_environments, normalize
    from cad_core import normalize as normalize_cad, add_environments as add_cad
    from software_core import normalize_selections, add_environments as add_software, INFO as SOFTWARE_INFO
    software_environments=normalize_selections(software_environments)
    if software_environments and profile!=GUIDE_PROFILE:
        raise ValueError("Software environments require the eMS guide project standard.")
    if software_environments:
        data={**data,"Software Environments":"; ".join(f"{s.template.software} ({s.template.target})" + (f" — {s.version}" if s.version else "") for s in software_environments)}
    simulations=normalize(simulations)
    cad_environments=normalize_cad(cad_environments)
    fluid_systems=normalize_fluid_systems(fluid_systems)
    if fluid_systems and profile!=GUIDE_PROFILE:
        raise ValueError("Fluid power selection requires the eMS guide project standard.")
    if fluid_systems:
        data={**data,"Fluid Power Systems":", ".join(fluid_systems)}
    if cad_environments and profile != GUIDE_PROFILE:
        raise ValueError("CAD environments require the eMS guide project standard.")
    if simulations and profile!=GUIDE_PROFILE:
        raise ValueError("Simulation environments require the Rev.02 team-guide project standard.")
    root = Path(root)
    folder = validate_destination(root, data)
    for selection in software_environments:
        base=folder/selection.template.relative
        if any(len(str(base/rel))>240 for rel in (*selection.template.folders,SOFTWARE_INFO)):
            raise ValueError("Software folder path is too long. Shorten the project or template path.")
    code = project_code(data)
    structure = profile_tree(profile)
    lock = root / (".ems-create-"+code+".lock")
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Project creation already in progress. Check for a stale lock before retrying.")
    staged = None
    try:
        validate_destination(root, data)
        staged = Path(tempfile.mkdtemp(prefix=".ems-stage-",dir=root))
        for parent, children in structure.items():
            (staged / parent).mkdir()
            for child in children:
                (staged / parent / child).mkdir()
                for stage in release_subfolders(profile,parent,child)+fluid_subfolders(profile,parent,child,fluid_systems):
                    (staged / parent / child / stage).mkdir()
        info = staged / (LEGACY_INFO if profile == LEGACY_PROFILE else GUIDE_INFO)
        write_info(info, data, code, profile)
        ensure_site_management(staged)
        if simulations: add_environments(staged,simulations)
        if cad_environments: add_cad(staged,cad_environments)
        if software_environments: add_software(staged,software_environments)
        if include_templates:
            populate_templates(staged, profile, code)
            if profile == GUIDE_PROFILE:
                from site_feedback import ensure_feedback_register
                ensure_feedback_register(staged)
        validate_destination(root, data)
        staged.rename(folder)
        return folder
    finally:
        if staged is not None and staged.exists():
            shutil.rmtree(staged)
        lock.rmdir()

def save_preferences(**changes):
    """Retain unknown settings and replace atomically."""
    try:
        current = json.loads(CONFIG.read_text(encoding="utf-8"))
    except FileNotFoundError:
        current = {}
    if not isinstance(current, dict):
        raise ValueError("Invalid settings file; back it up before changing storage.")
    current.update(changes)
    fd, filename = tempfile.mkstemp(dir=CONFIG.parent,prefix=".ems-settings-",suffix=".json")
    tmp = Path(filename)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as handle:
            json.dump(current,handle,ensure_ascii=False,indent=2)
        os.replace(tmp,CONFIG)
    finally:
        tmp.unlink(missing_ok=True)


def save_settings(root):
    save_preferences(root=str(root))

def load_language():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        value = data.get("language", "en") if isinstance(data, dict) else "en"
        return value if value in ("en", "vi") else "en"
    except (OSError, ValueError):
        return "en"

def save_language(language):
    if language not in ("en", "vi"):
        raise ValueError("Unsupported language")
    save_preferences(language=language)



def load_appearance():
    try:
        data=json.loads(CONFIG.read_text(encoding="utf-8"))
        value=data.get("appearance","light") if isinstance(data,dict) else "light"
        return value if value in ("light","dark") else "light"
    except (OSError,ValueError):
        return "light"

def save_appearance(value):
    if value not in ("light","dark"):
        raise ValueError("Unsupported appearance")
    save_preferences(appearance=value)
