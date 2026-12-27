import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from docx import Document
from project_core import create_project, scan_projects, project_metadata, info_path, profile_tree, LEGACY_PROFILE, GUIDE_PROFILE, site_management_path, save_settings
from master_templates import SPECS
from site_reports import save_report, report_path, fingerprint, load_report

DATA = {"Customer Code": "DEMO-01_A", "Project Release Code": "2601", "Project Name": "Dự án thử nghiệm", "Customer Name": "Demo", "Factory": "Factory", "Plant": "Plant", "Line": "Line", "Location": "Demo", "Project Manager": "PM"}

class ProjectV2(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def create(self,profile=GUIDE_PROFILE,templates=True):
        return create_project(self.root,DATA,profile,templates)
    def test_guide_and_templates(self):
        project=self.create()
        for parent, children in profile_tree(GUIDE_PROFILE).items():
            self.assertTrue((project/parent).is_dir())
            for child in children: self.assertTrue((project/parent/child).is_dir())
        self.assertEqual(project_metadata(project)["Factory"],"Factory")
        self.assertEqual(project_metadata(project)["Plant"],"Plant")
        for name,guide,_,headers,kind in SPECS:
            wb=load_workbook(project/guide/(name+".xlsx"))
            ws=wb.active
            self.assertEqual([c.value for c in ws[6]],headers)
            self.assertEqual(ws.tables["MasterData"].ref.split(":")[1][-2:],"36")
            if kind=="cycle": self.assertEqual(ws["E7"].data_type,"f")
            if kind in ("test","status","revision"): self.assertTrue(ws.data_validations.dataValidation)
            wb.close()
        doc=Document(project/"00_COM/00.03_Meetings_And_Actions/Meeting_Minutes.docx")
        self.assertTrue(doc.paragraphs)
        self.assertFalse((project/"10. SITE").exists())
        self.assertTrue((project/"05_SIM/05.02_Cycle_Time_Validation/Robot_Cycle_Time.xlsx").is_file())
        self.assertTrue((project/"05_SIM/05.03_Simulation_Reports").is_dir())
        self.assertFalse((project/"05_SIM/05.03_Cycle_Time_Validation").exists())
        self.assertFalse((project/"05_SIM/05.04_Simulation_Reports").exists())
    def test_compact_layout_creation_and_existing_layout_preserved(self):
        old_names = ["06.00_Site_And_Reference_Layout", "06.01_Master_2D_Layout",
                     "06.02_Master_3D_Layout", "06.03_Equipment_Positioning",
                     "06.04_Layout_Approval"]
        # Construct a project with the old standard and a representative native CAD file.
        old_tree = profile_tree(GUIDE_PROFILE)
        old_tree["06_LAYOUT"] = old_names
        with patch("project_core.profile_tree", return_value=old_tree):
            old = self.create(templates=False)
        marker = old / "06_LAYOUT" / old_names[2] / "Master.iam"
        marker.write_bytes(b"existing CAD placeholder")
        before = sorted(str(p.relative_to(old)) for p in old.rglob("*"))
        recent = create_project(self.root, {**DATA, "Project Release Code": "2602"}, GUIDE_PROFILE, False)
        self.assertEqual(sorted(p.name for p in (recent / "06_LAYOUT").iterdir()),
                         ["06.00_Input", "06.01_2D", "06.02_3D", "06.03_Release"])
        self.assertFalse(scan_projects(self.root)[1])
        self.assertEqual(sorted(str(p.relative_to(old)) for p in old.rglob("*")), before)
        self.assertEqual(marker.read_bytes(), b"existing CAD placeholder")

    def test_compact_mechanical_creation_and_old_cad_preserved(self):
        old_names = ["07.00_Mechanical_Concept", "07.01_3D_Design",
                     "07.02_Jig_And_Tooling", "07.03_Manufacturing_And_Assembly_Drawings",
                     "07.04_Pneumatic_Design", "07.05_Mechanical_BOM"]
        old_tree = profile_tree(GUIDE_PROFILE)
        old_tree["07_MEC"] = old_names
        with patch("project_core.profile_tree", return_value=old_tree):
            old = self.create(templates=False)
        cad_marker = old / "07_MEC" / old_names[1] / "Gripper.iam"
        bom_marker = old / "07_MEC" / old_names[-1] / "Mechanical_BOM.xlsx"
        cad_marker.write_bytes(b"existing CAD placeholder")
        bom_marker.write_bytes(b"existing BOM placeholder")
        before = sorted(str(p.relative_to(old)) for p in old.rglob("*"))
        recent = create_project(self.root, {**DATA, "Project Release Code": "2602"}, GUIDE_PROFILE, True)
        self.assertEqual(sorted(p.name for p in (recent / "07_MEC").iterdir()),
                         ["07.00_Input", "07.01_Concept", "07.02_Calculation", "07.03_3D",
                          "07.04_2D", "07.05_Fluid_Power", "07.06_BOM", "07.07_Release"])
        bom = recent / "07_MEC" / "07.06_BOM" / "Mechanical_BOM.xlsx"
        self.assertTrue(bom.is_file())
        wb = load_workbook(bom)
        self.assertEqual(wb.active["A6"].value, "Item")
        wb.close()
        self.assertFalse(scan_projects(self.root)[1])
        self.assertEqual(sorted(str(p.relative_to(old)) for p in old.rglob("*")), before)
        self.assertEqual(cad_marker.read_bytes(), b"existing CAD placeholder")
        self.assertEqual(bom_marker.read_bytes(), b"existing BOM placeholder")

    def test_legacy_relink_read_only(self):
        project=self.create(LEGACY_PROFILE)
        marker=project/"06. ELEC/06.00. Input/original.txt"
        marker.write_text("keep")
        previous={str(p.relative_to(project)):p.read_bytes() for p in project.rglob("*") if p.is_file()}
        new=self.root/"moved"; project.rename(new)
        projects,warnings=scan_projects(self.root)
        self.assertFalse(warnings); self.assertEqual(projects[0][0],new)
        self.assertEqual(scan_projects(new)[0][0][0],new)
        self.assertEqual(previous,{str(p.relative_to(new)):p.read_bytes() for p in new.rglob("*") if p.is_file()})
        self.assertFalse((new/"00_COM").exists())
    def test_duplicate_and_bad_inputs(self):
        p=self.create(templates=False)
        marker=p/"keep.txt"; marker.write_text("keep")
        with self.assertRaises(ValueError): create_project(self.root,{**DATA,"Project Name":"Different"},GUIDE_PROFILE)
        with self.assertRaises(ValueError): create_project(self.root,{**DATA,"Customer Code":"NEW","Project Name":"../escape"},GUIDE_PROFILE)
        self.assertEqual(marker.read_text(),"keep")
        self.assertEqual(len(list(self.root.iterdir())),1)
    def test_creation_failure_cleanup(self):
        with patch("master_templates.populate_templates",side_effect=OSError("disk full")):
            with self.assertRaises(OSError): self.create()
        self.assertEqual(list(self.root.iterdir()),[])
    def test_no_templates(self):
        p=self.create(templates=False)
        self.assertEqual(len(list(p.rglob("*.xlsx"))),1)
        self.assertEqual(len(list(p.rglob("*.docx"))),0)
    def test_stale_report_and_extra_sheets_preserved(self):
        p=self.create(templates=False)
        day="2026-12-26"
        path=report_path(p,day)
        self.assertTrue(str(site_management_path(p)).endswith("11.09_Site_Management"))
        save_report(p,day,{"Site Manager":"A","Installation":"OK"},expected_hash=None)
        initial=fingerprint(path)
        wb=load_workbook(path); wb.create_sheet("Extra")["A1"]="Keep me"; wb.save(path); wb.close()
        with self.assertRaises(ValueError):
            save_report(p,day,{"Site Manager":"B"},expected_hash=initial)
        current=fingerprint(path)
        values=load_report(p,day); values["Installation"]="Done"
        save_report(p,day,values,expected_hash=current)
        wb=load_workbook(path); self.assertEqual(wb["Extra"]["A1"].value,"Keep me"); wb.close()
        self.assertEqual(load_report(p,day)["Installation"],"Done")
        self.assertTrue(list((path.parent/"_history").glob("*.xlsx")))
    def test_settings_preserve_unknown(self):
        config=self.root/"settings.json"; config.write_text('{"extra":1}')
        with patch("project_core.CONFIG",config): save_settings(self.root)
        import json
        self.assertEqual(json.loads(config.read_text())["extra"],1)

if __name__=="__main__": unittest.main()

