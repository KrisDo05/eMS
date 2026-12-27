import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from project_core import create_project, GUIDE_PROFILE, LEGACY_PROFILE, profile_tree
from software_core import (Template,Selection,TARGETS,INFO,default_templates,normalize_templates,
    normalize_selections,load_library,save_library,serialize,decode,add_environments,list_environments)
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
        self.assertEqual(len(templates),93)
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
