"""Non-destructive CAD folder selection for eMS guide projects.
Software version is information, never part of a native CAD folder name.
No vendor files, licenses, software installation or version conversion are performed.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import re

# Label -> compact folder name and suggested document scopes.
CATALOG = {
    "Autodesk Inventor": ("Inventor", ("3D", "2D")),
    "SolidWorks": ("SolidWorks", ("3D", "2D")),
    "CATIA": ("CATIA", ("3D", "2D")),
    "Siemens NX": ("NX", ("3D", "2D")),
    "PTC Creo": ("Creo", ("3D", "2D")),
    "AutoCAD": ("AutoCAD", ("2D",)),
    "Solid Edge": ("SolidEdge", ("3D", "2D")),
    "FreeCAD": ("FreeCAD", ("3D", "2D")),
    "Autodesk Fusion": ("Fusion", ("3D", "2D")),
}
SCOPES = ("3D", "2D")
CURRENT_ROOTS = {"3D":"07.03_3D","2D":"07.04_2D"}
OLDER_ROOTS = {"3D":"07.01_3D_Design","2D":"07.03_Manufacturing_And_Assembly_Drawings"}
INFO = "CAD_Info.json"

def component(value):
    if not isinstance(value,str) or not value.strip() or len(value.strip()) > 48:
        raise ValueError("Enter a unique CAD software name (maximum 48 characters).")
    result = re.sub(r"\s+", "_", value.strip())
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", result) or result.endswith("."):
        raise ValueError("Invalid CAD software folder name.")
    if re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",result.split(".")[0]):
        raise ValueError("Invalid CAD software folder name.")
    return result

@dataclass(frozen=True)
class CADEnvironment:
    software: str
    version: str
    scopes: tuple = SCOPES

    @property
    def folder(self):
        return CATALOG[self.software][0] if self.software in CATALOG else component(self.software)

    def validate(self):
        if not isinstance(self.software,str) or self.software != self.software.strip():
            raise ValueError("Enter a unique CAD software name (maximum 48 characters).")
        folder=self.folder
        if self.software not in CATALOG and folder.casefold() in {x[0].casefold() for x in CATALOG.values()}:
            raise ValueError("Choose the listed CAD software instead of a conflicting custom name.")
        if not isinstance(self.version,str) or not self.version.strip() or len(self.version)>80 or any(ord(c)<32 for c in self.version):
            raise ValueError("Enter the required CAD version (maximum 80 characters).")
        if not isinstance(self.scopes,tuple) or not self.scopes or len(set(self.scopes))!=len(self.scopes) or any(s not in SCOPES for s in self.scopes):
            raise ValueError("Select 2D, 3D or both for each CAD software.")
        return self

    def paths(self, roots=CURRENT_ROOTS):
        return tuple(Path("07_MEC")/roots[scope]/self.folder for scope in self.scopes)

def normalize(environments):
    result=[]; seen=set()
    for env in environments:
        if not isinstance(env,CADEnvironment):
            raise ValueError("Invalid CAD environment.")
        env.validate()
        key=env.folder.casefold()
        if key in seen:
            raise ValueError("Each CAD software can be selected only once per project.")
        seen.add(key)
        result.append(CADEnvironment(env.software,env.version.strip(),tuple(scope for scope in SCOPES if scope in env.scopes)))
    return result

def _plain(path):
    return path.is_dir() and not path.is_symlink() and not getattr(path,"is_junction",lambda:False)()

def _matches(root, name):
    found=[p for p in root.iterdir() if p.name.casefold()==name.casefold()]
    if len(found)>1:
        raise ValueError("Conflicting CAD folder names; review the project.")
    return found[0] if found else root/name

def cad_roots(project):
    from project_core import project_profile, GUIDE_PROFILE
    project=Path(project)
    if project_profile(project)!=GUIDE_PROFILE:
        raise ValueError("CAD environments require the eMS guide project standard.")
    mec=project/"07_MEC"
    if not _plain(mec):
        raise ValueError("Mechanical CAD folders are missing or redirected.")
    pairs=[]
    for names in (CURRENT_ROOTS,OLDER_ROOTS):
        if all(_plain(mec/name) for name in names.values()):
            pairs.append({scope:mec/name for scope,name in names.items()})
    if len(pairs)!=1:
        raise ValueError("Mechanical CAD folders are missing, ambiguous or redirected.")
    return pairs[0]

def _read(path,scope):
    try:
        meta=path/INFO
        if not _plain(path) or meta.is_symlink() or not meta.is_file(): return None
        data=json.loads(meta.read_text(encoding="utf-8"))
        if data.get("profile")!="eMS-CAD-1" or data.get("scope")!=scope: return None
        env=CADEnvironment(data["software"],data["version"],(scope,)).validate()
        return env if env.folder==path.name else None
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return None

def list_environments(project):
    result=[]
    for scope,root in cad_roots(project).items():
        for path in sorted(root.iterdir(),key=lambda p:p.name.casefold()):
            env=_read(path,scope)
            if env is not None: result.append((env,path))
    return result

def _plan(project,environments):
    roots=cad_roots(project)
    pending=[]
    for env in normalize(environments):
        for scope,root in roots.items():
            target=_matches(root,env.folder)
            if target.exists() or target.is_symlink():
                if scope in env.scopes:
                    raise ValueError("The selected CAD folder already exists; no existing files were changed.")
                prior=_read(target,scope)
                if prior is None or prior.software!=env.software or prior.version.casefold()!=env.version.casefold():
                    raise ValueError("Existing CAD folder uses a different or unknown version; review it first.")
            elif scope in env.scopes:
                pending.append((env,scope,target))
    return pending

def validate_plan(project,environments):
    return _plan(project,environments)

def add_environments(project,environments):
    envs=normalize(environments)
    if not envs:return []
    roots=cad_roots(project)
    lock=next(iter(roots.values())).parent/".ems-cad.lock"
    try: lock.mkdir()
    except FileExistsError: raise ValueError("CAD folders are locked; check for another operation.")
    created=[]
    try:
        pending=_plan(project,envs)
        # Prepare all metadata before writing/reserving any destination.
        prepared=[(target,json.dumps({
            "profile":"eMS-CAD-1","software":env.software,"version":env.version,
            "scope":scope,"note":"User-selected version, not a compatibility check. Save native CAD using the original software; preserve linked model/drawing dependencies.",
            "note_vi":"Phiên bản do người dùng khai báo, không phải kiểm tra tương thích. Lưu file CAD bằng phần mềm gốc; giữ đầy đủ liên kết model và bản vẽ."
        },ensure_ascii=False,indent=2)+"\n") for env,scope,target in pending]
        for target,metadata in prepared:
            # Exclusive mkdir and exclusive file creation: never replace existing data.
            target.mkdir()
            try:
                with (target/INFO).open("x",encoding="utf-8") as f:f.write(metadata)
            except BaseException:
                # Interrupted operations may leave a new folder; never delete external data.
                raise
            created.append(target)
        return created
    finally:
        lock.rmdir()
