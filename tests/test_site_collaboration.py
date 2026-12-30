import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from project_core import FIELDS, GUIDE_PROFILE, LEGACY_PROFILE, create_project, site_management_path, SITE_FEEDBACK
from site_collaboration import (
    STORE, read_collaboration, save_record, draft_from_punch, matching_records,
    counts, export_excel, attachment_path,
)

DATA = {**dict.fromkeys(FIELDS,"Demo"),"Customer Code":"DEMO","Project Release Code":"2601"}
DRAFT = {"date":"2026-12-30","reporter":"Onsite","station":"Cell 1.1","title":"Robot motion",
         "description":"Robot stops at intermediate point","team":"Robot","owner":"Engineer",
         "deadline":"2027-01-04","priority":"High","status":"Open"}


class SiteCollaborationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = create_project(Path(self.temp.name), DATA, GUIDE_PROFILE, True)
        self.management = site_management_path(self.project)
        self.path = self.management / STORE
        self.previous = self.management / SITE_FEEDBACK / "Site_Feedback_Register.xlsx"
        self.original = self.previous.read_bytes()

    def tearDown(self):
        self.temp.cleanup()

    def read(self):
        return read_collaboration(self.project)

    def save(self, kind, values, record_id=None, files=()):
        return save_record(self.project, kind, values, self.read()[1], record_id, files)

    def test_linked_records_and_independent_closure(self):
        self.assertFalse(self.path.exists())
        self.assertEqual(self.read()[0]["records"],[])
        punch = self.save("PL", DRAFT)
        self.assertEqual(punch["id"], "PL-001")
        self.assertEqual(self.save("PL", DRAFT)["id"], "PL-002")
        feedback = self.save("SF", draft_from_punch(punch))
        self.assertEqual(feedback["id"], "SF-001")
        self.assertEqual(feedback["punch_id"], "PL-001")
        self.assertEqual(feedback["description"],punch["description"])
        with self.assertRaises(ValueError):
            self.save("PL", {"status":"Closed"}, punch["id"])
        closed = self.save("PL", {"status":"Closed","action":"Tune path","verification":"Retest OK","verifier":"Lead"},punch["id"])
        self.assertTrue(closed["closed_date"])
        rows = self.read()[0]
        self.assertEqual(matching_records(rows,"SF")[0]["status"],"Open")
        with self.assertRaises(ValueError):
            self.save("SF", {"status":"Closed","action":"Tune path","verification":"OK","verifier":"Lead"},feedback["id"])
        done = self.save("SF",{"status":"Closed","root_cause":"Fine zone","action":"Tune path","verification":"OK","verifier":"Lead","prevention":"Review motion standard","lesson":"Use blended trajectory when allowed"},feedback["id"])
        self.assertTrue(done["closed_date"])
        reopened = self.save("PL", {"status":"Open"},punch["id"])
        self.assertFalse(reopened["closed_date"])
        self.assertEqual(self.previous.read_bytes(),self.original)
        self.assertTrue(list((self.management/"_collaboration_history").glob("*.json")))

    def test_stale_and_lock_and_corrupt_protection(self):
        _, stale = self.read()
        punch = self.save("PL",DRAFT)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            save_record(self.project,"PL",DRAFT,stale)
        self.assertEqual(self.path.read_bytes(),before)
        lock=self.path.with_suffix(".lock")
        lock.mkdir()
        with self.assertRaises(ValueError):
            self.save("PL",DRAFT)
        lock.rmdir()
        self.path.write_text("not JSON")
        with self.assertRaises(ValueError):
            save_record(self.project,"PL",DRAFT,None)
        self.assertEqual(self.path.read_text(),"not JSON")

    def test_attachment_copy_relative_and_failed_save(self):
        source = Path(self.temp.name)/"photo.jpg"
        source.write_bytes(b"photo")
        punch=self.save("PL",DRAFT,files=[source])
        relative=punch["attachments"][0]
        self.assertTrue(relative.startswith("11_SITE/"))
        copied=attachment_path(self.project,relative)
        self.assertEqual(copied.read_bytes(),source.read_bytes())
        # Same source can be attached independently without replacing it.
        updated=self.save("PL",{},punch["id"],[source])
        self.assertEqual(len(set(updated["attachments"])),2)
        with self.assertRaises(ValueError):
            attachment_path(self.project,"../outside")
        with patch("site_collaboration._write",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.save("SF",draft_from_punch(punch),files=[source])
        self.assertFalse(matching_records(self.read()[0],"SF"))
        self.assertEqual(list((self.management/SITE_FEEDBACK/"Evidence").rglob("*.jpg")),[])

    def test_filter_counts_export_and_preservation(self):
        self.save("PL",{**DRAFT,"title":"=literal"})
        self.save("PL",{**DRAFT,"title":"Cable","team":"ELE"})
        self.save("SF",{**DRAFT,"title":"Feedback","punch_id":"PL-002"})
        data,_=self.read()
        self.assertEqual(len(matching_records(data,"PL","cable","ELE","Open")),1)
        self.assertEqual(counts(data,"2027-01-05")["PL"],{"total":2,"open":2,"closed":0,"overdue":2})
        out=self.management/"export.xlsx"
        export_excel(self.project,out)
        original=out.read_bytes()
        with self.assertRaises(FileExistsError):
            export_excel(self.project,out)
        self.assertEqual(out.read_bytes(),original)
        wb=load_workbook(out)
        self.assertEqual(wb.sheetnames,["Punch List","Site Feedback"])
        sheet=wb["Punch List"]
        self.assertEqual(sheet["E4"].value,"=literal")
        self.assertEqual(sheet["E4"].data_type,"s")
        self.assertIn("SF-001",[c.value for c in sheet[5]])
        wb.close()
        self.assertEqual(self.previous.read_bytes(),self.original)
        with self.assertRaises(ValueError):
            self.save("SF",{**DRAFT,"punch_id":"PL-999"})


if __name__=="__main__":
    unittest.main()
