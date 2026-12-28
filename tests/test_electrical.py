import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from project_core import GUIDE_PROFILE, LEGACY_PROFILE, create_project, profile_tree, scan_projects
from folder_standard import RELEASE_STAGES
from software_core import Template, Selection, INFO, add_environments, list_environments, save_library, load_library
from test_project_v2 import DATA

ELE = [
    "08.00_Input","08.01_Concept","08.02_Calculation","08.03_Design",
    "08.04_IO_Network","08.05_Safety","08.06_Cable","08.07_BOM","08.08_Release",
]
OLD = [
    "08.00_Electrical_Architecture_And_Calculation","08.01_Electrical_Schematics_And_Panel",
    "08.02_IO_Devices_And_Network","08.03_Machine_Safety","08.04_Cable_And_Wiring",
    "08.05_Electrical_BOM","08.06_Release",
]
FORMS = {
    "08.02_Calculation": ("Power_Load_List.xlsx",),
    "08.04_IO_Network": ("Physical_IO_List.xlsx","Network_List.xlsx"),
    "08.05_Safety": ("Safety_Function_List.xlsx",),
    "08.06_Cable": ("Cable_List.xlsx",),
    "08.07_BOM": ("Electrical_BOM.xlsx",),
}

class ElectricalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def create(self,code="2601",templates=True,profile=GUIDE_PROFILE,software=()):
        return create_project(self.root,{**DATA,"Project Release Code":code},profile,templates,software_environments=software)
    def test_compact_tree_templates_and_release(self):
        p=self.create()
        root=p/"08_ELE"
        self.assertEqual(sorted(x.name for x in root.iterdir()),ELE)
        self.assertEqual(sorted(x.name for x in (root/"08.08_Release").iterdir()),list(RELEASE_STAGES))
        for d,files in FORMS.items():
            self.assertEqual(sorted(x.name for x in (root/d).iterdir()),sorted(files))
            for f in files:
                wb=load_workbook(root/d/f)
                self.assertTrue(wb.active.tables)
                self.assertTrue(wb.active["A6"].value)
                wb.close()
        for d in ELE[:2]+["08.03_Design"]:
            self.assertEqual(list((root/d).iterdir()),[])
    def test_no_optional_forms_if_unchecked(self):
        p=self.create(templates=False)
        for d in ELE[:-1]:
            self.assertEqual(list((p/"08_ELE"/d).iterdir()),[])
    def test_legacy_templates_unchanged(self):
        p=self.create(profile=LEGACY_PROFILE)
        self.assertTrue((p/"06. ELEC/06.02. IO List/Physical_IO_List.xlsx").is_file())
        self.assertTrue((p/"06. ELEC/06.03. BOM/Electrical_BOM.xlsx").is_file())
        self.assertFalse((p/"08_ELE").exists())
        names={x.name for x in p.rglob("*.xlsx")}
        for f in ("Power_Load_List.xlsx","Network_List.xlsx","Safety_Function_List.xlsx","Cable_List.xlsx"):
            self.assertNotIn(f,names)
    def test_previous_project_and_software_library_preserved(self):
        t=Template("EPLAN Electric P8","ELE / Design","EPLAN",("Project","Library/Parts"),"Custom")
        sel=Selection(t,"2025")
        library=self.root/"library.json";save_library([t],library)
        orig_lib=library.read_bytes()
        tree=profile_tree(GUIDE_PROFILE);tree["08_ELE"]=OLD
        with patch("project_core.profile_tree",return_value=tree):
            old=self.create(templates=False)
        # Simulate a software folder created by v2.5.0 and a native EPLAN record.
        base=old/"08_ELE"/OLD[1]/"EPLAN";base.mkdir()
        (base/"Project").mkdir()
        native=base/"Project/Native.elk";native.write_bytes(b"existing native")
        data={"schema":"eMS-Software-1","template":{"software":t.software,"target":t.target,"folder":t.folder,
                                                    "folders":list(t.folders),"description":t.description},"version":sel.version}
        (base/INFO).write_text(json.dumps(data),encoding="utf-8")
        before={str(f.relative_to(old)):f.read_bytes() for f in old.rglob("*") if f.is_file()}
        # Old template keys stay valid; new projects use the new root.
        self.assertEqual(load_library(library),[t.validate()])
        current=self.create("2602",False,software=[sel])
        path=current/"08_ELE/08.03_Design/EPLAN"
        self.assertTrue((path/"Library/Parts").is_dir())
        self.assertEqual(json.loads((path/INFO).read_text(encoding="utf-8"))["version"],"2025")
        self.assertEqual(list_environments(old),[(sel.validate(),base)])
        self.assertFalse(scan_projects(self.root)[1])
        self.assertEqual(before,{str(f.relative_to(old)):f.read_bytes() for f in old.rglob("*") if f.is_file()})
        self.assertEqual(library.read_bytes(),orig_lib)
        other=Selection(Template("AutoCAD Electrical","ELE / Design","AutoCAD_Electrical",("Project",)),"2026")
        created=add_environments(old,[other])
        self.assertEqual(created,[old/"08_ELE"/OLD[1]/"AutoCAD_Electrical"])
        self.assertFalse((old/"08_ELE/08.03_Design").exists())
        self.assertEqual(native.read_bytes(),b"existing native")
        with self.assertRaises(ValueError):add_environments(old,[sel])
    def test_ambiguous_old_new_electrical_roots_blocked(self):
        p=self.create(templates=False)
        (p/"08_ELE"/OLD[1]).mkdir()
        sel=Selection(Template("EPLAN Electric P8","ELE / Design","EPLAN"),"2025")
        with self.assertRaises(ValueError):add_environments(p,[sel])
        self.assertFalse((p/"08_ELE/08.03_Design/EPLAN").exists())
