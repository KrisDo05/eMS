import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
import app,project_core
from project_core import create_project,GUIDE_PROFILE,LEGACY_PROFILE,info_path
from tracking_core import Tracking,read_tracking,save_tracking,tracking_path,dashboard_summary
from test_project_v2 import DATA
from theme import apply_theme

class TrackingTest(unittest.TestCase):
    def test_real_counts_and_deadlines(self):
        rows=[(Path(str(i)),{"Project Code":str(i)},t) for i,t in enumerate([
            Tracking("FAT","In progress","2026-12-28"),Tracking("Design","In progress","2027-01-11"),
            Tracking("On Site","Waiting handover","2026-12-27"),Tracking("Design","Completed","2026-12-01"),
            Tracking("Solution","On hold","2027-01-12"),Tracking(),Tracking("Programming","In progress",""),
            Tracking("FAT","","2026-12-01")])]
        counts,stages,deadlines=dashboard_summary(rows,date(2026,12,28))
        self.assertEqual(counts,{"total":8,"active":3,"due":2,"handover":1,"overdue":1,"untracked":2,"without_due":1})
        self.assertEqual(stages["FAT"],1);self.assertEqual(stages["Design"],1)
        self.assertEqual([d[0].isoformat() for d in deadlines],["2026-12-27","2026-12-28","2027-01-11","2027-01-12"])

    def test_tracking_separate_for_both_project_profiles(self):
        for profile in (GUIDE_PROFILE,LEGACY_PROFILE):
            with self.subTest(profile=profile),tempfile.TemporaryDirectory() as d:
                p=create_project(Path(d),DATA,profile,False)
                before={f:f.read_bytes() for f in p.rglob("*") if f.is_file()}
                self.assertEqual(read_tracking(p),(Tracking(),None))
                t=Tracking("Design","In progress","2027-01-15");save_tracking(p,t,None)
                self.assertEqual(read_tracking(p)[0],t)
                self.assertEqual(tracking_path(p).parent,info_path(p))
                self.assertEqual({f:f.read_bytes() for f in before},before)
                revision=read_tracking(p)[1]
                save_tracking(p,Tracking("FAT","Waiting handover","2027-02-01"),revision)
                with self.assertRaises(ValueError):save_tracking(p,t,revision)
                self.assertEqual(read_tracking(p)[0].status,"Waiting handover")
                tracking_path(p).write_text("invalid",encoding="utf-8")
                with self.assertRaises(ValueError):save_tracking(p,t,None)
                self.assertEqual(tracking_path(p).read_text(),"invalid")

    def test_invalid_fields(self):
        for record in (Tracking("Unknown"),Tracking("Design","bad"),Tracking("Design","In progress","2026-02-30"),Tracking(due=None)):
            with self.assertRaises(ValueError):record.validate()

class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([])
        apply_theme(cls.qt)

    def test_navigation_tracking_filter_and_refresh(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);config=root/"settings.json"
            with patch("project_core.CONFIG",config),patch("app.CONFIG",config):
                project_core.save_settings(root);project_core.save_language("vi")
                p=create_project(root,DATA,GUIDE_PROFILE,False)
                p2=create_project(root,{**DATA,"Project Release Code":"2650"},GUIDE_PROFILE,False)
                w=app.App(False);w.show();self.qt.processEvents()
                try:
                    self.assertEqual(w.pages.currentIndex(),3)
                    self.assertEqual(w.dashboard.metrics["total"].text(),"2")
                    self.assertEqual(w.dashboard.metrics["active"].text(),"0")
                    save_tracking(p,Tracking("Design","In progress","2027-01-01"),None)
                    w.refresh();self.assertEqual(w.dashboard.metrics["active"].text(),"1")
                    w.reveal_project(p2);self.assertEqual(w.pages.currentIndex(),0)
                    self.assertEqual(w.current_project(),str(p2))
                    w.status_filter.setCurrentIndex(w.status_filter.findData("In progress"))
                    self.assertEqual(w.table.rowCount(),1);self.assertEqual(w.current_project(),str(p))
                    w.search.setText("no match");self.assertEqual(w.table.rowCount(),0)
                    self.assertFalse(w.tracking_button.isEnabled());w.reveal_project(p2)
                    self.assertEqual(w.current_project(),str(p2));self.assertTrue(w.tracking_button.isEnabled())
                    self.assertEqual(read_tracking(p2),(Tracking(),None))
                    dialog=app.TrackingDialog(w,p2,DATA)
                    dialog.stage.setCurrentIndex(dialog.stage.findData("FAT"))
                    dialog.status.setCurrentIndex(dialog.status.findData("Waiting handover"))
                    dialog.save();self.assertEqual(read_tracking(p2)[0].status,"Waiting handover")
                    w.refresh();self.assertEqual(w.dashboard.metrics["handover"].text(),"1")
                finally:w.close();w.deleteLater();self.qt.processEvents()
