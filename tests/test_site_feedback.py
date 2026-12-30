import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from project_core import (
    FIELDS, GUIDE_PROFILE, LEGACY_PROFILE, SITE_FEEDBACK, FEEDBACK_SUBFOLDERS,
    create_project, ensure_site_management, site_management_path, scan_projects,
)
from site_feedback import ensure_feedback_register, HEADERS, REGISTER_NAME, STATUSES
from folder_guidance import guidance_for

DATA = {**dict.fromkeys(FIELDS, "Demo"), "Customer Code":"DEMO", "Project Release Code":"2601"}


class SiteFeedbackTests(unittest.TestCase):
    def test_new_and_existing_guide_projects_non_destructive(self):
        with tempfile.TemporaryDirectory() as temp:
            project = create_project(Path(temp), DATA, GUIDE_PROFILE, False)
            base = site_management_path(project)
            feedback = base / SITE_FEEDBACK
            self.assertTrue(all((feedback / f).is_dir() for f in FEEDBACK_SUBFOLDERS))
            self.assertFalse((feedback / REGISTER_NAME).exists())
            # Simulate the previous version's folder tree.
            for f in FEEDBACK_SUBFOLDERS:
                (feedback / f).rmdir()
            feedback.rmdir()
            marker = base / "Daily Report" / "original.txt"
            marker.write_text("keep")
            scan_projects(Path(temp))
            self.assertFalse(feedback.exists())
            ensure_site_management(project)
            self.assertTrue(all((feedback / f).is_dir() for f in FEEDBACK_SUBFOLDERS))
            self.assertEqual(marker.read_text(), "keep")
            register = ensure_feedback_register(project)
            wb = load_workbook(register)
            ws = wb.active
            self.assertEqual(ws["B2"].value, "DEMO.2601")
            self.assertEqual(tuple(cell.value for cell in ws[6]), HEADERS)
            self.assertEqual(ws.freeze_panes, "C7")
            self.assertEqual(len(ws.tables), 1)
            self.assertTrue(any(",".join(STATUSES) in dv.formula1 for dv in ws.data_validations.dataValidation))
            ws["A7"] = "SF-001"
            ws["E7"] = "Site observation"
            wb.save(register)
            wb.close()
            original = register.read_bytes()
            self.assertEqual(ensure_feedback_register(project), register)
            ensure_site_management(project)
            self.assertEqual(register.read_bytes(), original)

    def test_optional_templates_and_legacy_unchanged(self):
        for profile in (GUIDE_PROFILE, LEGACY_PROFILE):
            with tempfile.TemporaryDirectory() as temp:
                project = create_project(Path(temp), DATA, profile, True)
                path = site_management_path(project) / SITE_FEEDBACK / REGISTER_NAME
                self.assertEqual(path.is_file(), profile == GUIDE_PROFILE)
                if profile == LEGACY_PROFILE:
                    with self.assertRaises(ValueError):
                        ensure_feedback_register(project)

    def test_bilingual_folder_guidance(self):
        base = ("PROJECT_ROOT", "11_SITE", "11.09_Site_Management", SITE_FEEDBACK)
        for lang in ("en", "vi"):
            for item in (base, *(base + (sub,) for sub in FEEDBACK_SUBFOLDERS)):
                self.assertTrue(guidance_for(item, lang).purpose)
