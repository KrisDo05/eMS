import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook, Workbook

from project_core import TREE, SITE_MANAGEMENT, SITE_SUBFOLDERS, create_project, ensure_site_management
from site_reports import load_report, save_report, report_path


class SiteReportsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = create_project(self.root, {
            "Customer Code": "TEST", "Project Release Code": "2601",
            "Project Name": "Demo", "Customer Name": "Demo",
            "Factory": "Factory", "Plant": "Plant", "Line": "Line",
            "Location": "Demo", "Project Manager": "PM",
        })

    def tearDown(self):
        self.tmp.cleanup()

    def test_preserve_steps_and_upgrade_existing(self):
        self.assertEqual(TREE["10. SITE"][:6],
                         ["Installation", "IO Check", "Function Test", "Trial", "Training", "SAT"])
        management = self.project / SITE_MANAGEMENT
        for child in SITE_SUBFOLDERS:
            (management / child).rmdir()
        management.rmdir()
        marker = self.project / "10. SITE" / "10.01. IO Check" / "existing.txt"
        marker.write_text("keep")
        self.assertEqual(ensure_site_management(self.project), management)
        ensure_site_management(self.project)
        self.assertEqual(marker.read_text(), "keep")
        for child in SITE_SUBFOLDERS:
            self.assertTrue((management / child).is_dir())

    def test_daily_report_save_edit_and_separate_date(self):
        day = "2026-12-19"
        self.assertFalse(load_report(self.project, day))
        path = save_report(self.project, day, {
            "Site Manager": "Chỉ huy trưởng", "Installation": "Cơ khí OK",
            "IO Check": "10/12", "Issues & Support": "=literal text",
        })
        self.assertEqual(path, report_path(self.project, day))
        values = load_report(self.project, day)
        self.assertEqual(values["Installation"], "Cơ khí OK")
        self.assertEqual(values["IO Check"], "10/12")
        values["IO Check"] = "12/12"
        save_report(self.project, day, values)
        self.assertEqual(load_report(self.project, day)["IO Check"], "12/12")
        other = save_report(self.project, "2026-12-20", {"Site Manager": "Lead"})
        self.assertNotEqual(other, path)
        self.assertEqual(len(list(path.parent.glob("*.xlsx"))), 2)
        wb = load_workbook(path)
        try:
            sheet = wb["Daily Report"]
            rows = {row[0].value: row[1] for row in sheet.iter_rows(min_row=2, max_col=2)}
            self.assertEqual(rows["Project Code"].value, "TEST.2601")
            self.assertEqual(rows["Issues & Support"].data_type, "s")
        finally:
            wb.close()

    def test_refuse_unrelated_file_and_missing_manager(self):
        day = "2026-12-19"
        with self.assertRaises(ValueError):
            save_report(self.project, day, {})
        path = report_path(self.project, day)
        wb = Workbook()
        wb.save(path)
        wb.close()
        original = path.read_bytes()
        with self.assertRaises(ValueError):
            save_report(self.project, day, {"Site Manager": "Lead"})
        self.assertEqual(path.read_bytes(), original)

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            report_path(self.project, "../invalid")


if __name__ == "__main__":
    unittest.main()
