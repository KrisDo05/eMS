import itertools
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from project_core import create_project,profile_tree,project_metadata,GUIDE_PROFILE,LEGACY_PROFILE,info_path
from folder_standard import FLUID_PARENT,FLUID_SYSTEMS,normalize_fluid_systems
from test_project_v2 import DATA

class FluidTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)

    def tearDown(self):self.temp.cleanup()

    def test_every_optional_combination_matches_folders(self):
        for i,selected in enumerate(itertools.chain.from_iterable(itertools.combinations(FLUID_SYSTEMS,n) for n in range(4))):
            with self.subTest(selected=selected):
                p=create_project(self.root,{**DATA,"Project Release Code":f"26{i:02d}"},GUIDE_PROFILE,False,fluid_systems=selected)
                fluid=p/"07_MEC"/FLUID_PARENT
                self.assertTrue(fluid.is_dir())
                self.assertEqual({x.name for x in fluid.iterdir()},set(selected))
                self.assertFalse((p/"07_MEC/07.05_Pneumatic").exists())
                self.assertTrue((p/"07_MEC/07.02_Calculation").is_dir())
                if selected:
                    self.assertEqual(project_metadata(p)["Fluid Power Systems"],", ".join(selected))
                    wb=load_workbook(next(info_path(p).glob("*_Project_Info.xlsx")))
                    rows={a.value:b.value for a,b in wb.active.iter_rows(min_row=2,max_col=2)}
                    self.assertEqual(rows["Fluid Power Systems"],", ".join(selected))
                    wb.close()

    def test_canonical_order_and_error_preflight(self):
        self.assertEqual(normalize_fluid_systems(("Vacuum","Pneumatic")),("Pneumatic","Vacuum"))
        for invalid in (("unknown",),("Pneumatic","Pneumatic"),("../Hydraulic",)):
            with self.assertRaises(ValueError):
                create_project(self.root,DATA,GUIDE_PROFILE,False,fluid_systems=invalid)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_legacy_not_changed_and_rejects_fluid_selection(self):
        with self.assertRaises(ValueError):
            create_project(self.root,DATA,LEGACY_PROFILE,False,fluid_systems=("Hydraulic",))
        p=create_project(self.root,DATA,LEGACY_PROFILE,False)
        self.assertFalse((p/"07_MEC").exists())

    def test_prior_pneumatic_folder_not_moved(self):
        tree=profile_tree(GUIDE_PROFILE)
        tree["07_MEC"]=[("07.05_Pneumatic" if folder==FLUID_PARENT else folder) for folder in tree["07_MEC"]]
        with patch("project_core.profile_tree",return_value=tree):
            old=create_project(self.root,DATA,GUIDE_PROFILE,False)
        oldfile=old/"07_MEC/07.05_Pneumatic/original.dwg"
        oldfile.write_bytes(b"existing design")
        before=sorted(str(p.relative_to(old)) for p in old.rglob("*"))
        create_project(self.root,{**DATA,"Project Release Code":"2602"},GUIDE_PROFILE,False,fluid_systems=("Hydraulic",))
        self.assertEqual(oldfile.read_bytes(),b"existing design")
        self.assertEqual(sorted(str(p.relative_to(old)) for p in old.rglob("*")),before)
        self.assertFalse((old/"07_MEC"/FLUID_PARENT).exists())
