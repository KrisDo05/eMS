"""Cross-team software library and non-destructive project folder plans.

Templates are eMS storage conventions, not vendor-native project generators.
A project receives a snapshot of the selected template, not a live link.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import json
import os
import re
import tempfile

INFO = "Software_Info.json"
SCHEMA = "eMS-Software-Library-1"
CATALOG_REVISION = 2
TARGETS = {
    "SIM": ("05_SIM",),
    "LAYOUT / 2D": ("06_LAYOUT", "06.01_2D"),
    "LAYOUT / 3D": ("06_LAYOUT", "06.02_3D"),
    "MEC / 3D": ("07_MEC", "07.03_3D"),
    "MEC / 2D": ("07_MEC", "07.04_2D"),
    "MEC / Fluid Power": ("07_MEC", "07.05_Fluid_Power"),
    "ELE / Design": ("08_ELE", "08.03_Design"),
    "PROG / PLC": ("09_PROG", "09.01_PLC"),
    "PROG / HMI": ("09_PROG", "09.02_HMI"),
    "PROG / Robot": ("09_PROG", "09.03_Robot"),
    "PROG / SCADA": ("09_PROG", "09.04_SCADA"),
    "PROG / Vision": ("09_PROG", "09.05_Vision"),
    "PROG / AGV-AMR": ("09_PROG", "09.06_AGV_AMR"),
}
TEAMS = ("SIM", "LAYOUT", "MEC", "ELE", "PROG")
OLD_MEC = {"MEC / 3D": ("07_MEC", "07.01_3D_Design"),
           "MEC / 2D": ("07_MEC", "07.03_Manufacturing_And_Assembly_Drawings")}
OLD_ELE = {"ELE / Design": ("08_ELE", "08.01_Electrical_Schematics_And_Panel")}
# Optional destination on older projects can be absent; never recreate/rename it.
def component(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 48
            or value != value.strip() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value)
            or value.endswith(".") or re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",value.split(".")[0])
            or value.casefold() == INFO.casefold()):
        raise ValueError("Use short Windows-safe folder names (letters, numbers, underscore, dash, dot; max 48).")
    return value

def _text(value, limit):
    if (not isinstance(value,str) or not value.strip() or len(value)>limit
            or any(ord(c)<32 for c in value)):
        raise ValueError("Enter a valid software name.")
    return value.strip()

def normalize_folders(paths):
    if not isinstance(paths,(list,tuple)) or len(paths)>250:
        raise ValueError("A software template may contain up to 250 folder paths.")
    nodes={}
    explicit=set()
    for raw in paths:
        if not isinstance(raw,str):
            raise ValueError("Invalid folder path.")
        parts=tuple(raw.strip().replace("\\","/").split("/"))
        if not 1<=len(parts)<=6 or len("/".join(parts))>160:
            raise ValueError("Keep folder paths to 6 levels and 160 characters.")
        parts=tuple(component(p) for p in parts)
        full=tuple(p.casefold() for p in parts)
        if full in explicit:
            raise ValueError("Duplicate folder path in template.")
        explicit.add(full)
        for i in range(1,len(parts)+1):
            branch=parts[:i]
            key=tuple(p.casefold() for p in branch)
            if key in nodes and nodes[key]!=branch:
                raise ValueError("Folder names conflict (Windows ignores letter case).")
            nodes[key]=branch
    if len(nodes)>250:
        raise ValueError("A software template may contain up to 250 folder paths.")
    return tuple("/".join(p) for p in sorted(nodes.values(),key=lambda p:tuple(x.casefold() for x in p)))

@dataclass(frozen=True)
class Template:
    software: str
    target: str
    folder: str
    folders: tuple = ()
    description: str = ""

    @property
    def team(self):
        return self.target.split(" / ")[0]
    @property
    def key(self):
        return (self.target,self.folder.casefold())
    @property
    def root_name(self):
        return "05.01_"+self.folder if self.target=="SIM" else self.folder
    @property
    def relative(self):
        return Path(*TARGETS[self.target])/self.root_name
    def validate(self):
        if self.target not in TARGETS:
            raise ValueError("Select a supported team destination.")
        name=_text(self.software,80)
        if not isinstance(self.description,str) or len(self.description)>500 or any(ord(c)<32 and c not in "\n\t" for c in self.description):
            raise ValueError("Description is limited to 500 characters.")
        return Template(name,self.target,component(self.folder),normalize_folders(self.folders),self.description.strip())

def normalize_version(value):
    # An empty string means unknown, never an assumed installed or latest version.
    if not isinstance(value,str) or len(value)>80 or any(ord(c)<32 for c in value):
        raise ValueError("Enter a valid version (up to 80 characters), or leave it blank.")
    return value.strip()

@dataclass(frozen=True)
class Selection:
    template: Template
    version: str = ""
    def validate(self):
        return Selection(self.template.validate(),normalize_version(self.version))

def version_key(template):
    return template.team,template.software.casefold()

def known_versions(selections):
    versions={}
    for s in selections:
        if not s.version:continue
        key=version_key(s.template)
        if key in versions and versions[key].casefold()!=s.version.casefold():
            raise ValueError("Use one version for the same software within a team.")
        versions.setdefault(key,s.version)
    return versions

def normalize_templates(templates):
    result=[]; keys=set(); software=set()
    for item in templates:
        if not isinstance(item,Template):
            raise ValueError("Invalid software template.")
        item=item.validate()
        name_key=(item.target,item.software.casefold())
        if item.key in keys or name_key in software:
            raise ValueError("Software or folder already exists at this team destination.")
        keys.add(item.key); software.add(name_key); result.append(item)
    return result

def normalize_selections(selections):
    result=[]
    for s in selections:
        if not isinstance(s,Selection):
            raise ValueError("Invalid software selection.")
        result.append(s.validate())
    normalize_templates([s.template for s in result])
    versions=known_versions(result)
    return [Selection(s.template,s.version or versions.get(version_key(s.template),"")) for s in result]

def base_templates():
    """The original 93 entries shipped in v2.5.0–v2.5.4; keep IDs unchanged."""
    from cad_core import CATALOG as cad
    from simulation_core import CATALOG as simulation
    presets=[]
    def add(target,name,folder,paths=(),desc=""):
        presets.append(Template(name,target,folder,tuple(paths),desc))
    for name,(folder,sections) in simulation.items():
        add("SIM",name,folder,tuple(f"{i:02d}_{section}" for i,section in enumerate(sections.split(),1))+("99_Backup",),
            "Simulation inputs, native project, validation and export. Keep the native software project structure intact.")
    for name,(folder,scopes) in cad.items():
        for scope in scopes:
            add("MEC / "+scope,name,folder,(),
                "Store native CAD models or drawings. Keep linked assemblies and drawing references together.")
            add("LAYOUT / "+scope,name,folder,(),
                "Store native layout design files and linked models.")
    for name,folder in (("EPLAN Electric P8","EPLAN"),("EPLAN Pro Panel","ProPanel"),("AutoCAD Electrical","AutoCAD_Electrical"),
                        ("SOLIDWORKS Electrical","SolidWorks_Electrical"),("SEE Electrical","SEE_Electrical"),("WSCAD","WSCAD")):
        add("ELE / Design",name,folder,("Project","Library","Backup"),"Native electrical design project, resources and backups.")
    for name,folder in (("FluidSIM","FluidSIM"),("Automation Studio","Automation_Studio")):
        add("MEC / Fluid Power",name,folder,("Project","Library"),"Native pneumatic, hydraulic and vacuum circuit design files.")
    for target, rows, scopes in (
        ("PROG / PLC", (("Siemens TIA Portal","TIA_Portal"),("Rockwell Studio 5000","Studio5000"),("Mitsubishi GX Works2","GX_Works2"),("Mitsubishi GX Works3","GX_Works3"),("Beckhoff TwinCAT","TwinCAT"),("Omron Sysmac Studio","Sysmac"),("Inovance AutoShop","AutoShop"),("LS XG5000","XG5000"),("CODESYS","CODESYS"),("Bosch Rexroth ctrlX","ctrlX")),("Project","Library","Backup")),
        ("PROG / HMI",(("Siemens WinCC","WinCC"),("FactoryTalk View","FactoryTalk_View"),("Pro-face GP-Pro EX","GP_Pro_EX"),("Weintek EasyBuilder Pro","EasyBuilder"),("Mitsubishi GT Works3","GT_Works3")),("Project","Resources","Backup")),
        ("PROG / Robot",(("ABB RobotStudio","RobotStudio"),("FANUC ROBOGUIDE","ROBOGUIDE"),("KUKA WorkVisual","WorkVisual"),("Yaskawa MotoSim","MotoSim"),("Kawasaki K-ROSET","K_ROSET"),("Universal Robots URSim","URSim")),("Project","Programs","Backup")),
        ("PROG / SCADA",(("Siemens WinCC","WinCC"),("Ignition","Ignition"),("AVEVA System Platform","AVEVA"),("FactoryTalk View","FactoryTalk_View")),("Project","Tags","Backup")),
        ("PROG / Vision",(("Cognex In-Sight Explorer","InSight"),("Cognex DataMan Setup Tool","DataMan"),("Keyence VisionEditor","VisionEditor"),("MVTec HALCON","HALCON")),("Project","Images","Backup")),
        ("PROG / AGV-AMR",(("MiR Fleet","MiR_Fleet"),("OTTO Fleet Manager","OTTO_Fleet"),("Fleet Manager (generic)","Fleet_Manager")),("Project","Map","Configuration","Backup")),
    ):
        for name,folder in rows:
            add(target,name,folder,scopes,"Native engineering project, configuration and supporting files.")
    return normalize_templates(presets)

def expanded_templates():
    from software_catalog import rows
    return normalize_templates([Template(name,target,folder,paths,desc)
                                for target,name,folder,paths,desc in rows()])

def default_templates():
    return normalize_templates(base_templates()+expanded_templates())

def merge_catalog_expansion(templates):
    """Add only newly shipped presets. User choices always win; never revive
    deleted v2.5.4 entries or replace an edited name, path, or description."""
    known_keys={t.key for t in templates}
    known_names={(t.target,t.software.casefold()) for t in templates}
    result=list(templates)
    for t in expanded_templates():
        name=(t.target,t.software.casefold())
        if t.key in known_keys or name in known_names:
            continue
        known_keys.add(t.key);known_names.add(name);result.append(t)
    return normalize_templates(result)

def library_path():
    import project_core
    return project_core.CONFIG.parent / ".ems-software-library.json"

def serialize(templates):
    return {"schema":SCHEMA,"catalog_revision":CATALOG_REVISION,"templates":[asdict(t) for t in normalize_templates(templates)]}

def decode(data):
    if not isinstance(data,dict) or data.get("schema")!=SCHEMA or not isinstance(data.get("templates"),list):
        raise ValueError("Invalid software library file.")
    try:
        return normalize_templates([Template(**row) for row in data["templates"]])
    except (TypeError,KeyError,AttributeError) as e:
        raise ValueError("Invalid software library file.") from e

def load_library(path=None):
    path=Path(path) if path is not None else library_path()
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
        templates=decode(data)
        revision=data.get("catalog_revision",1)
        if type(revision) is not int or not 1<=revision<=CATALOG_REVISION:
            raise ValueError("Unsupported software library catalog revision.")
        return merge_catalog_expansion(templates) if revision==1 else templates
    except FileNotFoundError:
        return default_templates()
    except (TypeError,KeyError,AttributeError) as e:
        raise ValueError("Invalid software library file.") from e

def save_library(templates,path=None):
    path=Path(path) if path is not None else library_path()
    if path.exists():
        # Never silently replace a corrupt library.
        load_library(path)
    data=serialize(templates)
    fd, filename=tempfile.mkstemp(prefix=".ems-sw-",suffix=".tmp",dir=path.parent)
    tmp=Path(filename)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n")
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def plain_dir(path):
    return path.is_dir() and not path.is_symlink() and not getattr(path,"is_junction",lambda:False)()

def matched(parent,name):
    candidates=[p for p in parent.iterdir() if p.name.casefold()==name.casefold()]
    if len(candidates)>1:
        raise ValueError("Conflicting folder names in project.")
    return candidates[0] if candidates else parent/name

def checked_root(project,target):
    from project_core import project_profile, GUIDE_PROFILE
    project=Path(project)
    if project_profile(project)!=GUIDE_PROFILE or not plain_dir(project):
        raise ValueError("Software environments require the eMS guide project standard.")
    options=[TARGETS[target]]
    if target in OLD_MEC:options.append(OLD_MEC[target])
    if target in OLD_ELE:options.append(OLD_ELE[target])
    roots=[]
    for parts in options:
        p=project
        for part in parts:
            p=matched(p,part)
            if not plain_dir(p):break
        else:
            roots.append(p)
    if len(roots)!=1:
        raise ValueError("Team destination is missing, ambiguous or redirected.")
    return roots[0]

def _read_info(path,target):
    try:
        file=path/INFO
        if not plain_dir(path) or not file.is_file() or file.is_symlink():return None
        data=json.loads(file.read_text(encoding="utf-8"))
        if data.get("schema")!="eMS-Software-1":return None
        s=Selection(Template(**data["template"]),data["version"]).validate()
        if s.template.target==target and s.template.root_name==path.name:return s
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        pass
    return None

def list_environments(project):
    result=[]
    for target in TARGETS:
        try:root=checked_root(project,target)
        except (ValueError,OSError):continue
        for path in sorted(root.iterdir(),key=lambda p:p.name.casefold()):
            s=_read_info(path,target)
            if s:result.append((s,path))
    return result

def _check_legacy_cad(project,template,version):
    if not version or template.target not in OLD_MEC:return
    from cad_core import list_environments as old_cad
    try: old=old_cad(project)
    except (OSError,ValueError):old=[]
    for env,_ in old:
        if env.software.casefold()==template.software.casefold() and env.version.casefold()!=version.casefold():
            raise ValueError("Existing CAD folder uses a different or unknown version; review it first.")

def plan(project,selections):
    selections=normalize_selections(selections)
    keys={version_key(s.template) for s in selections}
    existing=[s for s,_ in list_environments(project) if version_key(s.template) in keys]
    # Reuse only a version explicitly recorded for the identical software and team
    # in this project. Never guess a version from the catalog or other projects.
    versions=known_versions(existing+selections)
    result=[]
    for s in selections:
        t=s.template
        s=Selection(t,s.version or versions.get(version_key(t),""))
        root=checked_root(project,t.target)
        dest=matched(root,t.root_name)
        if dest.exists() or dest.is_symlink():
            raise ValueError("Selected software folder already exists. Existing files are unchanged.")
        _check_legacy_cad(project,t,s.version)
        for rel in t.folders:
            if len(str(dest/rel))>240:
                raise ValueError("Software folder path is too long. Shorten the project or template path.")
        if len(str(dest/INFO))>240:
            raise ValueError("Software folder path is too long. Shorten the project or template path.")
        result.append((s,dest))
    return result

def version_group(project,path):
    """Find the selected registered environment and its same-tool/team peers."""
    path=Path(path)
    rows=list_environments(project)
    chosen=next((s for s,p in rows if p==path),None)
    if chosen is None:
        raise ValueError("Select a registered software folder.")
    return [(s,p) for s,p in rows if version_key(s.template)==version_key(chosen.template)]

def _replace_metadata(path,raw):
    fd,name=tempfile.mkstemp(prefix=".ems-sw-",suffix=".tmp",dir=path.parent)
    tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:f.write(raw)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def update_environment_version(project,path,version,expected=None):
    """Explicit metadata-only edit. Copies the version to same-team/tool peers.
    
    Preserve unknown metadata fields, validate the registered paths, and
    rollback completed writes if a later metadata write fails.
    """
    version=normalize_version(version)
    project=Path(project)
    if not plain_dir(project):
        raise ValueError("Team destination is missing, ambiguous or redirected.")
    lock=project/".ems-software.lock"
    try:lock.mkdir()
    except FileExistsError:raise ValueError("Software folders are locked; check for another operation.")
    done=[]
    try:
        group=version_group(project,path)
        if expected is not None and group!=expected:
            raise ValueError("Software information changed. Refresh and try again.")
        prepared=[]
        for s,dest in group:
            _check_legacy_cad(project,s.template,version)
            meta=dest/INFO
            if _read_info(dest,s.template.target)!=s:
                raise ValueError("Software information changed. Refresh and try again.")
            raw=meta.read_bytes()
            data=json.loads(raw)
            if data.get("version")!=s.version or Template(**data["template"]).validate()!=s.template:
                raise ValueError("Software information changed. Refresh and try again.")
            if s.version==version:continue
            data["version"]=version
            data["version_status"]="declared" if version else "unspecified"
            prepared.append((meta,raw,(json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode("utf-8")))
        try:
            for meta,raw,new in prepared:
                if not plain_dir(meta.parent) or meta.is_symlink() or not meta.is_file() or meta.read_bytes()!=raw:
                    raise ValueError("Software information changed. Refresh and try again.")
                _replace_metadata(meta,new);done.append((meta,raw,new))
        except (OSError,ValueError):
            failed=False
            for meta,raw,new in reversed(done):
                try:
                    if not plain_dir(meta.parent) or meta.is_symlink() or meta.read_bytes()!=new:
                        failed=True;continue
                    _replace_metadata(meta,raw)
                except OSError:failed=True
            if failed:raise ValueError("Version update was interrupted. Review Software_Info.json in the affected folders.")
            raise
        return len(done)
    finally:
        lock.rmdir()

def add_environments(project,selections):
    selections=normalize_selections(selections)
    if not selections:return []
    # Lock only at the project root; never modify pre-existing software folders.
    project=Path(project)
    if not plain_dir(project):
        raise ValueError("Team destination is missing, ambiguous or redirected.")
    lock=project/".ems-software.lock"
    try:lock.mkdir()
    except FileExistsError:raise ValueError("Software folders are locked; check for another operation.")
    try:
        pending=plan(project,selections)
        prepared=[(s,dest,json.dumps({"schema":"eMS-Software-1","template":asdict(s.template),
            "version":s.version,"version_status":"declared" if s.version else "unspecified",
            "note":"Optional user-declared version; eMS does not install, convert or verify native software compatibility."},
            ensure_ascii=False,indent=2)+"\n") for s,dest in pending]
        result=[]
        for s,dest,meta in prepared:
            dest.mkdir()
            for rel in s.template.folders:
                (dest/rel).mkdir(parents=True,exist_ok=True)
            with (dest/INFO).open("x",encoding="utf-8") as f:f.write(meta)
            result.append(dest)
        return result
    finally:
        lock.rmdir()
