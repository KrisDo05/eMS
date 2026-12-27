"""eMS simulation folder profiles; never modifies existing environments."""
from dataclasses import dataclass
from pathlib import Path
import json
import re
import shutil
import tempfile

# Names are eMS conventions, not vendor-native project layouts.
# Native files should be saved by their originating software.
CATALOG = {
    "Siemens Process Simulate": ("Siemens_Process_Simulate", "CAD_Input Resource_Library Weld_Points Simulation_Project Robot_Path_OLP Collision_Check Cycle_Time Export"),
    "Dassault DELMIA": ("Dassault_DELMIA", "Product Process Resources Manufacturing_Study Robot_Simulation Validation Export"),
    "Visual Components": ("Visual_Components", "Layout Component_Library 3D_Models Simulation_Project Process_Flow Python_Scripts Statistics Export"),
    "ABB RobotStudio": ("ABB_RobotStudio", "Station Virtual_Controller 3D_Models Tool_and_Workobject RAPID IO_Configuration Smart_Components Path_and_Cycle_Time Pack_and_Go"),
    "Siemens Plant Simulation": ("Siemens_Plant_Simulation", "Input_Data Model_Library Simulation_Model Material_Flow SimTalk Experiments Statistics Export"),
    "FlexSim": ("FlexSim", "Input_Data Model_Library Simulation_Model Process_Flow Scripts Experiments Statistics Export"),
    "AnyLogic": ("AnyLogic", "Input_Data Simulation_Model Agent_Library Java_Code Experiments Statistics Export"),
    "AutoMod": ("AutoMod", "Input_Data Model_Library Simulation_Model Logic Experiments Statistics Export"),
    "FANUC ROBOGUIDE": ("FANUC_ROBOGUIDE", "Workcell CAD_Models Virtual_Controller Tool_and_Frame TP_Programs IO_Configuration Path_and_Cycle_Time Export"),
    "KUKA.Sim": ("KUKA_Sim", "Layout Component_Library Simulation_Project Robot_Programs Tool_and_Base Collision_Check Cycle_Time Export"),
    "KUKA OfficeLite": ("KUKA_OfficeLite", "Virtual_Controller KRL_Programs Machine_Data IO_Configuration Test_Records Export"),
    "Yaskawa MotoSim": ("Yaskawa_MotoSim", "Workcell CAD_Models Virtual_Controller INFORM_Jobs Tool_and_Frame IO_Configuration Path_and_Cycle_Time Export"),
    "RoboDK": ("RoboDK", "Station Robot_Library CAD_Models Targets_and_Frames Robot_Programs Post_Processors Collision_Check Export"),
    "Kawasaki K-ROSET": ("Kawasaki_K_ROSET", "Workcell CAD_Models Robot_Programs Tool_and_Frame IO_Configuration Path_and_Cycle_Time Export"),
    "Universal Robots URSim": ("Universal_Robots_URSim", "Virtual_Controller UR_Programs Installation Tool_and_Features IO_Configuration Test_Records Export"),
    "Factory I/O": ("Factory_IO", "Scenes PLC_Interface IO_Mapping Drivers Test_Records Screenshots Export"),
    "RF::Suite": ("RF_Suite", "CAD_Input Model_Library Simulation_Project PLC_Interface IO_Mapping Commissioning_Tests Reports Export"),
    "TwinCAT Simulation": ("TwinCAT_Simulation", "TwinCAT_Project PLC_Programs Simulation_Model IO_Mapping Network_Configuration Test_Records Export"),
    "Siemens SIMIT": ("Siemens_SIMIT", "Simulation_Project Component_Library Signals Couplings PLC_Interface Commissioning_Tests Reports Export"),
}
CUSTOM = "Custom software"
GENERIC = "Input_Data Model_Library Simulation_Project Configuration Scripts Validation Export"
UNSPECIFIED = "Unspecified"

def versions(name):
    # Editable suggestions, not a verified list of releases or compatibility.
    years = [str(y) for y in range(2027, 1999, -1)]
    numbered = [f"{major}.{minor}" for major in range(30, 0, -1) for minor in range(5)]
    extras = {
        "Dassault DELMIA": [f"R{y}x" for y in range(2027, 2013, -1)] + [f"V5R{i}" for i in range(32, 15, -1)],
        "ABB RobotStudio": [f"{y}.{n}" for y in range(2027, 2017, -1) for n in range(1, 5)],
        "KUKA OfficeLite": ["KSS " + v for v in ("8.7","8.6","8.5","8.3","8.2","8.1","5.6")],
        "TwinCAT Simulation": ["3.1 Build 4026","3.1 Build 4024","3.1 Build 4022","2.11"],
        "Universal Robots URSim": ["PolyScope 5."+str(i) for i in range(25,-1,-1)] + ["PolyScope X"],
    }.get(name, [])
    return tuple(dict.fromkeys([UNSPECIFIED]+extras+years+numbered))

def component(value):
    if not isinstance(value, str) or not value.strip() or len(value)>80:
        raise ValueError("Enter a software name and version (maximum 80 characters each).")
    value=value.strip()
    if re.search(r'[<>:"/\\|?*\x00-\x1f]',value) or value.endswith(".") or value in (".",".."):
        raise ValueError("Invalid software name or version.")
    return re.sub(r"\s+", "_", value)

