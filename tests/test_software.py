import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from project_core import create_project, GUIDE_PROFILE, LEGACY_PROFILE, profile_tree
from software_core import (Template,Selection,TARGETS,INFO,default_templates,normalize_templates,
    normalize_selections,load_library,save_library,serialize,decode,add_environments,list_environments,base_templates,expanded_templates,CATALOG_REVISION,update_environment_version,version_group,plan)
from test_project_v2 import DATA
from openpyxl import load_workbook

class SoftwareTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.lib=self.root/"library.json"
    def tearDown(self):self.temp.cleanup()
    def make(self,selections=(),profile=GUIDE_PROFILE):
        return create_project(self.root,DATA,profile,False,software_environments=selections)
    def test_catalog_all_teams_and_targets(self):
        templates=default_templates()
        self.assertEqual(len(base_templates()),93)
        self.assertGreaterEqual(len(templates),600)
        self.assertEqual(len(templates),len(base_templates())+len(expanded_templates()))
        self.assertEqual({t.target for t in templates},set(TARGETS))
        self.assertEqual(len({t.key for t in templates}),len(templates))
        self.assertEqual(decode(serialize(templates)),templates)
    def test_persistence_and_empty_library(self):
        defaults=load_library(self.lib);self.assertEqual(defaults,default_templates())
        self.assertFalse(self.lib.exists())
        item=Template("Custom CAD","MEC / 3D","MyCAD",("Parts","Assemblies","Library/Profiles"),"Custom project")
        save_library([item],self.lib)
        self.assertEqual(load_library(self.lib),[item.validate()])
        save_library([],self.lib);self.assertEqual(load_library(self.lib),[])
    def test_upgrade_adds_only_new_catalog_without_overwriting_or_reviving_deleted_entry(self):
        old=base_templates()
        user=Template(old[0].software,old[0].target,old[0].folder,("My_Folder",),"User description").validate()
        removed=old[1]
        additions=expanded_templates()
        # One conflicting new name with a user-defined folder, and one conflicting path.
        conflict_name=Template(additions[0].software,additions[0].target,"User_Folder",("Mine",)).validate()
        conflict_path=Template("User alternative",additions[1].target,additions[1].folder,("Mine",)).validate()
        original=[user,*old[2:],conflict_name,conflict_path]
        raw=serialize(original);raw.pop("catalog_revision")
        self.lib.write_text(json.dumps(raw),encoding="utf-8")
        before=self.lib.read_bytes()
        merged=load_library(self.lib)
        self.assertEqual(self.lib.read_bytes(),before)
        self.assertEqual(merged[:len(original)],original)
        self.assertNotIn(removed,merged);self.assertNotIn(additions[0],merged);self.assertNotIn(additions[1],merged)
        self.assertEqual(len(merged),len(original)+len(additions)-2)
        deleted_new=additions[2]
        save_library([t for t in merged if t.key!=deleted_new.key],self.lib)
        self.assertEqual(json.loads(self.lib.read_text())["catalog_revision"],CATALOG_REVISION)
        self.assertNotIn(deleted_new,load_library(self.lib))

    def test_future_catalog_not_overwritten(self):
        data=serialize([]);data["catalog_revision"]=CATALOG_REVISION+1
        self.lib.write_text(json.dumps(data),encoding="utf-8");before=self.lib.read_bytes()
        with self.assertRaises(ValueError):load_library(self.lib)
        with self.assertRaises(ValueError):save_library([],self.lib)
        self.assertEqual(self.lib.read_bytes(),before)

    def test_expanded_catalog_templates_create_real_project(self):
        by_name={t.software:t for t in expanded_templates()}
        names=("Siemens SINAMICS Startdrive","Pilz PNOZmulti Configurator","Cognex In-Sight Vision Suite",
               "OMRON FLOW Core","Siemens SIMATIC PCS 7","Siemens PRONETA","ANSYS Fluent","KiCad")
        selections=[Selection(by_name[name],"Customer version") for name in names]
        project=self.make(selections)
        self.assertEqual(len(list_environments(project)),len(names))
        for sel in selections:
            dest=project/sel.template.relative
            self.assertTrue((dest/INFO).is_file())
            self.assertEqual(json.loads((dest/INFO).read_text())["version"],sel.version)
            for rel in sel.template.folders:self.assertTrue((dest/rel).is_dir())

    def test_corrupt_library_not_overwritten(self):
        self.lib.write_text("broken",encoding="utf-8")
        with self.assertRaises(ValueError):load_library(self.lib)
        with self.assertRaises(ValueError):save_library(default_templates(),self.lib)
        self.assertEqual(self.lib.read_text(encoding="utf-8"),"broken")
    def test_selected_team_paths_and_metadata(self):
        selections=[Selection(next(t for t in default_templates() if t.target==target),"Customer V2") for target in TARGETS]
        project=self.make(selections)
        found=list_environments(project)
        self.assertEqual(len(found),len(TARGETS))
        for s,path in found:
            self.assertEqual(path,project/s.template.relative)
            data=json.loads((path/INFO).read_text(encoding="utf-8"))
            self.assertEqual(data["version"],"Customer V2")
            self.assertNotIn("Customer V2",str(path.relative_to(project)))
            for rel in s.template.folders:self.assertTrue((path/rel).is_dir())
        info=project/"00_COM/00.00_Project_Info"
        self.assertIn("Software Environments",json.loads((info/"project.json").read_text(encoding="utf-8")))
        wb=load_workbook(next(info.glob("*.xlsx")))
        self.assertTrue(any(row[0]=="Software Environments" for row in wb.active.iter_rows(values_only=True)))
        wb.close()
    def test_nested_snapshot_and_no_selection(self):
        t=Template("SolidWorks","MEC / 3D","SolidWorks",("Parts/Fixtures","Assembly"),"First")
        p=self.make([Selection(t,"2025")])
        d=p/t.relative;native=d/"Assembly"/"model.sldasm";native.write_bytes(b"existing")
        before=(d/INFO).read_bytes()
        save_library([Template("SolidWorks","MEC / 3D","SolidWorks",("New",))],self.lib)
        self.assertEqual((d/INFO).read_bytes(),before)
        self.assertEqual(native.read_bytes(),b"existing")
        self.assertFalse((d/"New").exists())
        self.assertEqual(list((p/"07_MEC/07.04_2D").iterdir()),[])
        with self.assertRaises(ValueError):add_environments(p,[Selection(t,"2025")])
        self.assertEqual(native.read_bytes(),b"existing")
    def test_conflict_batch_is_preflighted(self):
        p=self.make();old=p/"09_PROG/09.01_PLC/TIA";old.mkdir();f=old/"original";f.write_text("keep",encoding="utf-8")
        safe=Selection(Template("EPLAN","ELE / Design","EPLAN",("Project",)),"2025")
        conflict=Selection(Template("TIA Portal","PROG / PLC","tia"),"V19")
        with self.assertRaises(ValueError):add_environments(p,[safe,conflict])
        self.assertFalse((p/safe.template.relative).exists())
        self.assertEqual(f.read_text(encoding="utf-8"),"keep")
    def test_legacy_and_older_guide(self):
        p=self.make(profile=LEGACY_PROFILE)
        sel=Selection(Template("Inventor","MEC / 3D","Inventor"),"2025")
        with self.assertRaises(ValueError):add_environments(p,[sel])
        self.assertFalse((p/"07_MEC").exists())
        # An old guide project retains the previous CAD directory names.
        other=self.root/"older";other.mkdir()
        tree=profile_tree(GUIDE_PROFILE);tree["07_MEC"]=["07.01_3D_Design","07.03_Manufacturing_And_Assembly_Drawings"]
        with patch("project_core.profile_tree",return_value=tree):
            old=create_project(other,DATA,GUIDE_PROFILE,False)
        add_environments(old,[sel])
        self.assertTrue((old/"07_MEC/07.01_3D_Design/Inventor"/INFO).is_file())
        self.assertFalse((old/"07_MEC/07.03_3D").exists())
    def test_invalid_paths_and_duplicate_templates(self):
        for path in ("../other","/absolute","C:/root","A/../../B","A/CON","A/Software_Info.json","A//B","A/Trailing.","A/"+"x"*49):
            with self.subTest(path=path),self.assertRaises(ValueError):
                Template("CAD","MEC / 3D","CAD",(path,)).validate()
        for folders in (("A","a/B"),("A","A"),("A/a","A/A")):
            with self.assertRaises(ValueError):Template("CAD","MEC / 3D","CAD",folders).validate()
        with self.assertRaises(ValueError):normalize_templates([Template("A","SIM","A"),Template("a","SIM","B")])
        with self.assertRaises(ValueError):normalize_templates([Template("A","SIM","A"),Template("B","SIM","a")])
        with self.assertRaises(ValueError):Template("A","../escape","A").validate()
    def test_versions_same_team_and_existing(self):
        a=Selection(Template("Inventor","MEC / 3D","Inventor"),"2025")
        b=Selection(Template("Inventor","MEC / 2D","Inventor"),"2026")
        with self.assertRaises(ValueError):normalize_selections([a,b])
        p=self.make([a])
        with self.assertRaises(ValueError):add_environments(p,[b])
        self.assertFalse((p/b.template.relative).exists())
        add_environments(p,[Selection(b.template,"2025")])
        self.assertTrue((p/b.template.relative/INFO).is_file())
    def test_optional_version_and_same_project_known_version(self):
        a=Template("Inventor","MEC / 3D","Inventor")
        b=Template("Inventor","MEC / 2D","Inventor")
        plain=self.make([Selection(a)])
        self.assertEqual(list_environments(plain),[(Selection(a),plain/a.relative)])
        raw=json.loads((plain/a.relative/INFO).read_text(encoding="utf-8"))
        self.assertEqual(raw["version"],"")
        self.assertEqual(raw["version_status"],"unspecified")
        # No version required even when another existing area is unversioned.
        add_environments(plain,[Selection(b)])
        self.assertEqual(len(list_environments(plain)),2)
        update_environment_version(plain,plain/a.relative,"2025")
        self.assertEqual({s.version for s,_ in list_environments(plain)},{"2025"})
        other=self.root/"other";other.mkdir()
        known=create_project(other,DATA,GUIDE_PROFILE,False,software_environments=[Selection(a,"2026")])
        self.assertEqual(plan(known,[Selection(b)])[0][0].version,"2026")
        add_environments(known,[Selection(b)])
        self.assertEqual({s.version for s,_ in list_environments(known)},{"2026"})

    def test_metadata_edit_preserves_native_and_project_files(self):
        a=Template("WinCC","PROG / HMI","WinCC",("Project",))
        b=Template("WinCC","PROG / SCADA","WinCC")
        c=Template("WinCC","SIM","WinCC")
        p=self.make([Selection(a),Selection(b),Selection(c,"Other team")])
        path=p/a.relative
        native=path/"Project"/"data.bin";native.write_bytes(b"native data")
        info=path/INFO
        raw=json.loads(info.read_text(encoding="utf-8"));raw["custom"]="keep"
        info.write_text(json.dumps(raw),encoding="utf-8")
        before={f:f.read_bytes() for f in p.rglob("*") if f.is_file()}
        group=version_group(p,path)
        self.assertEqual(len(group),2)
        self.assertEqual(update_environment_version(p,path,"V19",expected=group),2)
        after={f:f.read_bytes() for f in p.rglob("*") if f.is_file()}
        self.assertEqual(set(before),set(after))
        self.assertEqual({f for f in before if before[f]!=after[f]},{p/a.relative/INFO,p/b.relative/INFO})
        self.assertEqual(json.loads(info.read_text(encoding="utf-8"))["custom"],"keep")
        with self.assertRaises(ValueError):update_environment_version(p,path,"V20",expected=group)
        with self.assertRaises(ValueError):update_environment_version(p,self.root,"2025")
        self.assertEqual(update_environment_version(p,path,""),2)
        self.assertEqual({s.version for s,_ in version_group(p,path)},{""})
        self.assertEqual(native.read_bytes(),b"native data")

    def test_metadata_edit_rolls_back_on_failed_second_write(self):
        a=Template("WinCC","PROG / HMI","WinCC")
        b=Template("WinCC","PROG / SCADA","WinCC")
        p=self.make([Selection(a),Selection(b)])
        from software_core import _replace_metadata
        snapshots={p/s.template.relative/INFO:(p/s.template.relative/INFO).read_bytes() for s,_ in list_environments(p)}
        calls=[]
        def write(path,data):
            calls.append(path)
            if len(calls)==2:raise OSError("write failed")
            return _replace_metadata(path,data)
        with patch("software_core._replace_metadata",side_effect=write):
            with self.assertRaises(OSError):update_environment_version(p,p/a.relative,"V19")
        self.assertTrue(all(f.read_bytes()==raw for f,raw in snapshots.items()))
        self.assertFalse((p/".ems-software.lock").exists())

    def test_invalid_optional_version_is_not_silently_accepted(self):
        t=Template("WinCC","PROG / HMI","WinCC")
        for version in (None,"\n","x"*81):
            with self.subTest(version=version),self.assertRaises(ValueError):Selection(t,version).validate()

    def test_old_simulation_conflict_and_no_migration(self):
        from simulation_core import Environment,add_environments as old_add
        p=self.make()
        env=Environment("ABB RobotStudio","2025")
        old_add(p,[env])
        t=next(t for t in default_templates() if t.target=="SIM" and t.software==env.software)
        with self.assertRaises(ValueError):add_environments(p,[Selection(t,"2026")])
        self.assertTrue((p/"05_SIM"/env.folder/env.version_folder).is_dir())
    def test_new_simulation_blocks_legacy_version_folder(self):
        from simulation_core import Environment,add_environments as old_add
        t=next(t for t in default_templates() if t.target=="SIM" and t.software=="ABB RobotStudio")
        p=self.make([Selection(t,"2025")])
        with self.assertRaises(ValueError):old_add(p,[Environment(t.software,"2026")])
        self.assertFalse((p/t.relative/"Version_2026").exists())
    def test_no_software_on_new_project_unselected(self):
        p=self.make()
        self.assertFalse(list_environments(p))
        self.assertFalse(any(x.name.startswith("05.01_") for x in (p/"05_SIM").iterdir()))
        self.assertEqual(list((p/"09_PROG/09.01_PLC").iterdir()),[])
