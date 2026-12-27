import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from project_core import create_project, profile_tree, GUIDE_PROFILE, LEGACY_PROFILE
from folder_standard import RELEASE_FOLDERS, RELEASE_STAGES
from cad_core import CATALOG,CADEnvironment,normalize,add_environments,list_environments,INFO
from test_project_v2 import DATA
from openpyxl import load_workbook

class CADTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def create(self,envs=(),profile=GUIDE_PROFILE,templates=False):
        return create_project(self.root,DATA,profile,templates,(),envs)

    def test_all_presets_software_name_only_version_file(self):
        envs=[CADEnvironment(name,"Customer version V5R33",scopes) for name,(_,scopes) in CATALOG.items()]
        project=self.create(envs)
        actual=list_environments(project)
        self.assertEqual(len(actual),sum(len(e.scopes) for e in envs))
        for env,path in actual:
            self.assertEqual(path.name,env.folder)
            self.assertNotIn("V5R33",str(path.relative_to(project)))
            info=json.loads((path/INFO).read_text(encoding="utf-8"))
            self.assertEqual(info["version"],"Customer version V5R33")
            self.assertEqual(info["scope"],env.scopes[0])

    def test_no_selection_and_release_tree(self):
        project=self.create(templates=True)
        self.assertEqual(list_environments(project),[])
        self.assertEqual(list((project/"07_MEC/07.03_3D").iterdir()),[])
        for group,relative in RELEASE_FOLDERS.items():
            root=project/group/relative
            self.assertEqual(sorted(p.name for p in root.iterdir()),list(RELEASE_STAGES))
            self.assertTrue(all(not list(child.iterdir()) for child in root.iterdir()))
        wb=load_workbook(project/"00_COM/00.02_Document_Register/Document_Register.xlsx")
        self.assertIn("Issue Purpose",[c.value for c in wb.active[6]])
        self.assertIn("Package Revision",[c.value for c in wb.active[6]])
        values=[d.formula1 for d in wb.active.data_validations.dataValidation]
        self.assertTrue(any("AsBuilt" in v for v in values))
        self.assertTrue(any("Superseded" in v for v in values))
        wb.close()

    def test_version_without_folder_and_scope_extension(self):
        project=self.create([CADEnvironment("Autodesk Inventor","2025",("3D",))])
        old=project/"07_MEC/07.03_3D/Inventor"
        native=old/"Frame.iam"; native.write_bytes(b"existing")
        before=(old/INFO).read_bytes()
        with self.assertRaises(ValueError):add_environments(project,[CADEnvironment("Autodesk Inventor","2026",("2D",))])
        self.assertFalse((project/"07_MEC/07.04_2D/Inventor").exists())
        add_environments(project,[CADEnvironment("Autodesk Inventor","2025",("2D",))])
        self.assertEqual((old/INFO).read_bytes(),before)
        self.assertEqual(native.read_bytes(),b"existing")
        self.assertTrue((project/"07_MEC/07.04_2D/Inventor"/INFO).exists())
        with self.assertRaises(ValueError):add_environments(project,[CADEnvironment("Autodesk Inventor","2025",("3D",)),CADEnvironment("CATIA","V5R33")])
        self.assertFalse((project/"07_MEC/07.03_3D/CATIA").exists())

    def test_custom_name_scope_and_conflict(self):
        project=self.create([CADEnvironment("Other CAD","Version 10 / SP2",("2D",))])
        path=project/"07_MEC/07.04_2D/Other_CAD"
        self.assertEqual(json.loads((path/INFO).read_text(encoding="utf-8"))["version"],"Version 10 / SP2")
        self.assertFalse((project/"07_MEC/07.03_3D/Other_CAD").exists())
        for env in [CADEnvironment("../escape","1"),CADEnvironment("CON","1"),CADEnvironment("Inventor","2025"),CADEnvironment("CATIA",""),CADEnvironment("CATIA","1",())]:
            with self.assertRaises(ValueError):add_environments(project,[env])
        with self.assertRaises(ValueError):normalize([CADEnvironment("CATIA","1"),CADEnvironment("CATIA","2")])

    def test_legacy_no_changes(self):
        project=self.create(profile=LEGACY_PROFILE,templates=True)
        before=sorted(str(p.relative_to(project)) for p in project.rglob("*"))
        with self.assertRaises(ValueError):add_environments(project,[CADEnvironment("AutoCAD","2025")])
        self.assertEqual(before,sorted(str(p.relative_to(project)) for p in project.rglob("*")))
        self.assertFalse((project/"07_MEC").exists())

    def test_old_guide_paths_and_unmanaged_folder(self):
        tree=profile_tree(GUIDE_PROFILE)
        tree["07_MEC"]=["07.00_Mechanical_Concept","07.01_3D_Design","07.02_Jig_And_Tooling","07.03_Manufacturing_And_Assembly_Drawings","07.04_Pneumatic_Design","07.05_Mechanical_BOM"]
        with patch("project_core.profile_tree",return_value=tree):
            project=self.create()
        existing=project/"07_MEC/07.01_3D_Design/Inventor";existing.mkdir()
        marker=existing/"original.iam";marker.write_bytes(b"unchanged")
        with self.assertRaises(ValueError):add_environments(project,[CADEnvironment("Autodesk Inventor","2025")])
        add_environments(project,[CADEnvironment("CATIA","V5R33",("3D",))])
        self.assertTrue((project/"07_MEC/07.01_3D_Design/CATIA"/INFO).exists())
        self.assertFalse((project/"07_MEC/07.03_3D").exists())
        self.assertEqual(marker.read_bytes(),b"unchanged")

    def test_preflight_metadata_failure(self):
        project=self.create()
        with patch("cad_core.json.dumps",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):add_environments(project,[CADEnvironment("CATIA","V5R33")])
        self.assertFalse((project/"07_MEC/07.03_3D/CATIA").exists())
        self.assertFalse((project/"07_MEC/.ems-cad.lock").exists())

    def test_read_only_discovery(self):
        p=self.create([CADEnvironment("SolidWorks","2025")])
        before={str(x.relative_to(p)):x.read_bytes() for x in p.rglob("*") if x.is_file()}
        self.assertEqual(len(list_environments(p)),2)
        self.assertEqual(before,{str(x.relative_to(p)):x.read_bytes() for x in p.rglob("*") if x.is_file()})