@dataclass(frozen=True)
class Environment:
    software: str
    version: str = UNSPECIFIED
    @property
    def folder(self):
        return "05.01_" + (CATALOG[self.software][0] if self.software in CATALOG else component(self.software))
    @property
    def version_folder(self):
        return "Version_" + component(self.version)
    @property
    def parts(self):
        return (self.folder,self.version_folder)
    @property
    def sections(self):
        middle=CATALOG.get(self.software, ("",GENERIC))[1].split()
        return ("00_Project_Info",)+tuple(f"{i:02d}_{name}" for i,name in enumerate(middle,1))+("99_Backup",)
    def validate(self):
        if self.software not in CATALOG:
            component(self.software)
            if self.software == CUSTOM or self.folder.casefold() in {"05.01_process_simulation", *(("05.01_"+v[0]).casefold() for v in CATALOG.values())}:
                raise ValueError("Choose a unique custom software name.")
        component(self.version)
        return self

def normalize(environments):
    result=[]; seen=set()
    for env in environments:
        env.validate()
        key=tuple(s.casefold() for s in env.parts)
        if key in seen:
            raise ValueError("This software and version are already selected.")
        seen.add(key); result.append(env)
    return result

def _plain(path):
    return path.is_dir() and not path.is_symlink() and not getattr(path,"is_junction",lambda:False)()

def _match(parent,name):
    matches=[p for p in parent.iterdir() if p.name.casefold()==name.casefold()]
    if len(matches)>1:
        raise ValueError("Conflicting folder names; review the simulation folder.")
    return matches[0] if matches else parent/name

def sim_root(project):
    from project_core import project_profile, GUIDE_PROFILE
    if project_profile(project)!=GUIDE_PROFILE:
        raise ValueError("Simulation environments require the Rev.02 team-guide project standard.")
    root=Path(project)/"05_SIM"
    if not _plain(root):
        raise ValueError("05_SIM is missing or is a redirected folder.")
    return root

def environment_path(root, env):
    parent=_match(root,env.folder)
    if parent.exists() and not _plain(parent):
        raise ValueError("Simulation folder conflicts with an existing file or link.")
    if parent.is_symlink():
        raise ValueError("Simulation folder conflicts with an existing file or link.")
    # New software-library projects are version-folder-free. Do not mix layouts.
    if parent.is_dir() and ((parent/"Software_Info.json").exists() or (parent/"Software_Info.json").is_symlink()):
        raise ValueError("This software folder uses the Software Library. Use Project Software instead.")
    return _match(parent,env.version_folder) if parent.is_dir() else parent/env.version_folder

def list_environments(project):
    root=sim_root(project)
    result=[]
    for parent in sorted(root.iterdir()):
        if not parent.name.startswith("05.01_") or not _plain(parent): continue
        for path in sorted(parent.iterdir()):
            if not path.name.startswith("Version_") or not _plain(path): continue
            meta=path/"00_Project_Info"/"environment.json"
            try:
                if not _plain(meta.parent) or meta.is_symlink(): continue
                data=json.loads(meta.read_text(encoding="utf-8"))
                env=Environment(data["software"],data["version"]).validate()
                if (parent.name,path.name)==env.parts:
                    result.append((env,path))
            except (OSError,ValueError,KeyError,TypeError): continue
    return result

def add_environments(project,environments):
    """Validate the whole batch, stage each profile, then add new folders only.
    If publishing is interrupted, completed new environments are preserved.
    No existing project file or environment is ever replaced or removed.
    """
    envs=normalize(environments)
    if not envs: return []
    root=sim_root(project)
    lock=root/".ems-simulation.lock"
    try: lock.mkdir()
    except FileExistsError: raise ValueError("Simulation folder is locked; check for another running operation.")
    stage=None
    try:
        for env in envs:
            path=environment_path(root,env)
            if path.exists() or path.is_symlink():
                raise ValueError("Software version already exists; no existing environment was changed.")
        stage=Path(tempfile.mkdtemp(prefix=".ems-sim-stage-",dir=root))
        for i,env in enumerate(envs):
            base=stage/str(i)
            for name in env.sections: (base/name).mkdir(parents=True)
            meta={"software":env.software,"version":env.version,"profile":"eMS-SIM-1","folders":list(env.sections)}
            (base/"00_Project_Info"/"environment.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
            (base/"00_Project_Info"/"README.txt").write_text("eMS folder convention; use the original software to create/save native projects. Keep native project structures together. Version is user-selected, not a compatibility guarantee.\n",encoding="utf-8")
        created=[]
        for i,env in enumerate(envs):
            dest=environment_path(root,env)
            dest.parent.mkdir(exist_ok=True)
            # Reserve destination exclusively: never replace even a pre-existing empty directory.
            dest.mkdir()
            try:
                for child in (stage/str(i)).iterdir():
                    child.rename(dest/child.name)
            except BaseException:
                # Do not remove potentially externally added project data.
                raise
            created.append(dest)
        return created
    finally:
        if stage is not None: shutil.rmtree(stage)
        lock.rmdir()

